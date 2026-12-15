import json
from pathlib import Path
import unittest

from benchmark_harness.run import LIMITS, load_config
from benchmark_harness.tcp_echo import STRATEGIES
from benchmark_harness.wired_plan import JITTER_ESTIMATOR, load_plan, strategy_position


PLAN = Path(__file__).resolve().parents[1] / "config" / "wired-tcp-plan.json"


class WiredTcpPlanTests(unittest.TestCase):
    def setUp(self):
        self.plan = json.loads(PLAN.read_text(encoding="utf-8"))

    def test_initial_workload_matches_supported_echo_parameters(self):
        self.assertEqual(self.plan["load"], "idle")
        self.assertIs(type(self.plan["concurrency"]), int)
        self.assertEqual(self.plan["concurrency"], 1)
        expected = {"payload_bytes": 64, "warmup_samples": 100, "samples": 2000}
        for field, expected_value in expected.items():
            with self.subTest(field=field):
                value = self.plan[field]
                minimum, maximum = LIMITS[field]
                self.assertIs(type(value), int)
                self.assertEqual(value, expected_value)
                self.assertGreaterEqual(value, minimum)
                self.assertLessEqual(value, maximum)

    def test_repetitions_pair_both_strategies_and_alternate_first_strategy(self):
        orders = self.plan["strategy_order_by_repetition"]
        self.assertEqual(len(orders), 5)
        self.assertEqual(self.plan["baseline"], "persistent")
        self.assertEqual(orders[0][0], self.plan["baseline"])
        for order in orders:
            self.assertCountEqual(order, STRATEGIES)
        for earlier, later in zip(orders, orders[1:]):
            self.assertEqual(later, earlier[::-1])

    def test_hardware_plan_cannot_be_used_as_loopback_configuration(self):
        self.assertEqual(self.plan["experiment_id"], "EXP-002")
        self.assertEqual(self.plan["evidence_kind"], "real-hardware")
        with self.assertRaises(ValueError):
            load_config(PLAN)

    def test_checked_plan_loads_and_registers_both_laptop_directions(self):
        plan = load_plan(PLAN)
        self.assertEqual(plan["directions"], [["acer", "toshiba"], ["toshiba", "acer"]])
        self.assertEqual(plan["jitter_estimator"], JITTER_ESTIMATOR)
        self.assertEqual(strategy_position(plan, ("acer", "toshiba"), 1, "persistent"), 1)
        self.assertEqual(strategy_position(plan, ("acer", "toshiba"), 2, "persistent"), 2)
        for direction, repetition, strategy in (
            (("galaxy-m31", "acer"), 1, "persistent"),
            (("acer", "toshiba"), True, "reconnect"),
            (("acer", "toshiba"), 1, "unknown"),
        ):
            with self.subTest(direction=direction, repetition=repetition, strategy=strategy):
                with self.assertRaises(ValueError):
                    strategy_position(plan, direction, repetition, strategy)
