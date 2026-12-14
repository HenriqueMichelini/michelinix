"""Bounded, single-request-at-a-time TCP echo on IPv4 loopback."""

import socket
from concurrent.futures import ThreadPoolExecutor
from contextlib import contextmanager, nullcontext
from time import monotonic_ns

STRATEGIES = ("persistent", "reconnect")


class EchoError(Exception):
    """The session did not produce the expected echoes."""


def _time_left(deadline_ns):
    remaining_ns = deadline_ns - monotonic_ns()
    if remaining_ns <= 0:
        raise TimeoutError("TCP echo deadline exceeded")
    return remaining_ns / 1_000_000_000


def _receive_exact(connection, size, deadline_ns):
    data = bytearray()
    while len(data) < size:
        connection.settimeout(_time_left(deadline_ns))
        chunk = connection.recv(size - len(data))
        if not chunk:
            raise EchoError(f"peer closed after {len(data)} of {size} bytes")
        data.extend(chunk)
    return data


def _serve(listener, frame_size, requests, persistent, timeout_ns):
    connection_count = 1 if persistent else requests
    frames_per_connection = requests if persistent else 1
    listener.settimeout(timeout_ns / 1_000_000_000)
    for _ in range(connection_count):
        connection, _ = listener.accept()
        with connection:
            for _ in range(frames_per_connection):
                deadline_ns = monotonic_ns() + timeout_ns
                payload = _receive_exact(connection, frame_size, deadline_ns)
                connection.settimeout(_time_left(deadline_ns))
                connection.sendall(payload)


@contextmanager
def _connect(address, deadline_ns):
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as connection:
        connection.settimeout(_time_left(deadline_ns))
        connection.connect(address)
        yield connection


def _request(address, connection, payload, timeout_ns):
    started_ns = monotonic_ns()
    deadline_ns = started_ns + timeout_ns
    scope = nullcontext(connection) if connection is not None else _connect(address, deadline_ns)
    with scope as active_connection:
        active_connection.settimeout(_time_left(deadline_ns))
        active_connection.sendall(payload)
        actual = _receive_exact(active_connection, len(payload), deadline_ns)
        elapsed_ns = monotonic_ns() - started_ns

    if actual != payload:
        raise EchoError("response bytes differ from the request")
    return elapsed_ns


def measure(strategy, payload, warmup_samples, samples, timeout_ms, observations):
    """Append verified measured requests in order, preserving progress on failure."""
    requests = warmup_samples + samples
    persistent = strategy == "persistent"
    timeout_ns = timeout_ms * 1_000_000

    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as listener:
        listener.bind(("127.0.0.1", 0))
        listener.listen(1)
        address = listener.getsockname()

        with ThreadPoolExecutor(max_workers=1) as server:
            served = server.submit(
                _serve, listener, len(payload), requests, persistent, timeout_ns
            )
            session = (
                _connect(address, monotonic_ns() + timeout_ns) if persistent else nullcontext()
            )
            with session as connection:
                for index in range(requests):
                    elapsed_ns = _request(address, connection, payload, timeout_ns)
                    if index >= warmup_samples:
                        observations.append(elapsed_ns)
            served.result()
