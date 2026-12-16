import json
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

from benchmark_harness.cpu_partition import evaluate_partition, partition_plan
from scripts import cpu_comparison


class CpuComparisonTests(unittest.TestCase):
    def test_pinned_peer_invocation_transfers_assignment_as_data(self):
        options = SimpleNamespace(
            coordinator="acer", output=Path("results/attempt"), known_hosts=Path("results/host-keys"),
            peer=[("toshiba", "worker@192.168.2.5", "192.168.2.4", "22", "/home/worker/work tree")],
        )
        peer = cpu_comparison._targets(options, "test-run")["toshiba"]
        assignment = {"run_id": "test-run", "node": "toshiba"}
        with patch("scripts.cpu_comparison.subprocess.run") as run:
            cpu_comparison._invoke(peer, "stage", assignment)

        command = run.call_args.args[0]
        self.assertEqual(command[:7], ["ssh", "-F", "none", "-T", "-b", "192.168.2.4", "-p"])
        self.assertIn("StrictHostKeyChecking=yes", command)
        self.assertTrue(any(value.startswith("UserKnownHostsFile=") for value in command))
        self.assertEqual(command[-2], "192.168.2.5")
        self.assertIn("cd '/home/worker/work tree' && python3", command[-1])
        self.assertTrue(command[-1].endswith("--directory results/eng-004-workers/test-run/toshiba"))
        self.assertEqual(json.loads(run.call_args.kwargs["input"]), assignment)
        self.assertEqual(run.call_args.kwargs["timeout"], cpu_comparison.STEP_TIMEOUT_SECONDS)

    def test_outside_results_directory_is_rejected(self):
        with self.assertRaisesRegex(ValueError, "inside the checkout"):
            cpu_comparison._result_directory(Path("docs/eng-004"))

    def test_wrong_worker_assignment_is_rejected(self):
        plan = partition_plan(100, 2)
        assignments = {
            "local-1": {"run_id": "expected-run", "partition": plan[0]},
            "local-2": {"run_id": "expected-run", "partition": plan[1]},
        }
        worker = {"assignment": {**assignments["local-1"], "run_id": "earlier-run"}}
        with self.assertRaisesRegex(ValueError, "wrong assignment"):
            cpu_comparison._aggregate(
                plan, assignments, {"local-1": json.dumps(worker)},
                {"evidence_kind": "local-validation"}, Path("results/attempt"),
            )

    def test_missing_worker_is_rejected_after_retaining_completed_record(self):
        plan = partition_plan(100, 2)
        assignment = {"run_id": "test-run", "partition": plan[0]}
        worker = {"assignment": assignment, "record": evaluate_partition(plan[0])}
        with patch("scripts.cpu_comparison._publish") as publish:
            with self.assertRaisesRegex(ValueError, "missing partition IDs 2"):
                cpu_comparison._aggregate(
                    plan, {"local-1": assignment}, {"local-1": json.dumps(worker)},
                    {"evidence_kind": "local-validation"}, Path("results/attempt"),
                )
        publish.assert_called_once_with(worker, Path("results/attempt/local-1-worker.json"))


if __name__ == "__main__":
    unittest.main()
