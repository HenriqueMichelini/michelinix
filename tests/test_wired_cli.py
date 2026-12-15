import json
import os
from pathlib import Path
import select
import socket
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest

from benchmark_harness.wired_plan import load_plan


ROOT = Path(__file__).resolve().parents[1]
RESULTS = ROOT / "results"
COMMAND = [sys.executable, "-B", "-m", "benchmark_harness"]


class WiredCliTests(unittest.TestCase):
    def setUp(self):
        RESULTS.mkdir(exist_ok=True)
        temporary = TemporaryDirectory(prefix="wired-cli-test-", dir=RESULTS)
        self.addCleanup(temporary.cleanup)
        self.directory = Path(temporary.name)
        self.plan_path = self.directory / "trial-plan.json"
        plan = load_plan(ROOT / "config" / "wired-tcp-plan.json")
        plan.update(warmup_samples=1, samples=4)
        plan["strategy_order_by_repetition"] = plan["strategy_order_by_repetition"][:1]
        self.plan_path.write_text(json.dumps(plan), encoding="utf-8")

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

    def run_cli(self, *args):
        return subprocess.run(
            [*COMMAND, *args], cwd=ROOT, capture_output=True, text=True, timeout=10,
        )

    def measure(self, strategy):
        responder_path = self.directory / f"{strategy}-responder.json"
        requester_path = self.directory / f"{strategy}-requester.json"
        options = [
            "--plan", str(self.plan_path), "--requester", "acer", "--responder", "toshiba",
            "--repetition", "1", "--strategy", strategy, "--address", "127.0.0.1",
        ]
        with subprocess.Popen(
            [*COMMAND, "wired-serve", *options, "--port", "0", "--startup-timeout-ms", "5000",
             "--output", str(responder_path)],
            cwd=ROOT, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True,
        ) as responder:
            try:
                readable, _, _ = select.select([responder.stdout], [], [], 5)
                self.assertTrue(readable, "responder did not report readiness")
                ready = json.loads(responder.stdout.readline())
                self.assertEqual((ready["status"], ready["address"]), ("ready", "127.0.0.1"))
                requester = self.run_cli(
                    "wired-request", *options, "--port", str(ready["port"]), "--output", str(requester_path),
                )
                self.assertEqual(requester.returncode, 0, requester.stderr)
                _, stderr = responder.communicate(timeout=5)
                self.assertEqual(responder.returncode, 0, stderr)
            finally:
                if responder.poll() is None:
                    responder.kill()

        requester = json.loads(requester_path.read_text(encoding="utf-8"))
        responder = json.loads(responder_path.read_text(encoding="utf-8"))
        self.assertEqual(requester["evidence_kind"], "loopback")
        self.assertEqual(responder["evidence_kind"], "loopback")
        self.assertEqual(len(requester["rtt_ns"]), 4)
        self.assertEqual(responder["samples_verified"], 4)
        self.assertEqual(requester["verification"], responder["verification"])
        return str(requester_path)

    def test_processes_publish_loopback_evidence_and_compare_one_blocked_direction(self):
        self.require_loopback()
        inputs = [self.measure(strategy) for strategy in ("persistent", "reconnect")]
        output = self.directory / "comparison.json"
        compared = self.run_cli(
            "wired-compare", "--plan", str(self.plan_path), "--evidence-kind", "loopback",
            "--output", str(output), "--blocked", "toshiba", "acer", "loopback coverage exercise", *inputs,
        )
        self.assertEqual(compared.returncode, 0, compared.stderr)
        report = json.loads(output.read_text(encoding="utf-8"))
        self.assertEqual(report["status"], "partial")
        self.assertEqual(report["evidence_kind"], "loopback")
        self.assertEqual(len(report["directions"][0]["cohorts"]), 1)
        self.assertFalse(report["directions"][1]["cohorts"])
        self.assertIn("loopback coverage exercise", json.dumps(report["directions"][1]))

        invalid_output = self.directory / "mixed.json"
        compared = self.run_cli(
            "wired-compare", "--plan", str(self.plan_path), "--evidence-kind", "synthetic",
            "--output", str(invalid_output), *inputs,
        )
        self.assertEqual(compared.returncode, 2)
        self.assertIn("evidence_kind", compared.stderr)
        self.assertFalse(invalid_output.exists())

    def test_comparison_with_no_runs_preserves_missing_directions(self):
        output = self.directory / "empty.json"
        compared = self.run_cli(
            "wired-compare", "--plan", str(self.plan_path), "--evidence-kind", "synthetic",
            "--output", str(output),
        )
        self.assertEqual(compared.returncode, 0, compared.stderr)
        report = json.loads(output.read_text(encoding="utf-8"))
        self.assertEqual(report["status"], "partial")
        self.assertEqual(report["evidence_kind"], "synthetic")
        self.assertEqual(len(report["directions"]), 2)
        for direction in report["directions"]:
            self.assertEqual(direction["status"], "missing")
            self.assertFalse(direction["cohorts"])
