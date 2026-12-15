import contextlib
from datetime import UTC, datetime, timedelta
import hashlib
import io
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from benchmark_harness.__main__ import main
from benchmark_harness.wired_plan import load_plan, strategy_position
from benchmark_harness.wired_report import compare


ROOT = Path(__file__).resolve().parents[1]
PLAN = ROOT / "config" / "wired-tcp-plan.json"
RESULTS = ROOT / "results"
FORWARD = ("acer", "toshiba")
REVERSE = FORWARD[::-1]
PERSISTENT = list(range(10, 30))
RECONNECT = [*range(40, 59), 70]


class WiredReportTests(unittest.TestCase):
    def setUp(self):
        RESULTS.mkdir(exist_ok=True)
        temporary = TemporaryDirectory(prefix="wired-report-test-", dir=RESULTS)
        self.addCleanup(temporary.cleanup)
        self.directory = Path(temporary.name)
        self.plan = {
            **load_plan(PLAN),
            "warmup_samples": 2,
            "samples": 20,
            "strategy_order_by_repetition": [["persistent", "reconnect"], ["reconnect", "persistent"]],
        }
        self.plan_path = self.write("plan", self.plan)

    def write(self, name, value):
        path = self.directory / f"{name}.json"
        path.write_text(json.dumps(value), encoding="utf-8")
        return path

    def manifest(self, strategy, repetition=1, direction=FORWARD, *, offset=0):
        position = strategy_position(self.plan, direction, repetition, strategy)
        started = datetime(2026, 1, 1, tzinfo=UTC) + timedelta(seconds=repetition * 10 + position * 2)
        payload = hashlib.shake_256(self.plan["seed"].to_bytes(8, "big")).digest(self.plan["payload_bytes"])
        timeline = {
            "started_at_utc": started.isoformat(timespec="microseconds"),
            "finished_at_utc": (started + timedelta(microseconds=1)).isoformat(timespec="microseconds"),
            "duration_ns": 1_000,
        }
        return {
            "schema_version": 1,
            "run_id": f"{direction[0]}-{direction[1]}-{repetition}-{strategy}",
            "experiment_id": "EXP-002",
            "role": "requester",
            "evidence_kind": "synthetic",
            "config": self.plan,
            "direction": list(direction),
            "repetition": repetition,
            "strategy": strategy,
            "strategy_position": position,
            **timeline,
            "source": {"commit": "a" * 40, "worktree_dirty": False},
            "environment": {"python_version": "3.11", "os": "test", "machine": "test", "runner_version": "test"},
            "context": {"topology": "wired LAN", "conditions": "idle", "path_evidence": "synthetic wired route"},
            "endpoint": {"address": "192.0.2.2", "port": 1024 + position, "source_address": "192.0.2.1"},
            "status": "passed",
            "units": {"rtt_ns": "ns", "duration_ns": "ns"},
            "verification": {"passed": True, "payload_sha256": hashlib.sha256(payload).hexdigest()},
            "errors": [],
            "warmup_verified": self.plan["warmup_samples"],
            "rtt_ns": [sample + offset for sample in (PERSISTENT if strategy == "persistent" else RECONNECT)],
            "summary": {"p99": 99999},
        }

    def report(self, *runs, blocked=None):
        paths = [self.write(f"input-{index}", run) for index, run in enumerate(runs)]
        return compare(self.plan, paths, evidence_kind="synthetic", blocked=blocked or {})

    def test_paired_medians_tails_jitter_and_spread_in_both_orders(self):
        report = self.report(
            self.manifest("reconnect", 2, offset=10), self.manifest("reconnect"),
            self.manifest("persistent", 2, offset=3), self.manifest("persistent"),
        )
        self.assertEqual(report["evidence_kind"], "synthetic")
        self.assertEqual(report["status"], "partial")
        self.assertEqual(report["coverage"], {
            "planned_repetitions": 4, "planned_directions": 2, "directions_with_pairs": 1,
            "paired": 2, "failed": 0, "ineligible": 0, "missing": 2, "blocked": 0,
        })
        forward, reverse = report["directions"]
        self.assertEqual(forward["status"], "complete")
        self.assertEqual(reverse["status"], "missing")
        first, second = forward["repetitions"]
        self.assertEqual(first["delta_ns"], {"median": 30, "p95": 30, "p99": 41})
        self.assertEqual(second["delta_ns"], {"median": 37, "p95": 37, "p99": 48})
        self.assertEqual(first["planned_order"], ["persistent", "reconnect"])
        self.assertEqual(second["planned_order"], ["reconnect", "persistent"])
        reconnect = first["attempts"]["reconnect"][0]
        self.assertEqual(reconnect["sample_count"], 20)
        self.assertEqual(reconnect["warmup_verified"], 2)
        self.assertEqual(reconnect["errors"], [])
        self.assertEqual(reconnect["summary_ns"], {
            "min": 40, "median": 49.5, "p95": 58, "p99": 70, "max": 70, "jitter": 30 / 19,
        })
        self.assertTrue(Path(reconnect["path"]).is_file())
        cohort, = forward["cohorts"]
        self.assertEqual(cohort["paired_repetitions"], [1, 2])
        self.assertEqual(cohort["delta_spread_ns"]["p99"], {"min": 41, "median": 44.5, "max": 48})
        self.assertEqual(cohort["by_first_strategy"]["persistent"]["paired_repetitions"], [1])
        self.assertEqual(cohort["by_first_strategy"]["reconnect"]["paired_repetitions"], [2])

    def test_failed_prefix_and_blocked_and_unattempted_directions_remain_visible(self):
        failure = self.manifest("persistent")
        failure["status"] = "failed"
        failure["verification"]["passed"] = False
        failure["rtt_ns"] = [53, 40]
        failure["errors"] = [{"phase": "measurement", "type": "TimeoutError", "message": "fixture timed out"}]
        report = self.report(failure, blocked={REVERSE: "wired path unavailable"})
        self.assertEqual(report["coverage"]["failed"], 1)
        self.assertEqual(report["coverage"]["blocked"], 2)
        self.assertEqual(report["coverage"]["missing"], 1)
        forward, reverse = report["directions"]
        self.assertEqual(reverse["status"], "blocked")
        self.assertEqual(reverse["blocked_reason"], "wired path unavailable")
        first, second = forward["repetitions"]
        self.assertEqual(first["status"], "failed")
        self.assertEqual(second["status"], "missing")
        self.assertIn("reconnect: missing", first["reasons"])
        self.assertEqual(forward["cohorts"], [])
        failed, = first["attempts"]["persistent"]
        self.assertEqual(failed["errors"], failure["errors"])
        self.assertEqual(failed["sample_count"], 2)
        self.assertEqual(failed["summary_ns"]["jitter"], 13)

    def test_duplicate_attempts_and_reused_ids_are_ineligible(self):
        persistent = self.manifest("persistent")
        reconnect = self.manifest("reconnect")
        distinct_attempt = {**persistent, "run_id": "second-try"}
        for duplicate in (persistent, distinct_attempt):
            with self.subTest(duplicate=duplicate["run_id"]):
                report = self.report(persistent, duplicate, reconnect)
                first = report["directions"][0]["repetitions"][0]
                self.assertEqual(first["status"], "ineligible")
                self.assertEqual(len(first["attempts"]["persistent"]), 2)
                self.assertIn("persistent: duplicate attempts", first["reasons"])
        report = self.report(persistent, {**reconnect, "run_id": persistent["run_id"]})
        first = report["directions"][0]["repetitions"][0]
        self.assertEqual(first["status"], "ineligible")
        self.assertTrue(any("duplicate run_id" in reason for reason in first["reasons"]))

    def test_detects_ineligible_pair_conditions(self):
        persistent = self.manifest("persistent")
        reconnect = self.manifest("reconnect")
        cases = [
            ({"context": {**reconnect["context"], "conditions": "loaded"}}, "differ in context"),
            ({"config": {**self.plan, "concurrency": True}}, "configuration differs"),
            ({"source": {**reconnect["source"], "commit": "b" * 40}}, "differ in source"),
            ({"endpoint": {**reconnect["endpoint"], "source_address": "192.0.2.3"}}, "differ in requester_address"),
            ({"rtt_ns": [10]}, "echo counts differ"),
            ({"rtt_ns": [*RECONNECT[:-1], self.plan["timeout_ms"] * 1_000_000 + 1]}, "exceeds the planned"),
            ({"verification": {"passed": True, "payload_sha256": "b" * 64}}, "payload digest differs"),
            ({"strategy_position": 1}, "position differs"),
            ({"started_at_utc": persistent["started_at_utc"]}, "timestamps overlap"),
        ]
        for changes, message in cases:
            with self.subTest(changes=changes):
                forward = self.report(persistent, {**reconnect, **changes})["directions"][0]
                first = forward["repetitions"][0]
                self.assertEqual(first["status"], "ineligible")
                self.assertTrue(any(message in reason for reason in first["reasons"]), first["reasons"])
                self.assertEqual(forward["cohorts"], [])

    def test_never_pools_repetitions_with_different_conditions(self):
        second = [self.manifest(strategy, 2) for strategy in ("persistent", "reconnect")]
        for run in second:
            run["context"]["conditions"] = "also idle but different power state"
        report = self.report(self.manifest("persistent"), self.manifest("reconnect"), *second)
        cohorts = report["directions"][0]["cohorts"]
        self.assertEqual([cohort["paired_repetitions"] for cohort in cohorts], [[1], [2]])
        self.assertIsNone(cohorts[0]["by_first_strategy"]["reconnect"]["delta_spread_ns"])

    def test_rejects_mixed_labels_other_experiments_and_responder_files(self):
        for changes, message in (
            ({"evidence_kind": "loopback"}, "evidence_kind"),
            ({"experiment_id": "EXP-001"}, "EXP-002 version 1 requester"),
            ({"role": "responder"}, "EXP-002 version 1 requester"),
            ({"rtt_ns": [False]}, "nonnegative integers"),
        ):
            with self.subTest(changes=changes), self.assertRaisesRegex(ValueError, message):
                self.report(self.manifest("persistent"), {**self.manifest("reconnect"), **changes})

    def test_hardware_label_requires_distinct_explicit_non_loopback_addresses(self):
        manifest = self.manifest("persistent")
        manifest["evidence_kind"] = "real-hardware"
        for changes, message in (
            ({"address": "127.0.0.1"}, "distinct non-loopback"),
            ({"source_address": "127.0.0.1"}, "distinct non-loopback"),
            ({"source_address": None}, "distinct non-loopback"),
            ({"source_address": manifest["endpoint"]["address"]}, "distinct non-loopback"),
            ({"address": "0.0.0.0"}, "explicit unicast"),
            ({"source_address": "224.0.0.1"}, "explicit unicast"),
            ({"source_address": "255.255.255.255"}, "explicit unicast"),
        ):
            attempt = {**manifest, "endpoint": {**manifest["endpoint"], **changes}}
            path = self.write("relabelled-fixture", attempt)
            with self.subTest(changes=changes), self.assertRaisesRegex(ValueError, message):
                compare(self.plan, [path], evidence_kind="real-hardware", blocked={})

    def test_cli_publishes_synthetic_partial_report_and_keeps_existing_output(self):
        paths = [self.write(strategy, self.manifest(strategy)) for strategy in ("persistent", "reconnect")]
        output = self.directory / "comparison.json"
        command = [
            "wired-compare", "--plan", str(self.plan_path), "--evidence-kind", "synthetic", "--output", str(output),
            "--blocked", *REVERSE, "fixture path pending", *(str(path) for path in paths),
        ]
        with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()):
            self.assertEqual(main(command), 0)
            report = json.loads(output.read_text(encoding="utf-8"))
            self.assertEqual(main(command), 2)
        self.assertEqual(report["evidence_kind"], "synthetic")
        self.assertEqual(report["coverage"]["paired"], 1)
        self.assertEqual(report["coverage"]["blocked"], 2)
        self.assertEqual(json.loads(output.read_text(encoding="utf-8")), report)


if __name__ == "__main__":
    unittest.main()
