import contextlib
import hashlib
import io
import json
import math
import os
from pathlib import Path
import socket
from statistics import mean
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

from benchmark_harness.__main__ import _publish, main
from benchmark_harness.tcp_echo import EchoError


ROOT = Path(__file__).resolve().parents[1]
CONFIG = ROOT / "config" / "loopback-tcp.json"
RESULTS = ROOT / "results"


class BenchmarkCliTests(unittest.TestCase):
    def setUp(self):
        RESULTS.mkdir(exist_ok=True)
        temporary = TemporaryDirectory(prefix="cli-test-", dir=RESULTS)
        self.addCleanup(temporary.cleanup)
        self.directory = Path(temporary.name)
        self.output = self.directory / "run.json"
        self.config = json.loads(CONFIG.read_text(encoding="utf-8"))

    def arguments(self, config_path):
        return ["run", "--config", str(config_path), "--output", str(self.output)]

    def run_main(self, config_path):
        stderr = io.StringIO()
        with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(stderr):
            status = main(self.arguments(config_path))
        return status, stderr.getvalue()

    def read_report(self):
        return json.loads(self.output.read_text(encoding="utf-8"))

    def require_loopback(self):
        try:
            with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as listener:
                listener.bind(("127.0.0.1", 0))
                listener.listen(1)
                with socket.create_connection(listener.getsockname(), timeout=1):
                    pass
        except PermissionError as error:
            if os.environ.get("CI", "").lower() == "true":
                raise
            self.skipTest(f"IPv4 loopback is restricted: {error}")

    def test_bundled_config_runs_both_strategies(self):
        self.require_loopback()
        completed = subprocess.run(
            [sys.executable, "-B", "-m", "benchmark_harness", *self.arguments(CONFIG)],
            cwd=ROOT,
            capture_output=True,
            text=True,
            timeout=20,
        )
        self.assertEqual(completed.returncode, 0, completed.stderr)

        report = self.read_report()
        self.assertEqual(report["schema_version"], 1)
        self.assertEqual(report["experiment_id"], "EXP-001")
        self.assertEqual(report["evidence_kind"], "loopback")
        self.assertEqual(report["topology"], "ipv4-loopback")
        self.assertEqual(report["participants"], ["loopback-host"])
        self.assertEqual(report["units"], {"rtt_ns": "ns", "duration_ns": "ns"})
        self.assertIs(type(report["duration_ns"]), int)
        self.assertEqual(report["status"], "passed")
        self.assertEqual(report["errors"], [])
        self.assertEqual(report["config"], self.config)
        self.assertEqual(report["strategy_order"], ["persistent", "reconnect"])
        self.assertTrue(report["run_id"])
        self.assertTrue(report["started_at_utc"])
        self.assertTrue(report["environment"]["python_version"])
        self.assertIn("commit", report["source"])
        self.assertIn("worktree_dirty", report["source"])

        seed = self.config["seed"].to_bytes(8, byteorder="big")
        payload = hashlib.shake_256(seed).digest(self.config["payload_bytes"])
        self.assertEqual(
            report["verification"],
            {"passed": True, "payload_sha256": hashlib.sha256(payload).hexdigest()},
        )

        self.assertEqual(set(report["strategies"]), {"persistent", "reconnect"})
        for strategy, evidence in report["strategies"].items():
            with self.subTest(strategy=strategy):
                samples = evidence["rtt_ns"]
                self.assertEqual(len(samples), self.config["samples"])
                self.assertTrue(all(type(sample) is int and sample >= 0 for sample in samples))

                summary = evidence["summary"]
                ordered = sorted(samples)
                self.assertEqual(summary["min"], ordered[0])
                self.assertEqual(summary["max"], ordered[-1])
                self.assertAlmostEqual(summary["mean"], mean(samples))
                for percentile in (50, 90, 95, 99):
                    rank = math.ceil(len(samples) * percentile / 100)
                    self.assertEqual(summary[f"p{percentile}"], ordered[rank - 1])
                differences = [abs(right - left) for left, right in zip(samples, samples[1:])]
                self.assertAlmostEqual(summary["jitter"], mean(differences))

    def test_rejects_invalid_or_unsupported_configuration_before_running(self):
        cases = {
            "external host": {**self.config, "host": "192.0.2.100"},
            "wrong evidence kind": {**self.config, "evidence_kind": "real-hardware"},
            "unknown schema": {**self.config, "schema_version": 2},
            "boolean sample count": {**self.config, "samples": True},
            "unbounded payload": {**self.config, "payload_bytes": 65537},
            "zero timeout": {**self.config, "timeout_ms": 0},
            "missing seed": {key: value for key, value in self.config.items() if key != "seed"},
        }
        config_path = self.directory / "config.json"
        with patch("benchmark_harness.tcp_echo.socket.socket") as open_socket:
            for case, invalid in cases.items():
                with self.subTest(case=case):
                    config_path.write_text(json.dumps(invalid), encoding="utf-8")
                    status, error = self.run_main(config_path)
                    self.assertEqual(status, 2)
                    self.assertTrue(error)
                    self.assertFalse(self.output.exists())
            open_socket.assert_not_called()

    def test_does_not_overwrite_existing_evidence(self):
        self.output.write_text("earlier evidence\n", encoding="utf-8")
        with patch("benchmark_harness.tcp_echo.socket.socket") as open_socket:
            status, error = self.run_main(CONFIG)
        open_socket.assert_not_called()
        self.assertEqual(status, 2)
        self.assertTrue(error)
        self.assertEqual(self.output.read_text(encoding="utf-8"), "earlier evidence\n")

    def test_keeps_concurrent_evidence_and_removes_unpublished_staging_file(self):
        def publish_first(strategy, payload, warmup_samples, samples, timeout_ms, observations):
            if strategy == "persistent":
                self.output.write_text("concurrent evidence\n", encoding="utf-8")
            observations.extend([12] * samples)

        with patch("benchmark_harness.run.measure", side_effect=publish_first):
            status, error = self.run_main(CONFIG)

        self.assertEqual(status, 2, error)
        self.assertEqual(self.output.read_text(encoding="utf-8"), "concurrent evidence\n")
        self.assertEqual(list(self.directory.glob(".benchmark-*")), [])

    @unittest.skipUnless(sys.platform in ("linux", "android"), "requires Linux renameat2")
    def test_android_publication_writes_once_and_cleans_staging_files(self):
        with patch.object(sys, "getandroidapilevel", create=True):
            _publish({"status": "first"}, self.output)
            with self.assertRaises(FileExistsError):
                _publish({"status": "second"}, self.output)

        self.assertEqual(self.read_report(), {"status": "first"})
        self.assertEqual(list(self.directory.glob(".benchmark-*")), [])

    def test_android_publication_rejects_embedded_null_in_destination(self):
        invalid = self.directory / (self.output.name + "\0suffix")
        with patch.object(sys, "getandroidapilevel", create=True):
            with self.assertRaisesRegex(ValueError, "embedded null byte"):
                _publish({"status": "invalid"}, invalid)

        self.assertFalse(self.output.exists())
        self.assertEqual(list(self.directory.glob(".benchmark-*")), [])

    def test_single_sample_reports_unavailable_jitter(self):
        config_path = self.directory / "single-sample.json"
        config_path.write_text(json.dumps({**self.config, "samples": 1}), encoding="utf-8")

        def measure_once(strategy, payload, warmup_samples, samples, timeout_ms, observations):
            observations.append(42)

        with patch("benchmark_harness.run.measure", side_effect=measure_once):
            status, error = self.run_main(config_path)

        self.assertEqual(status, 0, error)
        for evidence in self.read_report()["strategies"].values():
            self.assertEqual(evidence["rtt_ns"], [42])
            self.assertEqual(evidence["summary"]["p99"], 42)
            self.assertIsNone(evidence["summary"]["jitter"])

    def test_records_socket_failure_as_failed_loopback_evidence(self):
        with patch(
            "benchmark_harness.tcp_echo.socket.socket",
            side_effect=PermissionError("test denied loopback socket"),
        ):
            status, error = self.run_main(CONFIG)

        self.assertEqual(status, 1, error)
        report = self.read_report()
        self.assertEqual(report["evidence_kind"], "loopback")
        self.assertEqual(report["status"], "failed")
        self.assertFalse(report["verification"]["passed"])
        self.assertEqual(report["errors"][0]["type"], "PermissionError")
        self.assertIn("test denied loopback socket", report["errors"][0]["message"])
        self.assertEqual(set(report["strategies"]), {"persistent", "reconnect"})
        for strategy in report["strategies"].values():
            self.assertEqual(strategy["rtt_ns"], [])
            self.assertIsNone(strategy["summary"])

    def test_partial_strategy_preserves_verified_samples_without_summary(self):
        config_path = self.directory / "partial-run-config.json"
        config_path.write_text(json.dumps({**self.config, "samples": 2}), encoding="utf-8")

        def fail_during_reconnect(strategy, payload, warmup_samples, samples, timeout_ms, observations):
            if strategy == "persistent":
                observations.extend([25, 17])
                return
            observations.append(30)
            raise EchoError("response bytes differ from the request")

        with patch("benchmark_harness.run.measure", side_effect=fail_during_reconnect):
            status, error = self.run_main(config_path)

        self.assertEqual(status, 1, error)
        report = self.read_report()
        self.assertEqual(report["status"], "failed")
        self.assertEqual(report["errors"][0]["phase"], "reconnect")
        self.assertEqual(report["errors"][0]["type"], "EchoError")
        self.assertEqual(report["strategies"]["persistent"]["rtt_ns"], [25, 17])
        self.assertEqual(report["strategies"]["persistent"]["summary"]["jitter"], 8)
        self.assertEqual(report["strategies"]["reconnect"], {"rtt_ns": [30], "summary": None})
