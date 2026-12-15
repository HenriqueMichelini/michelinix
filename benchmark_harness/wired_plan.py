"""Load the registered EXP-002 workload and summarize verified RTTs."""

import json
from statistics import median

from .run import LIMITS, _unique_fields, adjacent_jitter, nearest_rank, payload_for
from .tcp_echo import STRATEGIES

EXPERIMENT_ID = "EXP-002"
SCHEMA_VERSION = 1
EVIDENCE_KINDS = ("loopback", "synthetic", "real-hardware")
JITTER_ESTIMATOR = "mean-absolute-successive-rtt-difference"
LOOPBACK_CONTEXT = {
    "topology": "ipv4-loopback",
    "path_evidence": "IPv4 loopback endpoints on the same host",
    "conditions": "local harness verification",
}
PLAN_LABELS = {
    "experiment_id": EXPERIMENT_ID,
    "evidence_kind": "real-hardware",
    "baseline": STRATEGIES[0],
    "load": "idle",
    "jitter_estimator": JITTER_ESTIMATOR,
}
PLAN_LIMITS = {key: LIMITS[key] for key in (
    "seed", "payload_bytes", "warmup_samples", "samples", "timeout_ms"
)}
PLAN_LIMITS.update(schema_version=(SCHEMA_VERSION, SCHEMA_VERSION), concurrency=(1, 1))


def _load_json(path):
    with path.open(encoding="utf-8") as stream:
        return json.load(stream, object_pairs_hook=_unique_fields)


def _node_id(value):
    return isinstance(value, str) and bool(value) and all(
        character.isascii() and (character.isalnum() or character in "-_.")
        for character in value
    )


def load_plan(path):
    plan = _load_json(path)
    expected_fields = PLAN_LABELS.keys() | PLAN_LIMITS.keys() | {
        "directions", "strategy_order_by_repetition",
    }
    if not isinstance(plan, dict) or plan.keys() != expected_fields:
        raise ValueError(f"trial plan must contain exactly {', '.join(sorted(expected_fields))}")
    for key, expected in PLAN_LABELS.items():
        if plan[key] != expected:
            raise ValueError(f"trial plan {key} must be {expected!r}")
    for key, (minimum, maximum) in PLAN_LIMITS.items():
        if type(plan[key]) is not int or not minimum <= plan[key] <= maximum:
            raise ValueError(f"trial plan {key} must be an integer from {minimum} to {maximum}")

    directions = plan["directions"]
    if not isinstance(directions, list) or not directions:
        raise ValueError("trial plan must list at least one ordered direction")
    seen = set()
    for direction in directions:
        if (not isinstance(direction, list) or len(direction) != 2
                or not all(map(_node_id, direction)) or direction[0] == direction[1]):
            raise ValueError("each trial plan direction must have two distinct logical node IDs")
        pair = tuple(direction)
        if pair in seen:
            raise ValueError(f"duplicate trial plan direction {pair}")
        seen.add(pair)

    orders = plan["strategy_order_by_repetition"]
    if not isinstance(orders, list) or not orders:
        raise ValueError("trial plan must list at least one paired repetition")
    expected = list(STRATEGIES)
    for order in orders:
        if order != expected:
            raise ValueError("trial plan repetitions must pair both strategies and alternate order, starting with persistent")
        expected = expected[::-1]
    return plan


def strategy_position(plan, direction, repetition, strategy):
    if not isinstance(direction, (tuple, list)) or list(direction) not in plan["directions"]:
        raise ValueError(f"direction {direction} is absent from the trial plan")
    orders = plan["strategy_order_by_repetition"]
    if type(repetition) is not int or not 1 <= repetition <= len(orders):
        raise ValueError(f"repetition must be an integer from 1 to {len(orders)}")
    if strategy not in STRATEGIES:
        raise ValueError(f"unknown trial strategy {strategy!r}")
    return orders[repetition - 1].index(strategy) + 1


def validate_context(context, evidence_kind):
    keys = LOOPBACK_CONTEXT.keys()
    if (not isinstance(context, dict) or context.keys() != keys
            or not all(isinstance(value, str) and value.strip() for value in context.values())):
        raise ValueError("trial context must contain nonempty topology, path_evidence and conditions strings")
    if evidence_kind == "loopback" and context["topology"] != LOOPBACK_CONTEXT["topology"]:
        raise ValueError("loopback evidence requires ipv4-loopback topology")
    if evidence_kind == "real-hardware" and context["topology"] == LOOPBACK_CONTEXT["topology"]:
        raise ValueError("real-hardware evidence requires a wired topology")
    return context


def load_context(path, evidence_kind):
    if path is None and evidence_kind != "loopback":
        raise ValueError("real-hardware operation requires --context with wired route and conditions evidence")
    context = _load_json(path) if path is not None else LOOPBACK_CONTEXT.copy()
    return validate_context(context, evidence_kind)


def summarize_rtt(observations):
    if not observations:
        return None
    ordered = sorted(observations)
    return {
        "min": ordered[0],
        "median": median(ordered),
        "p95": nearest_rank(ordered, 95),
        "p99": nearest_rank(ordered, 99),
        "max": ordered[-1],
        "jitter": adjacent_jitter(observations),
    }
