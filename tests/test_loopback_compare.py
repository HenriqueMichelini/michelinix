import contextlib
from copy import deepcopy
import io
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

from benchmark_harness.__main__ import main
from benchmark_harness.run import load_config, run
from benchmark_harness.tcp_echo import EchoError


ROOT = Path(__file__).resolve().parents[1]
COMMIT = "a" * 40


class LoopbackCompareTests(unittest.TestCase):
    def setUp(self):
        results = ROOT / "results"
        results.mkdir(exist_ok=True)
        scratch = TemporaryDirectory(prefix="loopback-compare-test-", dir=results)
        self.addCleanup(scratch.cleanup)
        self.directory = Path(scratch.name)
        self.config = {**load_config(ROOT / "config" / "loopback-tcp.json"), "samples": 20}

    def report(self, *, config=None, observations=None, failed=None, partial=False):
        config = self.config if config is None else config

        def measure(strategy, payload, warmup_samples, samples, timeout_ms, output):
            values = [10] * samples if observations is None else observations[strategy]
            output.extend(values[:1] if partial and strategy == failed else values)
            if strategy == failed:
                raise EchoError("simulated echo failure")

        source = {"commit": COMMIT, "worktree_dirty": False}
        with (patch("benchmark_harness.run.measure", side_effect=measure),
              patch("benchmark_harness.run._source", return_value=source)):
            return run(config)

    def save(self, name, report):
        path = self.directory / f"{name}.json"
        path.write_text(json.dumps(report), encoding="utf-8")
        return path

    def invoke(self, *paths, output_format="json"):
        arguments = ["loopback-compare", *map(str, paths)]
        if output_format:
            arguments += ["--format", output_format]
        stdout = io.StringIO()
        stderr = io.StringIO()
        with contextlib.redirect_stdout(stdout), contextlib.redirect_stderr(stderr):
            status = main(arguments)
        return status, stdout.getvalue(), stderr.getvalue()

    def read_comparison(self, *paths):
        status, stdout, stderr = self.invoke(*paths)
        self.assertEqual(status, 0, stderr)
        self.assertEqual(stderr, "")
        return json.loads(stdout)

    def assert_rejected(self, first, invalid, message):
        status, stdout, stderr = self.invoke(first, invalid)
        self.assertEqual(status, 2)
        self.assertEqual(stdout, "")
        self.assertIn(str(invalid), stderr)
        self.assertIn(message, stderr)

    def test_recomputes_percentiles_and_signed_deltas_from_raw_samples(self):
        first = self.report(observations={
            "persistent": list(range(20, 0, -1)),
            "reconnect": [108, *range(18, -1, -1)],
        })
        first["strategies"]["reconnect"]["summary"] = {"p99": 1}
        second = self.report(observations={"persistent": [10] * 20, "reconnect": [12] * 20})
        paths = self.save("first", first), self.save("second", second)
        before = [path.read_bytes() for path in paths]

        comparison = self.read_comparison(*paths)

        self.assertEqual(comparison["schema_version"], 1)
        self.assertEqual(comparison["config"], self.config)
        self.assertEqual(comparison["status"], "complete")
        self.assertEqual(comparison["coverage"], {"total": 2, "eligible": 2, "excluded": 0})
        self.assertEqual([row["path"] for row in comparison["runs"]], list(map(str, paths)))
        self.assertEqual(comparison["runs"][0]["percentiles_ns"], {
            "persistent": {"p50": 10, "p95": 19, "p99": 20},
            "reconnect": {"p50": 9, "p95": 18, "p99": 108},
        })
        self.assertEqual(comparison["runs"][0]["delta_ns"], {"p50": -1, "p95": -1, "p99": 88})
        group, = comparison["repeatability_groups"]
        self.assertEqual(group["count"], 2)
        self.assertEqual(group["run_ids"], [first["run_id"], second["run_id"]])
        self.assertEqual(group["delta_spread_ns"]["p50"], {"min": -1, "median": 0.5, "max": 2})
        self.assertEqual(group["delta_spread_ns"]["p99"], {"min": 2, "median": 45, "max": 88})
        self.assertEqual(self.invoke(*paths)[1], self.invoke(*paths)[1])
        self.assertEqual([path.read_bytes() for path in paths], before)
        self.assertEqual(set(self.directory.iterdir()), set(paths))

    def test_excludes_consistent_short_and_full_failed_runs(self):
        first = self.save("passed", self.report())
        short = self.save("short", self.report(failed="persistent", partial=True))
        failed = self.save("failed-at-end", self.report(failed="reconnect"))
        comparison = self.read_comparison(first, short, failed)

        self.assertEqual(comparison["status"], "partial")
        self.assertEqual(comparison["coverage"], {"total": 3, "eligible": 1, "excluded": 2})
        passed, incomplete, failed_after_samples = comparison["runs"]
        self.assertEqual(passed["status"], "eligible")
        self.assertEqual(incomplete["status"], "excluded")
        self.assertEqual(incomplete["sample_counts"], {"persistent": 1, "reconnect": 0})
        self.assertIn("persistent: 1/20 configured RTT samples", incomplete["reasons"])
        self.assertIn("EchoError", incomplete["reasons"][0])
        self.assertEqual(failed_after_samples["status"], "excluded")
        self.assertEqual(failed_after_samples["sample_counts"], {"persistent": 20, "reconnect": 20})
        self.assertIn("reconnect failed", failed_after_samples["reasons"][0])
        self.assertIsNone(failed_after_samples["delta_ns"])
        self.assertFalse(comparison["repeatability_groups"])
        self.assertEqual(self.read_comparison(short, failed)["status"], "partial")

    def test_pools_only_equal_clean_revisions_and_recorded_environments(self):
        reports = [self.report() for _ in range(8)]
        reports[2]["source"]["commit"] = "b" * 40
        reports[3]["environment"]["machine"] = "aarch64"
        reports[4]["environment"]["machine"] = "aarch64"
        reports[5]["source"]["worktree_dirty"] = True
        reports[6]["source"]["commit"] = None
        reports[7]["source"]["worktree_dirty"] = None
        paths = [self.save(f"run-{index}", report) for index, report in enumerate(reports)]
        comparison = self.read_comparison(*paths)

        self.assertEqual(comparison["status"], "complete")
        self.assertEqual([group["run_ids"] for group in comparison["repeatability_groups"]],
                         [[reports[index]["run_id"] for index in group] for group in ((0, 1), (3, 4))])
        for row in comparison["runs"][5:]:
            self.assertTrue(row["provenance_note"])
            self.assertEqual(row["delta_ns"], {"p50": 0, "p95": 0, "p99": 0})

    def test_rejects_incompatible_malformed_and_unreadable_inputs(self):
        original = self.report()
        first = self.save("first", original)
        for key in ("seed", "payload_bytes", "warmup_samples", "samples", "timeout_ms"):
            with self.subTest(config=key):
                other = self.report(config={**self.config, key: self.config[key] + 1})
                self.assert_rejected(first, self.save("different-workload", other), key)

        other = self.report()
        for key, value, message in (
            ("schema_version", True, "version 1"),
            ("experiment_id", "EXP-002", "version 1"),
            ("evidence_kind", "real-hardware", "loopback"),
            ("strategy_order", ["reconnect", "persistent"], "strategy order"),
            ("topology", "wired", "topology"),
            ("units", {"rtt_ns": "ms", "duration_ns": "ns"}, "nanoseconds"),
            ("verification", {"passed": True, "payload_sha256": "wrong"}, "payload digest"),
            ("status", "failed", "failed status"),
        ):
            with self.subTest(field=key):
                invalid = self.save("invalid-field", {**other, key: value})
                self.assert_rejected(first, invalid, message)

        short_passing = deepcopy(other)
        short_passing["strategies"]["reconnect"] = {"rtt_ns": [10], "summary": None}
        self.assert_rejected(first, self.save("short-pass", short_passing), "full sample counts")

        boolean_rtt = deepcopy(other)
        boolean_rtt["strategies"]["persistent"]["rtt_ns"][0] = True
        self.assert_rejected(first, self.save("boolean-rtt", boolean_rtt), "nonnegative integers")

        self.assert_rejected(first, self.directory / "missing.json", "No such file")
        garbled = self.directory / "garbled.json"
        for raw, message in ((b"{", "property name"), (b"\xff", "codec"),
                             (b'{"run_id": "x", "run_id": "y"}', "duplicate JSON field"),
                             (b'{"duration_ns": NaN}', "invalid JSON constant")):
            with self.subTest(raw=raw):
                garbled.write_bytes(raw)
                self.assert_rejected(first, garbled, message)

    def test_detects_duplicate_run_id_even_for_excluded_inputs(self):
        report = self.report(failed="reconnect", partial=True)
        first = self.save("first", report)
        for repeated in (first, self.save("copy", report)):
            with self.subTest(path=repeated):
                self.assert_rejected(first, repeated, "duplicate run_id")

    def test_accepts_legacy_recorded_rtt_above_timeout(self):
        legacy_rtt = self.config["timeout_ms"] * 1_000_000 + 1
        legacy = self.report(observations={"persistent": [10] * 20, "reconnect": [legacy_rtt] * 20})
        paths = self.save("legacy", legacy), self.save("current", self.report())
        comparison = self.read_comparison(*paths)
        self.assertEqual(comparison["runs"][0]["delta_ns"]["p99"], legacy_rtt - 10)

    def test_default_text_reports_coverage_runs_and_repeatability(self):
        reports = [self.report(), self.report(), self.report(failed="reconnect", partial=True)]
        paths = [self.save(f"run-{index}", report) for index, report in enumerate(reports)]
        status, stdout, stderr = self.invoke(*paths, output_format=None)

        self.assertEqual(status, 0, stderr)
        self.assertEqual(stderr, "")
        self.assertIn("Coverage partial, 2/3 eligible, 1 excluded", stdout)
        self.assertIn("persistent / reconnect / delta in ns", stdout)
        self.assertIn("10 / 10 / 0", stdout)
        self.assertIn("reconnect failed (EchoError)", stdout)
        self.assertIn("Repeatability groups", stdout)
        self.assertIn("P95 0 / 0.0 / 0", stdout)
        self.assertIn("no host identifier", stdout)
        first_positions = [stdout.index(report["run_id"]) for report in reports]
        self.assertEqual(first_positions, sorted(first_positions))

    def test_requires_at_least_two_reports(self):
        status, stdout, stderr = self.invoke(self.save("only", self.report()))
        self.assertEqual(status, 2)
        self.assertEqual(stdout, "")
        self.assertIn("at least two", stderr)
