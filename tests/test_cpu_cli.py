import json
import subprocess
import sys
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory


ROOT = Path(__file__).resolve().parents[1]
FIXTURE = ROOT / "config" / "cpu-prime-smoke.json"
REFERENCE = {"prime_count": 25, "prime_sum": 1060}


class CpuCliTests(unittest.TestCase):
    def setUp(self):
        results = ROOT / "results"
        results.mkdir(exist_ok=True)
        scratch = TemporaryDirectory(prefix="cpu-cli-test-", dir=results)
        self.addCleanup(scratch.cleanup)
        self.scratch = Path(scratch.name)

    def invoke(self, command, output, *args, plan=FIXTURE):
        return subprocess.run(
            [sys.executable, "-B", "-m", "benchmark_harness", command,
             "--plan", str(plan), "--output", str(output), *args],
            cwd=ROOT, capture_output=True, text=True, timeout=10,
        )

    def test_cpu_smoke_repeats_the_known_result(self):
        reports = []
        for name in ("first", "second"):
            output = self.scratch / f"{name}.json"
            run = self.invoke("cpu-run", output)
            self.assertEqual(run.returncode, 0, run.stderr)
            reports.append(json.loads(output.read_text(encoding="utf-8")))

        for report in reports:
            self.assertEqual(report["evidence_kind"], "local-validation")
            self.assertEqual(report["units"], {"duration_ns": "ns"})
            self.assertEqual(report["warmups_verified"], 1)
            self.assertEqual(report["result"], REFERENCE)
            self.assertEqual(len(report["durations_ns"]), 3)
            self.assertTrue(all(duration > 0 for duration in report["durations_ns"]))
            self.assertTrue(report["verification"]["passed"])
        self.assertNotEqual(reports[0]["run_id"], reports[1]["run_id"])

    def test_cpu_rejects_wrong_reference_and_retains_failed_report(self):
        plan = json.loads(FIXTURE.read_text(encoding="utf-8"))
        plan.update(warmups=0, expected={"prime_count": 25, "prime_sum": 1059})
        wrong = self.scratch / "wrong.json"
        wrong.write_text(json.dumps(plan), encoding="utf-8")
        output = self.scratch / "failed.json"

        run = self.invoke("cpu-run", output, plan=wrong)

        self.assertEqual(run.returncode, 1, run.stderr)
        report = json.loads(output.read_text(encoding="utf-8"))
        self.assertEqual(report["result"], REFERENCE)
        self.assertEqual(report["status"], "failed")
        self.assertEqual(report["durations_ns"], [])
        self.assertFalse(report["verification"]["passed"])
        self.assertIn("ReferenceMismatch", run.stderr)

    def test_partition_cli_replays_out_of_order_and_retains_missing_failure(self):
        generated = self.scratch / "partitioned.json"
        run = self.invoke("cpu-partition", generated, "--partitions", "3")
        self.assertEqual(run.returncode, 0, run.stderr)
        report = json.loads(generated.read_text(encoding="utf-8"))
        self.assertEqual(report["result"], REFERENCE)
        self.assertEqual(report["evidence_kind"], "local-validation")
        self.assertEqual([entry["stop"] for entry in report["partition_plan"]], [35, 68, 100])

        records_file = self.scratch / "records.json"
        records = report["partition_results"][::-1]
        records_file.write_text(json.dumps(records), encoding="utf-8")
        replay = self.scratch / "replay.json"
        run = self.invoke("cpu-partition", replay, "--partitions", "3", "--results", str(records_file))
        self.assertEqual(run.returncode, 0, run.stderr)
        self.assertEqual(json.loads(replay.read_text(encoding="utf-8"))["result"], REFERENCE)

        records_file.write_text(json.dumps(records[:-1]), encoding="utf-8")
        missing = self.scratch / "missing.json"
        run = self.invoke("cpu-partition", missing, "--partitions", "3", "--results", str(records_file))
        self.assertEqual(run.returncode, 1, run.stderr)
        failure = json.loads(missing.read_text(encoding="utf-8"))
        self.assertIsNone(failure["result"])
        self.assertFalse(failure["verification"]["passed"])
        self.assertIn("missing partition", run.stderr)


if __name__ == "__main__":
    unittest.main()
