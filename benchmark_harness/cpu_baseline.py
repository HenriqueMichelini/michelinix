"""Sequential prime reduction and runtime evidence for EXP-003."""

import hashlib
import json
import platform
from datetime import UTC, datetime
from math import isqrt
from time import monotonic_ns
from uuid import uuid4

from . import __version__
from .run import _source, _unique_fields


EXPERIMENT_ID = "EXP-003"
SCHEMA_VERSION = 1
NODES = ("acer", "toshiba", "galaxy-m31")
PLAN_LIMITS = {"limit": (3, 1_000_000), "warmups": (0, 10), "repetitions": (1, 20)}
RESULT_FIELDS = {"prime_count", "prime_sum"}


def load_cpu_plan(path):
    with path.open(encoding="utf-8") as stream:
        plan = json.load(stream, object_pairs_hook=_unique_fields)

    fields = PLAN_LIMITS.keys() | {"schema_version", "experiment_id", "expected"}
    if not isinstance(plan, dict) or plan.keys() != fields:
        raise ValueError(f"CPU plan must contain exactly {', '.join(sorted(fields))}")
    if type(plan["schema_version"]) is not int or plan["schema_version"] != SCHEMA_VERSION:
        raise ValueError(f"schema_version must be {SCHEMA_VERSION}")
    if plan["experiment_id"] != EXPERIMENT_ID:
        raise ValueError(f"experiment_id must be {EXPERIMENT_ID!r}")
    for field, (minimum, maximum) in PLAN_LIMITS.items():
        value = plan[field]
        if type(value) is not int or not minimum <= value <= maximum:
            raise ValueError(f"{field} must be an integer from {minimum} to {maximum}")
    expected = plan["expected"]
    if (not isinstance(expected, dict) or expected.keys() != RESULT_FIELDS
            or any(type(value) is not int or value < 0 for value in expected.values())):
        raise ValueError("expected must contain nonnegative integer prime_count and prime_sum")
    return plan


def _is_prime(candidate):
    if candidate % 2 == 0:
        return candidate == 2
    for divisor in range(3, isqrt(candidate) + 1, 2):
        if candidate % divisor == 0:
            return False
    return True


def count_primes(start, stop):
    """Count and sum the primes in [start, stop), with start at least 2."""
    prime_count = prime_sum = 0
    for candidate in range(start, stop):
        if _is_prime(candidate):
            prime_count += 1
            prime_sum += candidate
    return {"prime_count": prime_count, "prime_sum": prime_sum}


def new_cpu_report(plan, mode, node=None):
    return {
        "schema_version": SCHEMA_VERSION,
        "experiment_id": EXPERIMENT_ID,
        "run_id": str(uuid4()),
        "evidence_kind": "local-validation" if node is None else "real-hardware",
        "started_at_utc": datetime.now(UTC).isoformat(timespec="microseconds").replace("+00:00", "Z"),
        "source": _source(),
        "environment": {
            "python_version": platform.python_version(),
            "os": platform.system(),
            "machine": platform.machine(),
            "runner_version": __version__,
        },
        "plan": plan,
        "mode": mode,
        "node": node,
        "errors": [],
    }


def check_cpu_result(report, result, phase):
    expected = report["plan"]["expected"]
    if result != expected:
        report["errors"].append({
            "phase": phase, "type": "ReferenceMismatch",
            "message": f"expected {expected}, observed {result}",
        })
        return False
    return True


def finish_cpu_report(report, result):
    passed = not report["errors"]
    report.update(status="passed" if passed else "failed", result=result, verification={"passed": passed})
    if result is not None:
        encoded = json.dumps(result, sort_keys=True, separators=(",", ":")).encode("utf-8")
        report["verification"]["result_sha256"] = hashlib.sha256(encoded).hexdigest()
    return report


def run_cpu(plan, node=None):
    report = new_cpu_report(plan, "sequential", node)
    report.update(units={"duration_ns": "ns"}, durations_ns=[], warmups_verified=0)
    for index in range(plan["warmups"]):
        result = count_primes(2, plan["limit"])
        if not check_cpu_result(report, result, f"warmup-{index + 1}"):
            return finish_cpu_report(report, result)
        report["warmups_verified"] += 1

    for index in range(plan["repetitions"]):
        started_ns = monotonic_ns()
        result = count_primes(2, plan["limit"])
        duration_ns = monotonic_ns() - started_ns
        if not check_cpu_result(report, result, f"measurement-{index + 1}"):
            break
        report["durations_ns"].append(duration_ns)
    return finish_cpu_report(report, result)
