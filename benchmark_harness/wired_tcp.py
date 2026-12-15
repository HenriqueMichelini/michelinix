"""Independent requester and responder trials for EXP-002."""

import hashlib
import platform
import socket
from datetime import UTC, datetime
from ipaddress import IPv4Address
from time import monotonic_ns
from uuid import uuid4

from . import __version__
from .run import _source, payload_for
from .tcp_echo import EchoError, _request_session, _serve
from .wired_plan import EXPERIMENT_ID, SCHEMA_VERSION, strategy_position, summarize_rtt, validate_context

STARTUP_TIMEOUT_MS = 30_000
MAX_STARTUP_TIMEOUT_MS = 120_000


def _address(value, field):
    if not isinstance(value, str):
        raise ValueError(f"{field} must be an explicit unicast IPv4 address")
    address = IPv4Address(value)
    if address.is_unspecified or address.is_multicast or address.is_reserved:
        raise ValueError(f"{field} must be an explicit unicast IPv4 address")
    return address


def _endpoint(address, port, evidence_kind, role, other_address):
    primary = _address(address, "address")
    expected_evidence_kind = "loopback" if primary.is_loopback else "real-hardware"
    if evidence_kind != expected_evidence_kind:
        raise ValueError(f"the address requires evidence_kind={expected_evidence_kind!r}")
    min_port = 1 if role == "requester" else 0
    if type(port) is not int or not min_port <= port <= 65_535:
        raise ValueError(f"port must be an integer from {min_port} to 65535")

    endpoint = {"address": str(primary), "port": port}
    field = "source_address" if role == "requester" else "peer_address"
    if other_address is None:
        if not primary.is_loopback:
            raise ValueError(f"{field} is required for a non-loopback endpoint")
    else:
        other = _address(other_address, field)
        if other.is_loopback != primary.is_loopback:
            raise ValueError(f"{field} must match the endpoint's loopback scope")
        if not primary.is_loopback and other == primary:
            raise ValueError(f"{field} must differ from the responder address for real-hardware evidence")
        endpoint[field] = str(other)
    return endpoint


def _utc_now():
    return datetime.now(UTC).isoformat(timespec="microseconds").replace("+00:00", "Z")


def _manifest(plan, *, direction, repetition, strategy, evidence_kind, context, endpoint, role):
    position = strategy_position(plan, direction, repetition, strategy)
    validate_context(context, evidence_kind)
    payload = payload_for(plan)
    return {
        "schema_version": SCHEMA_VERSION,
        "run_id": str(uuid4()),
        "experiment_id": EXPERIMENT_ID,
        "role": role,
        "evidence_kind": evidence_kind,
        "direction": list(direction),
        "repetition": repetition,
        "strategy": strategy,
        "strategy_position": position,
        "config": plan,
        "context": context,
        "endpoint": endpoint,
        "source": _source(),
        "environment": {
            "python_version": platform.python_version(),
            "os": platform.system(),
            "machine": platform.machine(),
            "runner_version": __version__,
        },
        "units": {"rtt_ns": "ns", "duration_ns": "ns"},
        "started_at_utc": _utc_now(),
        "verification": {"payload_sha256": hashlib.sha256(payload).hexdigest()},
        "errors": [],
    }, payload


def _error(manifest, phase, error):
    manifest["errors"].append({"phase": phase, "type": type(error).__name__, "message": str(error)})


def _finish(manifest, started_ns):
    manifest["duration_ns"] = monotonic_ns() - started_ns
    manifest["finished_at_utc"] = _utc_now()
    passed = not manifest["errors"]
    manifest["status"] = "passed" if passed else "failed"
    manifest["verification"]["passed"] = passed


def request(
    plan, *, direction, repetition, strategy, address, port, evidence_kind, context,
    source_address=None,
):
    """Measure one strategy, keeping each RTT only after its echo has been verified."""
    endpoint = _endpoint(address, port, evidence_kind, "requester", source_address)
    manifest, payload = _manifest(
        plan, direction=direction, repetition=repetition, strategy=strategy,
        evidence_kind=evidence_kind, context=context, endpoint=endpoint, role="requester",
    )
    warmups = plan["warmup_samples"]
    requests = warmups + plan["samples"]
    verified_warmups = 0
    observations = []
    started_ns = monotonic_ns()
    try:
        exchanges = _request_session(
            (endpoint["address"], endpoint["port"]), payload, requests,
            strategy == "persistent", plan["timeout_ms"] * 1_000_000, endpoint.get("source_address"),
        )
        for index, elapsed_ns in enumerate(exchanges):
            if index < warmups:
                verified_warmups += 1
            else:
                observations.append(elapsed_ns)
        if len(observations) != plan["samples"]:
            raise EchoError("measurement returned an unexpected sample count")
    except (OSError, EchoError) as error:
        phase = "warmup" if verified_warmups < warmups else "measurement"
        _error(manifest, phase, error)

    _finish(manifest, started_ns)
    manifest.update(
        warmup_verified=verified_warmups, rtt_ns=observations, summary=summarize_rtt(observations),
    )
    return manifest


def serve(
    plan, *, direction, repetition, strategy, address, port, evidence_kind, context, ready,
    peer_address=None, startup_timeout_ms=STARTUP_TIMEOUT_MS,
):
    """Serve one strategy, announcing readiness only once the requested address is listening."""
    if type(startup_timeout_ms) is not int or not 1 <= startup_timeout_ms <= MAX_STARTUP_TIMEOUT_MS:
        raise ValueError(f"startup_timeout_ms must be an integer from 1 to {MAX_STARTUP_TIMEOUT_MS}")

    endpoint = _endpoint(address, port, evidence_kind, "responder", peer_address)
    manifest, payload = _manifest(
        plan, direction=direction, repetition=repetition, strategy=strategy,
        evidence_kind=evidence_kind, context=context, endpoint=endpoint, role="responder",
    )
    warmups = plan["warmup_samples"]
    requests = warmups + plan["samples"]
    echoes = 0

    def count_echo():
        nonlocal echoes
        echoes += 1

    started_ns = monotonic_ns()
    phase = "listen"
    try:
        with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as listener:
            listener.bind((endpoint["address"], endpoint["port"]))
            listener.listen(1)
            address, endpoint["port"] = listener.getsockname()
            ready(address, endpoint["port"])
            phase = "echo"
            _serve(
                listener, len(payload), requests, strategy == "persistent", plan["timeout_ms"] * 1_000_000,
                startup_timeout_ns=startup_timeout_ms * 1_000_000, expected_payload=payload,
                peer_address=endpoint.get("peer_address"), on_echo=count_echo,
            )
            if echoes != requests:
                raise EchoError("responder returned an unexpected echo count")
    except (OSError, EchoError) as error:
        _error(manifest, phase, error)

    _finish(manifest, started_ns)
    manifest.update(
        warmup_verified=min(warmups, echoes), samples_verified=max(0, echoes - warmups),
        startup_timeout_ms=startup_timeout_ms,
    )
    return manifest
