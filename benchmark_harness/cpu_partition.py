"""Plan and reduce independent partitions of the CPU reference workload."""

import hashlib
import json

from .cpu_baseline import RESULT_FIELDS, count_primes


MAX_PARTITIONS = 1024
PARTITION_FIELDS = {"partition_id", "start", "stop"}
RECORD_FIELDS = PARTITION_FIELDS | {"result", "sha256"}


def partition_plan(limit, partitions):
    """Split [2, limit) into nonempty ranges, assigning larger ranges first."""
    if type(limit) is not int or limit < 3:
        raise ValueError("limit must be an integer of at least 3")
    maximum = min(limit - 2, MAX_PARTITIONS)
    if type(partitions) is not int or not 1 <= partitions <= maximum:
        raise ValueError(f"partitions must be an integer from 1 to {maximum}")

    width, remainder = divmod(limit - 2, partitions)
    plan = []
    start = 2
    for partition_id in range(1, partitions + 1):
        stop = start + width + (partition_id <= remainder)
        plan.append({"partition_id": partition_id, "start": start, "stop": stop})
        start = stop
    return plan


def _digest(record):
    encoded = json.dumps(record, sort_keys=True, separators=(",", ":")).encode("utf-8")
    return hashlib.sha256(encoded).hexdigest()


def _read_partition(value, fields, label):
    if not isinstance(value, dict) or value.keys() != fields:
        raise ValueError(f"malformed {label}: expected fields {', '.join(sorted(fields))}")
    partition_id, start, stop = value["partition_id"], value["start"], value["stop"]
    if type(partition_id) is not int or partition_id < 1:
        raise ValueError(f"malformed {label}: partition ID must be a positive integer")
    if type(start) is not int or type(stop) is not int or not 2 <= start < stop:
        raise ValueError(
            f"malformed {label} for partition ID {partition_id}: expected integer bounds 2 <= start < stop"
        )
    return partition_id, start, stop


def evaluate_partition(partition):
    """Evaluate a planned range and bind its result to its ID and bounds."""
    _, start, stop = _read_partition(partition, PARTITION_FIELDS, "partition")
    record = {**partition, "result": count_primes(start, stop)}
    return {**record, "sha256": _digest(record)}


def _plan_bounds(plan):
    if not isinstance(plan, (list, tuple)) or not 1 <= len(plan) <= MAX_PARTITIONS:
        raise ValueError(f"malformed plan: expected 1 to {MAX_PARTITIONS} partitions")
    expected = {}
    previous_stop = 2
    for position, partition in enumerate(plan, 1):
        partition_id, start, stop = _read_partition(partition, PARTITION_FIELDS, "planned partition")
        if partition_id != position:
            raise ValueError(f"malformed plan: expected partition ID {position}, got {partition_id}")
        if start < previous_stop:
            raise ValueError(f"overlapping bounds in plan for partition ID {partition_id}")
        if start > previous_stop:
            raise ValueError(f"malformed plan: gap before partition ID {partition_id}")
        expected[partition_id] = (start, stop)
        previous_stop = stop
    return expected, previous_stop


def aggregate_partitions(plan, records):
    """Validate and combine exactly one result per range, in any arrival order."""
    expected, limit = _plan_bounds(plan)
    if not isinstance(records, (list, tuple)):
        raise ValueError("malformed records: expected a list or tuple of partition records")

    seen = set()
    prime_count = prime_sum = 0
    for record in records:
        partition_id, start, stop = _read_partition(record, RECORD_FIELDS, "partition record")
        if partition_id not in expected:
            raise ValueError(f"unexpected partition ID {partition_id}")
        if partition_id in seen:
            raise ValueError(f"duplicate partition ID {partition_id}")
        planned_start, planned_stop = expected[partition_id]
        if (start, stop) != (planned_start, planned_stop):
            # Test against the neighboring planned ranges regardless of arrival order.
            if start < planned_start or max(start, planned_stop) < min(stop, limit):
                raise ValueError(f"overlapping bounds for partition ID {partition_id}")
            raise ValueError(f"out-of-plan bounds for partition ID {partition_id}")

        result = record["result"]
        if (not isinstance(result, dict) or result.keys() != RESULT_FIELDS
                or any(type(value) is not int or value < 0 for value in result.values())):
            raise ValueError(
                f"malformed result for partition ID {partition_id}: expected nonnegative integer prime_count and prime_sum"
            )
        payload = record.copy()
        digest = payload.pop("sha256")
        if not isinstance(digest, str) or digest != _digest(payload):
            raise ValueError(f"corrupt digest for partition ID {partition_id}")

        seen.add(partition_id)
        prime_count += result["prime_count"]
        prime_sum += result["prime_sum"]

    missing = expected.keys() - seen
    if missing:
        raise ValueError(f"missing partition IDs {', '.join(map(str, sorted(missing)))}")
    return {"prime_count": prime_count, "prime_sum": prime_sum}
