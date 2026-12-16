import unittest

from benchmark_harness.cpu_partition import aggregate_partitions, evaluate_partition, partition_plan


KNOWN_RECORDS = [
    {
        "partition_id": 1,
        "start": 2,
        "stop": 7,
        "result": {"prime_count": 3, "prime_sum": 10},
        "sha256": "0745f6d2531ccc98448e3eda8059d5da1aeddeea6ca7cf175a35cdbe08f9b65c",
    },
    {
        "partition_id": 2,
        "start": 7,
        "stop": 12,
        "result": {"prime_count": 2, "prime_sum": 18},
        "sha256": "a226db4a6b17edf8914c7fa88ba7736d37f8e7418fec05a11dfcdd9645dd7852",
    },
    {
        "partition_id": 3,
        "start": 12,
        "stop": 16,
        "result": {"prime_count": 1, "prime_sum": 13},
        "sha256": "838350d429f9609b80e5a7c78860244d04e609f91ce572934116a8744acb9222",
    },
]


class CpuPartitionTests(unittest.TestCase):
    def test_plan_covers_an_uneven_interval_with_deterministic_ids(self):
        expected = [
            {"partition_id": 1, "start": 2, "stop": 7},
            {"partition_id": 2, "start": 7, "stop": 12},
            {"partition_id": 3, "start": 12, "stop": 16},
        ]

        self.assertEqual(partition_plan(16, 3), expected)
        self.assertEqual(partition_plan(16, 3), expected)

    def test_rejects_invalid_limits_or_partition_counts(self):
        for limit in (2, 16.0, True):
            with self.subTest(limit=limit), self.assertRaisesRegex(ValueError, "limit must be"):
                partition_plan(limit, 1)
        for limit, partitions in ((16, 0), (16, 15), (16, 3.0), (16, True), (2000, 1025)):
            with (self.subTest(limit=limit, partitions=partitions),
                  self.assertRaisesRegex(ValueError, "partitions must be")):
                partition_plan(limit, partitions)

    def test_aggregates_known_records_arriving_out_of_order(self):
        plan = partition_plan(16, 3)

        self.assertEqual(
            aggregate_partitions(plan, KNOWN_RECORDS[::-1]),
            {"prime_count": 6, "prime_sum": 41},
        )

    def test_one_partition_reduces_to_the_known_result(self):
        plan = partition_plan(16, 1)

        self.assertEqual(plan, [{"partition_id": 1, "start": 2, "stop": 16}])
        self.assertEqual(
            aggregate_partitions(plan, [evaluate_partition(plan[0])]),
            {"prime_count": 6, "prime_sum": 41},
        )

    def test_worker_record_includes_the_result_and_canonical_digest(self):
        partition = {"stop": 7, "partition_id": 1, "start": 2}

        self.assertEqual(evaluate_partition(partition), KNOWN_RECORDS[0])

    def test_rejects_invalid_records_with_a_specific_error(self):
        plan = partition_plan(16, 3)
        first, second, third = KNOWN_RECORDS
        unexpected = evaluate_partition({"partition_id": 4, "start": 12, "stop": 16})
        overlap = evaluate_partition({"partition_id": 2, "start": 6, "stop": 12})
        out_of_plan = evaluate_partition({"partition_id": 3, "start": 12, "stop": 17})
        corrupt = {**first, "result": {"prime_count": 3, "prime_sum": 11}}
        malformed = {**first, "result": {"prime_count": True, "prime_sum": 10}}
        cases = {
            "missing partition IDs 1, 2, 3": [],
            "missing partition IDs 2": [first, third],
            "duplicate partition ID 1": [first, first, second, third],
            "unexpected partition ID 4": [first, second, unexpected],
            "overlapping bounds for partition ID 2": [overlap, third, first],
            "out-of-plan bounds for partition ID 3": [first, second, out_of_plan],
            "corrupt digest for partition ID 1": [corrupt, second, third],
            "malformed result for partition ID 1": [malformed, second, third],
        }

        for message, records in cases.items():
            with self.subTest(message=message), self.assertRaisesRegex(ValueError, message):
                aggregate_partitions(plan, records)

    def test_rejects_records_in_a_non_array_value(self):
        plan = partition_plan(16, 3)
        for records in ({}, "", None):
            with self.subTest(records=records), self.assertRaisesRegex(ValueError, "malformed records"):
                aggregate_partitions(plan, records)

    def test_rejects_overlapping_or_gapped_plan(self):
        plan = partition_plan(16, 3)
        for start, message in ((6, "overlapping bounds in plan"), (8, "gap before partition ID 2")):
            invalid = [plan[0], {**plan[1], "start": start}, plan[2]]
            with self.subTest(start=start), self.assertRaisesRegex(ValueError, message):
                aggregate_partitions(invalid, KNOWN_RECORDS)
