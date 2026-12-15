import hashlib
import json
import os
import socket
import unittest
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from queue import Queue
from time import monotonic_ns
from unittest.mock import MagicMock, Mock, patch

from benchmark_harness.run import payload_for
from benchmark_harness.tcp_echo import _receive_exact, _request_session
from benchmark_harness.wired_plan import LOOPBACK_CONTEXT
from benchmark_harness.wired_tcp import request, serve


PLAN = Path(__file__).resolve().parents[1] / "config" / "wired-tcp-plan.json"
LOOPBACK = "127.0.0.1"


class WiredTcpTests(unittest.TestCase):
    def setUp(self):
        self.plan = json.loads(PLAN.read_text(encoding="utf-8"))
        self.plan.update(warmup_samples=1, samples=3, timeout_ms=1_000)
        self.arguments = {
            "direction": self.plan["directions"][0],
            "repetition": 1,
            "strategy": "persistent",
            "address": LOOPBACK,
            "evidence_kind": "loopback",
            "context": LOOPBACK_CONTEXT,
        }

    def require_loopback(self):
        try:
            with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as listener:
                listener.bind((LOOPBACK, 0))
                listener.listen(1)
                with socket.create_connection(listener.getsockname(), timeout=1):
                    pass
        except PermissionError as error:
            if os.environ.get("CI", "").lower() == "true":
                raise
            self.skipTest(f"IPv4 loopback is restricted: {error}")

    def test_both_strategies_on_an_explicit_ipv4_loopback_pair(self):
        self.require_loopback()
        for position, strategy in enumerate(self.plan["strategy_order_by_repetition"][0], start=1):
            with self.subTest(strategy=strategy):
                arguments = {**self.arguments, "strategy": strategy}
                ready = Queue()
                with ThreadPoolExecutor(max_workers=1) as node:
                    future = node.submit(
                        serve, self.plan, **arguments, port=0, peer_address=LOOPBACK,
                        ready=lambda host, port: ready.put((host, port)), startup_timeout_ms=5_000,
                    )
                    host, port = ready.get(timeout=5)
                    self.assertEqual(host, LOOPBACK)
                    observed = request(self.plan, **arguments, port=port, source_address=LOOPBACK)
                    served = future.result(timeout=5)

                expected_digest = hashlib.sha256(payload_for(self.plan)).hexdigest()
                for manifest, role in ((observed, "requester"), (served, "responder")):
                    self.assertEqual(manifest["status"], "passed", manifest["errors"])
                    self.assertEqual(manifest["role"], role)
                    self.assertEqual(manifest["evidence_kind"], "loopback")
                    self.assertEqual(manifest["endpoint"]["port"], port)
                    self.assertEqual(manifest["direction"], self.plan["directions"][0])
                    self.assertEqual(manifest["strategy_position"], position)
                    self.assertEqual(manifest["warmup_verified"], 1)
                    self.assertEqual(manifest["verification"], {
                        "passed": True, "payload_sha256": expected_digest,
                    })
                    self.assertLessEqual(manifest["started_at_utc"], manifest["finished_at_utc"])
                self.assertEqual(len(observed["rtt_ns"]), 3)
                self.assertGreaterEqual(observed["summary"]["median"], 0)
                self.assertEqual(served["samples_verified"], 3)

    def test_bad_echo_preserves_verified_measurement_prefix(self):
        self.require_loopback()
        payload = payload_for(self.plan)
        bad_echo = bytes([payload[0] ^ 1]) + payload[1:]

        def reply_to_requests(listener):
            connection, _ = listener.accept()
            with connection:
                for reply in (payload, payload, bad_echo):
                    self.assertEqual(
                        _receive_exact(connection, len(payload), monotonic_ns() + 2_000_000_000),
                        payload,
                    )
                    connection.sendall(reply)

        with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as listener:
            listener.bind((LOOPBACK, 0))
            listener.listen(1)
            listener.settimeout(5)
            with ThreadPoolExecutor(max_workers=1) as node:
                future = node.submit(reply_to_requests, listener)
                port = listener.getsockname()[1]
                observed = request(self.plan, **self.arguments, port=port)
                future.result(timeout=5)

        self.assertEqual(observed["status"], "failed")
        self.assertFalse(observed["verification"]["passed"])
        self.assertEqual(observed["warmup_verified"], 1)
        self.assertEqual(len(observed["rtt_ns"]), 1)
        self.assertEqual(observed["summary"]["median"], observed["rtt_ns"][0])
        self.assertEqual(observed["errors"][0]["phase"], "measurement")
        self.assertEqual(observed["errors"][0]["type"], "EchoError")

    def test_responder_rejects_an_unexpected_payload(self):
        self.require_loopback()
        payload = payload_for(self.plan)
        ready = Queue()
        with ThreadPoolExecutor(max_workers=1) as node:
            future = node.submit(
                serve, self.plan, **self.arguments, port=0,
                ready=lambda host, port: ready.put((host, port)), startup_timeout_ms=5_000,
            )
            with socket.create_connection(ready.get(timeout=5), timeout=5) as client:
                client.sendall(bytes([payload[0] ^ 1]) + payload[1:])
                self.assertEqual(client.recv(len(payload)), b"")
            served = future.result(timeout=5)

        self.assertEqual(served["status"], "failed")
        self.assertEqual(served["warmup_verified"], 0)
        self.assertEqual(served["samples_verified"], 0)
        self.assertEqual(served["errors"][0]["type"], "EchoError")

    def test_listener_has_a_finite_startup_deadline(self):
        self.require_loopback()
        ready = Mock()
        served = serve(self.plan, **self.arguments, port=0, ready=ready, startup_timeout_ms=20)
        ready.assert_called_once_with(LOOPBACK, served["endpoint"]["port"])
        self.assertEqual(served["status"], "failed")
        self.assertEqual(served["errors"][0]["type"], "TimeoutError")
        self.assertEqual(served["samples_verified"], 0)

    def test_socket_denial_retains_failure_manifests_without_false_readiness(self):
        ready = Mock()
        with patch("benchmark_harness.wired_tcp.socket.socket", side_effect=PermissionError("denied")):
            served = serve(self.plan, **self.arguments, port=0, ready=ready)
            observed = request(self.plan, **self.arguments, port=9000)
        ready.assert_not_called()
        self.assertEqual(served["errors"][0]["phase"], "listen")
        self.assertEqual(observed["errors"][0]["phase"], "warmup")
        for manifest in (served, observed):
            self.assertEqual(manifest["status"], "failed")
            self.assertEqual(manifest["errors"][0]["type"], "PermissionError")
        self.assertEqual(observed["rtt_ns"], [])
        self.assertIsNone(observed["summary"])

    def test_unexpected_peer_is_closed_before_receiving_payload(self):
        ready = Mock()
        connection = MagicMock()
        with patch("benchmark_harness.wired_tcp.socket.socket") as open_socket:
            listener = open_socket.return_value.__enter__.return_value
            listener.getsockname.return_value = (LOOPBACK, 9000)
            listener.accept.return_value = (connection, ("127.0.0.2", 9100))
            served = serve(self.plan, **self.arguments, port=0, ready=ready, peer_address=LOOPBACK)

        self.assertEqual(served["status"], "failed")
        self.assertEqual(served["errors"][0]["type"], "EchoError")
        self.assertIn("unexpected requester address", served["errors"][0]["message"])
        connection.recv.assert_not_called()
        connection.sendall.assert_not_called()
        connection.__exit__.assert_called_once()

    def test_invalid_endpoints_fail_before_opening_a_socket(self):
        invalid = [
            {"address": "0.0.0.0"},
            {"address": "224.0.0.1"},
            {"address": "255.255.255.255"},
            {"address": "localhost"},
            {"address": "::1"},
            {"address": "192.0.2.1"},
            {"address": "192.0.2.1", "evidence_kind": "real-hardware"},
            {"address": "192.0.2.1", "evidence_kind": "real-hardware", "source_address": LOOPBACK},
            {"evidence_kind": "real-hardware"},
            {"source_address": "192.0.2.1"},
            {"port": 0},
        ]
        with patch("benchmark_harness.wired_tcp.socket.socket") as open_socket:
            for override in invalid:
                with self.subTest(override=override), self.assertRaises(ValueError):
                    request(self.plan, **{**self.arguments, "port": 9000, **override})
            for override in ({"startup_timeout_ms": 0}, {"peer_address": "192.0.2.1"}):
                with self.subTest(override=override), self.assertRaises(ValueError):
                    serve(self.plan, **self.arguments, port=0, ready=Mock(), **override)
        open_socket.assert_not_called()

    def test_nonloopback_requester_and_responder_addresses_must_differ(self):
        arguments = {**self.arguments, "address": "192.0.2.1", "evidence_kind": "real-hardware"}
        with patch("benchmark_harness.wired_tcp.socket.socket") as open_socket:
            with self.assertRaisesRegex(ValueError, "source_address must differ"):
                request(self.plan, **arguments, port=9000, source_address=arguments["address"])
            with self.assertRaisesRegex(ValueError, "peer_address must differ"):
                serve(self.plan, **arguments, port=9000, peer_address=arguments["address"], ready=Mock())
        open_socket.assert_not_called()


class TcpDeadlineTests(unittest.TestCase):
    def test_reconnect_includes_setup_and_discards_a_late_reply(self):
        now = 0
        payload = b"test"
        stream = Mock()

        def advance(elapsed_ns):
            nonlocal now
            now += elapsed_ns

        def receive(size):
            advance(5)
            return payload[:size]

        stream.bind.side_effect = lambda _: advance(2)
        stream.connect.side_effect = lambda _: advance(4)
        stream.sendall.side_effect = lambda _: advance(3)
        stream.recv.side_effect = receive
        with (
            patch("benchmark_harness.tcp_echo.socket.socket") as open_socket,
            patch("benchmark_harness.tcp_echo.monotonic_ns", side_effect=lambda: now),
        ):
            open_socket.return_value.__enter__.return_value = stream
            self.assertEqual(list(_request_session((LOOPBACK, 9000), payload, 1, True, 20, LOOPBACK)), [8])
            self.assertEqual(list(_request_session((LOOPBACK, 9000), payload, 1, False, 20, LOOPBACK)), [14])
            with self.assertRaises(TimeoutError):
                list(_request_session((LOOPBACK, 9000), payload, 1, False, 13, LOOPBACK))


if __name__ == "__main__":
    unittest.main()
