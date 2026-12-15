"""EXP-001 configuration, result assembly and source attribution."""

import hashlib
import json
import platform
import subprocess
from datetime import UTC, datetime
from pathlib import Path
from statistics import mean
from time import monotonic_ns
from uuid import uuid4

from . import __version__
from .tcp_echo import STRATEGIES, EchoError, measure

SCHEMA_VERSION = 1
EXPERIMENT_ID = "EXP-001"
EVIDENCE_KIND = "loopback"
EXPECTED_LABELS = {"experiment_id": EXPERIMENT_ID, "evidence_kind": EVIDENCE_KIND}
LIMITS = {
    "schema_version": (SCHEMA_VERSION, SCHEMA_VERSION),
    "seed": (0, 2**64 - 1),
    "payload_bytes": (1, 65_536),
    "warmup_samples": (0, 1_000),
    "samples": (1, 2_000),
    "timeout_ms": (1, 5_000),
}


def _unique_fields(pairs):
    fields = {}
    for key, value in pairs:
        if key in fields:
            raise ValueError(f"duplicate config field {key!r}")
        fields[key] = value
    return fields


def load_config(path):
    with path.open(encoding="utf-8") as stream:
        config = json.load(stream, object_pairs_hook=_unique_fields)
    return validate_config(config)


def validate_config(config):
    expected_fields = EXPECTED_LABELS.keys() | LIMITS.keys()
    if not isinstance(config, dict) or config.keys() != expected_fields:
        raise ValueError(f"config must contain exactly {', '.join(sorted(expected_fields))}")
    for name, expected in EXPECTED_LABELS.items():
        if config[name] != expected:
            raise ValueError(f"{name} must be {expected!r}")
    for name, (minimum, maximum) in LIMITS.items():
        value = config[name]
        if type(value) is not int or not minimum <= value <= maximum:
            raise ValueError(f"{name} must be an integer from {minimum} to {maximum}")
    return config


def _git(root, *args):
    try:
        result = subprocess.run(
            ["git", "-C", str(root), *args],
            check=True,
            stdout=subprocess.PIPE,
            stderr=subprocess.DEVNULL,
            text=True,
            timeout=2,
        )
        return result.stdout.strip()
    except (OSError, subprocess.SubprocessError, UnicodeError):
        return None


def _source():
    root = Path(__file__).resolve().parents[1]
    checkout = _git(root, "rev-parse", "--show-toplevel")
    if checkout is None or Path(checkout).resolve() != root:
        return {"commit": None, "worktree_dirty": None}
    commit = _git(root, "rev-parse", "--verify", "HEAD")
    status = _git(
        root, "--no-optional-locks", "status", "--porcelain", "--untracked-files=normal"
    )
    return {"commit": commit, "worktree_dirty": bool(status) if status is not None else None}


def payload_for(config):
    return hashlib.shake_256(config["seed"].to_bytes(8, "big")).digest(config["payload_bytes"])


def nearest_rank(ordered, percentile):
    return ordered[(percentile * len(ordered) + 99) // 100 - 1]


def adjacent_jitter(observations):
    if len(observations) < 2:
        return None
    return mean(abs(right - left) for left, right in zip(observations, observations[1:]))


def _summary(observations):
    ordered = sorted(observations)
    percentiles = {
        f"p{percentile}": nearest_rank(ordered, percentile)
        for percentile in (50, 90, 95, 99)
    }
    return {
        "min": ordered[0],
        "mean": mean(ordered),
        **percentiles,
        "max": ordered[-1],
        "jitter": adjacent_jitter(observations),
    }


def run(config):
    started_at = datetime.now(UTC).isoformat(timespec="seconds").replace("+00:00", "Z")
    payload = payload_for(config)
    source = _source()
    observations = {name: [] for name in STRATEGIES}
    errors = []

    started_ns = monotonic_ns()
    for name, samples in observations.items():
        try:
            measure(
                name, payload, config["warmup_samples"], config["samples"], config["timeout_ms"], samples
            )
            if len(samples) != config["samples"]:
                raise EchoError("measurement returned an unexpected sample count")
        except (OSError, EchoError) as exc:
            errors.append({"phase": name, "type": type(exc).__name__, "message": str(exc)})
            break
    duration_ns = monotonic_ns() - started_ns

    return {
        "schema_version": SCHEMA_VERSION,
        "run_id": str(uuid4()),
        "experiment_id": config["experiment_id"],
        "evidence_kind": config["evidence_kind"],
        "started_at_utc": started_at,
        "source": source,
        "environment": {
            "python_version": platform.python_version(),
            "os": platform.system(),
            "machine": platform.machine(),
            "runner_version": __version__,
        },
        "topology": "ipv4-loopback",
        "participants": ["loopback-host"],
        "config": config,
        "units": {"rtt_ns": "ns", "duration_ns": "ns"},
        "duration_ns": duration_ns,
        "status": "failed" if errors else "passed",
        "verification": {"passed": not errors, "payload_sha256": hashlib.sha256(payload).hexdigest()},
        "errors": errors,
        "strategy_order": list(STRATEGIES),
        "strategies": {
            name: {
                "rtt_ns": samples,
                "summary": _summary(samples) if len(samples) == config["samples"] else None,
            }
            for name, samples in observations.items()
        },
    }
