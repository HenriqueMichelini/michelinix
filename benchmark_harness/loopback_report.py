"""Read and compare saved EXP-001 TCP loopback run reports."""

import hashlib
import json
from datetime import datetime, timedelta
from pathlib import Path
from statistics import median

from .run import EVIDENCE_KIND, EXPERIMENT_ID, SCHEMA_VERSION, nearest_rank, payload_for, validate_config
from .tcp_echo import STRATEGIES

COMPARISON_SCHEMA_VERSION = 1
ENVIRONMENT_FIELDS = ("python_version", "os", "machine", "runner_version")
PERCENTILES = (50, 95, 99)
METRICS = tuple(f"p{percentile}" for percentile in PERCENTILES)
LIMITATIONS = (
    "The recorded environment has no host identifier.",
    "All runs measure persistent before reconnect.",
)


def _unique_fields(pairs):
    fields = dict(pairs)
    if len(fields) != len(pairs):
        raise ValueError("duplicate JSON field")
    return fields


def _reject_constant(value):
    raise ValueError(f"invalid JSON constant {value}")


def _validate_provenance(report):
    source = report.get("source")
    if not isinstance(source, dict) or source.keys() != {"commit", "worktree_dirty"}:
        raise ValueError("source must record the commit and worktree state")
    commit, dirty = source["commit"], source["worktree_dirty"]
    if commit is not None and (not isinstance(commit, str) or not commit.strip()):
        raise ValueError("source.commit must be nonempty text or null")
    if dirty is not None and type(dirty) is not bool:
        raise ValueError("source.worktree_dirty must be a boolean or null")

    environment = report.get("environment")
    if (not isinstance(environment, dict) or environment.keys() != set(ENVIRONMENT_FIELDS)
            or not all(isinstance(value, str) for value in environment.values())):
        raise ValueError("environment must record Python version, OS, machine and runner version")


def _validate_strategies(strategies, expected):
    if not isinstance(strategies, dict) or strategies.keys() != set(STRATEGIES):
        raise ValueError("strategies must contain persistent and reconnect")
    counts = {}
    for name in STRATEGIES:
        strategy = strategies[name]
        if not isinstance(strategy, dict) or strategy.keys() != {"summary", "rtt_ns"}:
            raise ValueError(f"{name} must contain rtt_ns and summary")
        samples = strategy["rtt_ns"]
        if not isinstance(samples, list) or not all(type(value) is int and value >= 0 for value in samples):
            raise ValueError(f"{name} rtt_ns must contain nonnegative integers")
        if len(samples) > expected:
            raise ValueError(f"{name} has more RTT samples than configured")
        counts[name] = len(samples)
    return counts


def _validate_outcome(report, counts):
    verification = report.get("verification")
    if (not isinstance(verification, dict) or verification.keys() != {"passed", "payload_sha256"}
            or type(verification["passed"]) is not bool):
        raise ValueError("verification must record a boolean passed status and payload digest")
    config = report["config"]
    if verification["payload_sha256"] != hashlib.sha256(payload_for(config)).hexdigest():
        raise ValueError("payload digest differs from the configured deterministic payload")

    errors = report.get("errors")
    status = report.get("status")
    expected = config["samples"]
    if not isinstance(errors, list) or status not in ("passed", "failed"):
        raise ValueError("invalid status or errors")
    if status == "passed":
        if errors or not verification["passed"] or any(count != expected for count in counts.values()):
            raise ValueError("passed status requires clean verification and both full sample counts")
        return
    if verification["passed"] or len(errors) != 1:
        raise ValueError("failed status requires failed verification and one recorded error")
    error = errors[0]
    if (not isinstance(error, dict) or error.keys() != {"phase", "type", "message"}
            or error["phase"] not in STRATEGIES or not isinstance(error["type"], str)
            or not error["type"].strip() or not isinstance(error["message"], str)):
        raise ValueError("errors must record the failed strategy, error type and message")
    if ((error["phase"] == "persistent" and counts["reconnect"] != 0)
            or (error["phase"] == "reconnect" and counts["persistent"] != expected)):
        raise ValueError("sample counts do not match the recorded failed strategy")


def _load_run(path):
    try:
        with Path(path).open(encoding="utf-8") as stream:
            report = json.load(stream, object_pairs_hook=_unique_fields, parse_constant=_reject_constant)

        if (not isinstance(report, dict) or type(report.get("schema_version")) is not int
                or report["schema_version"] != SCHEMA_VERSION or report.get("experiment_id") != EXPERIMENT_ID
                or report.get("evidence_kind") != EVIDENCE_KIND):
            raise ValueError("expected an EXP-001 version 1 loopback report")
        if report.get("topology") != "ipv4-loopback" or report.get("participants") != ["loopback-host"]:
            raise ValueError("expected IPv4 loopback topology and participants")
        if report.get("units") != {"rtt_ns": "ns", "duration_ns": "ns"}:
            raise ValueError("RTT and duration units must be nanoseconds")
        if report.get("strategy_order") != list(STRATEGIES):
            raise ValueError("strategy order must be persistent then reconnect")

        run_id = report.get("run_id")
        if not isinstance(run_id, str) or not run_id.strip():
            raise ValueError("run_id must be nonempty text")
        started = report.get("started_at_utc")
        if not isinstance(started, str) or datetime.fromisoformat(started).utcoffset() != timedelta(0):
            raise ValueError("started_at_utc must be a UTC timestamp")
        duration = report.get("duration_ns")
        if type(duration) is not int or duration < 0:
            raise ValueError("duration_ns must be a nonnegative integer")

        config = validate_config(report.get("config"))
        _validate_provenance(report)
        counts = _validate_strategies(report.get("strategies"), config["samples"])
        _validate_outcome(report, counts)
    except (OSError, ValueError, RecursionError) as error:
        raise ValueError(f"{str(path)!r}: {error}") from error
    return report, counts


def _run_result(path, report, counts):
    source = report["source"]
    note = None
    if source["worktree_dirty"] is True:
        note = "Recorded worktree is dirty."
    elif source["commit"] is None or source["worktree_dirty"] is None:
        note = "Recorded revision or worktree state is unknown."

    reasons = []
    percentiles = None
    delta = None
    eligible = report["status"] == "passed"
    if eligible:
        percentiles = {}
        for name in STRATEGIES:
            ordered = sorted(report["strategies"][name]["rtt_ns"])
            percentiles[name] = {
                f"p{percentile}": nearest_rank(ordered, percentile) for percentile in PERCENTILES
            }
        delta = {metric: percentiles["reconnect"][metric] - percentiles["persistent"][metric]
                 for metric in METRICS}
    else:
        error = report["errors"][0]
        reason = f"{error['phase']} failed ({error['type']})"
        if error["message"]:
            reason += f": {error['message']}"
        reasons.append(reason)
        expected = report["config"]["samples"]
        for name, count in counts.items():
            if count < expected:
                reasons.append(f"{name}: {count}/{expected} configured RTT samples")

    return {
        "path": str(path),
        "run_id": report["run_id"],
        "status": "eligible" if eligible else "excluded",
        "reasons": reasons,
        "sample_counts": counts,
        "source": source,
        "environment": report["environment"],
        "provenance_note": note,
        "percentiles_ns": percentiles,
        "delta_ns": delta,
    }


def _repeatability_groups(runs):
    groups = {}
    for run in runs:
        if run["status"] == "eligible" and run["provenance_note"] is None:
            environment = run["environment"]
            key = (run["source"]["commit"], *(environment[field] for field in ENVIRONMENT_FIELDS))
            groups.setdefault(key, []).append(run)

    comparisons = []
    for members in groups.values():
        if len(members) < 2:
            continue
        spread = {}
        for metric in METRICS:
            values = [run["delta_ns"][metric] for run in members]
            spread[metric] = {"min": min(values), "median": median(values), "max": max(values)}
        comparisons.append({
            "source": members[0]["source"],
            "environment": members[0]["environment"],
            "run_ids": [run["run_id"] for run in members],
            "count": len(members),
            "delta_spread_ns": spread,
        })
    return comparisons


def compare(paths):
    """Validate saved runs and compute per-run and grouped deltas without writing files."""
    if len(paths) < 2:
        raise ValueError("loopback-compare requires at least two EXP-001 run reports")

    runs = []
    seen = {}
    config = None
    for path in paths:
        report, counts = _load_run(path)
        run_id = report["run_id"]
        if run_id in seen:
            raise ValueError(f"{str(path)!r}: duplicate run_id {run_id!r} (first seen in {str(seen[run_id])!r})")
        if config is None:
            config = report["config"]
        elif report["config"] != config:
            mismatches = ", ".join(key for key in sorted(config) if config[key] != report["config"][key])
            raise ValueError(f"{str(path)!r}: workload differs from {str(paths[0])!r} ({mismatches})")
        seen[run_id] = path
        runs.append(_run_result(path, report, counts))

    eligible = sum(run["status"] == "eligible" for run in runs)
    excluded = len(runs) - eligible
    return {
        "schema_version": COMPARISON_SCHEMA_VERSION,
        "experiment_id": EXPERIMENT_ID,
        "evidence_kind": EVIDENCE_KIND,
        "config": config,
        "units": {"rtt_ns": "ns", "delta_ns": "ns"},
        "delta_definition": "reconnect minus persistent in nanoseconds",
        "status": "partial" if excluded else "complete",
        "coverage": {"total": len(runs), "eligible": eligible, "excluded": excluded},
        "runs": runs,
        "repeatability_groups": _repeatability_groups(runs),
        "limitations": list(LIMITATIONS),
    }


def format_text(report):
    """Render one row per run, then any repeatability groups."""
    coverage = report["coverage"]
    config = report["config"]
    lines = [
        f"{report['experiment_id']} loopback comparison ({report['delta_definition']})",
        f"Coverage {report['status']}, {coverage['eligible']}/{coverage['total']} eligible, "
        f"{coverage['excluded']} excluded",
        f"Workload {config['payload_bytes']} bytes, seed {config['seed']}, {config['warmup_samples']} warmups, "
        f"{config['samples']} samples per strategy, {config['timeout_ms']} ms timeout",
        "Each metric shows persistent / reconnect / delta in ns.",
        "",
    ]
    rows = [("Input", "Run ID", "Status", "P50", "P95", "P99", "Notes")]
    for run in report["runs"]:
        values = run["percentiles_ns"]
        delta = run["delta_ns"]
        metrics = ["-"] * len(METRICS)
        if values is not None:
            metrics = [
                f"{values['persistent'][metric]} / {values['reconnect'][metric]} / {delta[metric]}"
                for metric in METRICS
            ]
        notes = run["reasons"] + ([run["provenance_note"]] if run["provenance_note"] else [])
        rows.append((
            json.dumps(run["path"]), json.dumps(run["run_id"]), run["status"], *metrics,
            json.dumps(" | ".join(notes))[1:-1],
        ))
    widths = [max(map(len, column)) for column in zip(*rows)]
    lines.extend("  ".join(cell.ljust(width) for cell, width in zip(row, widths)).rstrip() for row in rows)
    lines.extend(("", "Repeatability groups (min / median / max in ns)"))
    if not report["repeatability_groups"]:
        lines.append("None with at least two eligible runs.")
    for group in report["repeatability_groups"]:
        lines.append(f"{group['count']} runs, commit {json.dumps(group['source']['commit'])}")
        lines.append(f"  Environment {json.dumps(group['environment'], sort_keys=True)}")
        lines.append(f"  Members {json.dumps(group['run_ids'])}")
        for metric, spread in group["delta_spread_ns"].items():
            lines.append(f"  {metric.upper()} {spread['min']} / {spread['median']} / {spread['max']}")
    lines.extend(("", *report["limitations"]))
    return "\n".join(lines)
