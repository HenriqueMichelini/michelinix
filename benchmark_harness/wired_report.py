"""Compare EXP-002 requester manifests against their declared trial plan."""

import hashlib
import json
from collections import Counter, defaultdict
from dataclasses import dataclass
from datetime import datetime, timedelta
from ipaddress import IPv4Address
from statistics import median

from .run import _unique_fields
from .tcp_echo import STRATEGIES
from .wired_plan import (
    EVIDENCE_KINDS,
    EXPERIMENT_ID,
    SCHEMA_VERSION,
    payload_for,
    strategy_position,
    summarize_rtt,
    validate_context,
)


PAIR_STATUSES = ("paired", "failed", "ineligible", "missing", "blocked")
DELTA_METRICS = ("median", "p95", "p99")
RUN_UNITS = {"rtt_ns": "ns", "duration_ns": "ns"}


@dataclass(frozen=True)
class Attempt:
    path: str
    run: dict
    started: datetime
    finished: datetime


def _read_json_constant(value):
    raise ValueError(f"invalid JSON constant {value}")


def _has_text(value):
    return isinstance(value, str) and bool(value.strip())


def _count(value):
    return type(value) is int and value >= 0


def _parse_utc(value):
    if isinstance(value, str):
        stamp = datetime.fromisoformat(value)
        if stamp.utcoffset() == timedelta(0):
            return stamp
    raise ValueError("run timestamps must use UTC")


def _load_attempt(path, plan, evidence_kind):
    try:
        with path.open(encoding="utf-8") as stream:
            run = json.load(stream, object_pairs_hook=_unique_fields, parse_constant=_read_json_constant)

        if not isinstance(run, dict):
            raise ValueError("expected a requester manifest object")
        if (type(run.get("schema_version")) is not int or run["schema_version"] != SCHEMA_VERSION
                or run.get("experiment_id") != EXPERIMENT_ID or run.get("role") != "requester"):
            raise ValueError("expected an EXP-002 version 1 requester manifest")
        if run.get("evidence_kind") != evidence_kind:
            raise ValueError(f"evidence_kind must be {evidence_kind!r}")
        if not _has_text(run.get("run_id")) or not isinstance(run.get("config"), dict):
            raise ValueError("run_id and config are required")
        strategy_position(plan, run.get("direction"), run.get("repetition"), run.get("strategy"))
        if not _count(run.get("strategy_position")):
            raise ValueError("strategy_position must be an integer")
        validate_context(run.get("context"), evidence_kind)
        started = _parse_utc(run.get("started_at_utc"))
        finished = _parse_utc(run.get("finished_at_utc"))
        _validate_provenance(run)
        _validate_measurement(run)
    except (TypeError, ValueError) as error:
        raise ValueError(f"{path}: {error}") from error
    return Attempt(str(path), run, started, finished)


def _validate_provenance(run):
    source = run.get("source")
    if not isinstance(source, dict) or source.keys() != {"commit", "worktree_dirty"}:
        raise ValueError("source must record the commit and worktree state")
    if source["commit"] is not None and not _has_text(source["commit"]):
        raise ValueError("source commit must be text or null")
    dirty = source["worktree_dirty"]
    if dirty is not None and type(dirty) is not bool:
        raise ValueError("source worktree state must be a boolean or null")

    environment = run.get("environment")
    required = ("python_version", "os", "machine", "runner_version")
    if not isinstance(environment, dict) or not all(_has_text(environment.get(key)) for key in required):
        raise ValueError("environment must record the Python, OS, machine and runner versions")

    endpoint = run.get("endpoint")
    if (not isinstance(endpoint, dict) or not isinstance(endpoint.get("address"), str)
            or not _count(endpoint.get("port")) or not 1 <= endpoint["port"] <= 65535):
        raise ValueError("endpoint must provide an IPv4 address and a TCP port")
    address = _explicit_address(endpoint["address"])
    source_address = endpoint.get("source_address")
    if source_address is not None:
        source_address = _explicit_address(source_address)
    if run["evidence_kind"] == "loopback" and (
        not address.is_loopback or (source_address is not None and not source_address.is_loopback)
    ):
        raise ValueError("loopback evidence requires loopback endpoints")
    if run["evidence_kind"] == "real-hardware" and (
        address.is_loopback or source_address is None or source_address.is_loopback or source_address == address
    ):
        raise ValueError("real-hardware evidence requires distinct non-loopback IPv4 addresses")


def _explicit_address(value):
    if not isinstance(value, str):
        raise ValueError("endpoint must use an explicit unicast IPv4 address")
    address = IPv4Address(value)
    if address.is_unspecified or address.is_multicast or address.is_reserved:
        raise ValueError("endpoint must use an explicit unicast IPv4 address")
    return address


def _validate_measurement(run):
    if run.get("status") not in ("passed", "failed") or run.get("units") != RUN_UNITS:
        raise ValueError("invalid measurement status or units")
    if not _count(run.get("warmup_verified")) or not _count(run.get("duration_ns")):
        raise ValueError("warmup_verified and duration_ns must be nonnegative integers")
    if not isinstance(run.get("rtt_ns"), list) or not all(_count(sample) for sample in run["rtt_ns"]):
        raise ValueError("rtt_ns must contain nonnegative integers")
    verification = run.get("verification")
    if (not isinstance(verification, dict) or type(verification.get("passed")) is not bool
            or not _has_text(verification.get("payload_sha256"))):
        raise ValueError("verification must record the outcome and payload digest")
    errors = run.get("errors")
    if not isinstance(errors, list) or not all(
        isinstance(error, dict) and _has_text(error.get("phase")) and _has_text(error.get("type"))
        and isinstance(error.get("message"), str) for error in errors
    ):
        raise ValueError("errors must contain phase, type and message records")


def _attempt_evidence(attempt):
    run = attempt.run
    evidence = {key: run[key] for key in (
        "run_id", "status", "strategy_position", "started_at_utc", "finished_at_utc",
        "duration_ns", "source", "environment", "context", "endpoint", "verification",
        "errors", "warmup_verified",
    )}
    return {
        "path": attempt.path,
        **evidence,
        "sample_count": len(run["rtt_ns"]),
        "summary_ns": summarize_rtt(run["rtt_ns"]),
    }


def _eligibility_issues(attempt, plan, expected_config, digest, ids):
    run = attempt.run
    if ids[run["run_id"]] > 1:
        yield "duplicate run_id"
    if json.dumps(run["config"], sort_keys=True) != expected_config:
        yield "recorded configuration differs from the comparison plan"
    if run["strategy_position"] != strategy_position(plan, run["direction"], run["repetition"], run["strategy"]):
        yield "recorded strategy position differs from the plan"
    if run["verification"]["payload_sha256"] != digest:
        yield "payload digest differs from the planned deterministic payload"
    if any(sample > plan["timeout_ms"] * 1_000_000 for sample in run["rtt_ns"]):
        yield "recorded RTT exceeds the planned per-exchange deadline"
    if attempt.finished < attempt.started:
        yield "finish timestamp precedes start timestamp"
    if run["status"] == "passed":
        if run["errors"] or not run["verification"]["passed"]:
            yield "passed status conflicts with recorded verification or errors"
        if run["warmup_verified"] != plan["warmup_samples"] or len(run["rtt_ns"]) != plan["samples"]:
            yield "verified echo counts differ from the plan"


def _cohort(run):
    return {
        "context": run["context"],
        "responder_address": run["endpoint"]["address"],
        "requester_address": run["endpoint"].get("source_address"),
        "source": run["source"],
        "environment": run["environment"],
    }


def _pair(plan, order, repetition, attempts, blocker, expected_config, digest, ids):
    evidence = {
        strategy: [_attempt_evidence(attempt) for attempt in attempts.get(strategy, ())]
        for strategy in order
    }
    result = {"repetition": repetition, "planned_order": order, "attempts": evidence}
    missing = [strategy for strategy, observations in evidence.items() if not observations]
    reasons = [f"{strategy}: {'blocked' if blocker else 'missing'}" for strategy in missing]
    issues = []
    failed = []
    for strategy in order:
        observations = attempts.get(strategy, ())
        if len(observations) > 1:
            issues.append(f"{strategy}: duplicate attempts")
        for attempt in observations:
            label = f"{strategy} ({attempt.run['run_id']})"
            issues.extend(
                f"{label}: {issue}"
                for issue in _eligibility_issues(attempt, plan, expected_config, digest, ids)
            )
            if attempt.run["status"] == "failed":
                failed.append(f"{label}: failed")

    if issues or failed or missing:
        status = "ineligible" if issues else "failed" if failed else "blocked" if blocker else "missing"
        return {**result, "status": status, "reasons": reasons + issues + failed}

    first, second = (attempts[strategy][0] for strategy in order)
    if first.finished > second.started:
        reasons.append("timestamps overlap or differ from the planned strategy order")
    first_cohort, second_cohort = _cohort(first.run), _cohort(second.run)
    for field, value in first_cohort.items():
        if value != second_cohort[field]:
            reasons.append(f"strategy trials differ in {field}")
    if reasons:
        return {**result, "status": "ineligible", "reasons": reasons}

    baseline, variant = (evidence[strategy][0]["summary_ns"] for strategy in STRATEGIES)
    return {
        **result,
        "status": "paired",
        "delta_ns": {metric: variant[metric] - baseline[metric] for metric in DELTA_METRICS},
    }


def _spread(pairs):
    if not pairs:
        return None
    spread = {}
    for metric in DELTA_METRICS:
        values = [pair["delta_ns"][metric] for pair in pairs]
        spread[metric] = {"min": min(values), "median": median(values), "max": max(values)}
    return spread


def _cohorts(plan, pairs):
    grouped = defaultdict(list)
    for pair in pairs:
        if pair["status"] == "paired":
            baseline = pair["attempts"][plan["baseline"]][0]
            key = json.dumps(_cohort(baseline), sort_keys=True, allow_nan=False)
            grouped[key].append(pair)

    cohorts = []
    for key, comparable in grouped.items():
        by_first_strategy = {}
        for strategy in STRATEGIES:
            ordered = [pair for pair in comparable if pair["planned_order"][0] == strategy]
            by_first_strategy[strategy] = {
                "paired_repetitions": [pair["repetition"] for pair in ordered],
                "delta_spread_ns": _spread(ordered),
            }
        cohorts.append({
            **json.loads(key),
            "paired_repetitions": [pair["repetition"] for pair in comparable],
            "delta_spread_ns": _spread(comparable),
            "by_first_strategy": by_first_strategy,
        })
    return cohorts


def _coverage(pairs):
    counts = Counter(pair["status"] for pair in pairs)
    return {"planned_repetitions": len(pairs), **{status: counts[status] for status in PAIR_STATUSES}}


def _direction_report(plan, direction, attempts, blocker, expected_config, digest, ids):
    repetitions = [
        _pair(plan, order, repetition, attempts.get(repetition, {}), blocker, expected_config, digest, ids)
        for repetition, order in enumerate(plan["strategy_order_by_repetition"], start=1)
    ]
    coverage = _coverage(repetitions)
    if coverage["paired"] == len(repetitions):
        status = "complete"
    elif coverage["paired"]:
        status = "partial"
    elif attempts:
        status = "unpaired"
    else:
        status = "blocked" if blocker else "missing"
    return {
        "direction": direction,
        "status": status,
        "blocked_reason": blocker,
        "coverage": coverage,
        "repetitions": repetitions,
        "cohorts": _cohorts(plan, repetitions),
    }


def compare(plan, run_paths, *, evidence_kind, blocked):
    """Build one comparison of requester manifests with a single evidence label."""
    if evidence_kind not in EVIDENCE_KINDS:
        raise ValueError(f"unsupported evidence kind {evidence_kind!r}")
    planned = {tuple(direction) for direction in plan["directions"]}
    for direction, reason in blocked.items():
        if direction not in planned or not _has_text(reason):
            raise ValueError("each blocker needs a planned direction and a nonempty reason")

    ids = Counter()
    grouped = defaultdict(lambda: defaultdict(lambda: defaultdict(list)))
    for path in run_paths:
        attempt = _load_attempt(path, plan, evidence_kind)
        run = attempt.run
        ids[run["run_id"]] += 1
        grouped[tuple(run["direction"])][run["repetition"]][run["strategy"]].append(attempt)

    digest = hashlib.sha256(payload_for(plan)).hexdigest()
    expected_config = json.dumps(plan, sort_keys=True)
    directions = [
        _direction_report(plan, direction, grouped.get(tuple(direction), {}), blocked.get(tuple(direction)),
                          expected_config, digest, ids)
        for direction in plan["directions"]
    ]
    coverage = _coverage([pair for direction in directions for pair in direction["repetitions"]])
    coverage["planned_directions"] = len(directions)
    coverage["directions_with_pairs"] = sum(bool(direction["coverage"]["paired"]) for direction in directions)
    return {
        "schema_version": SCHEMA_VERSION,
        "experiment_id": EXPERIMENT_ID,
        "role": "comparison",
        "evidence_kind": evidence_kind,
        "status": "complete" if coverage["planned_repetitions"] == coverage["paired"] else "partial",
        "config": plan,
        "delta_definition": "reconnect minus persistent in nanoseconds",
        "coverage": coverage,
        "directions": directions,
    }
