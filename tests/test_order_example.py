"""Contract for the standalone example. No plugin or network access required."""
import json
from pathlib import Path
import runpy
import subprocess
import sys
import tempfile
import unittest


SCRIPT = Path(__file__).resolve().parents[1] / "examples" / "order_check.py"
example = runpy.run_path(str(SCRIPT))


class OrderExampleTests(unittest.TestCase):
    def run_case(self, *args, code=0):
        with tempfile.TemporaryDirectory() as root:
            # No project imports or dependency on the current working directory.
            result = subprocess.run(
                [sys.executable, "-I", "-S", str(SCRIPT), *args],
                cwd=root, capture_output=True, text=True, timeout=10,
            )
            self.assertEqual(result.returncode, code, result.stderr)
            self.assertEqual(list(Path(root).iterdir()), [])
            return result

    def test_demo_verdict_is_separate_from_the_deliberate_failure(self):
        result = self.run_case()
        self.assertIn("3/3 expected verdicts reproduced.", result.stdout)
        rows = json.loads(self.run_case("--json").stdout)
        self.assertEqual([row["verdict"] for row in rows], ["PASS", "FAIL", "PASS"])
        self.assertEqual([row["expected"] for row in rows], ["PASS", "FAIL", "PASS"])
        for row in rows:
            self.assertEqual((row["events_total"], row["listed_total"]), (95000, 95000))

    def test_total_leaves_individual_orders_unchecked(self):
        row, = json.loads(self.run_case("--case", "total", "--json").stdout)
        self.assertIsNone(row["differences"])

    def test_report_all_four_differences_including_one_sided_orders(self):
        result = self.run_case("--case", "orders", "--json", code=1)
        row, = json.loads(result.stdout)
        self.assertEqual(row["differences"], [
            {"order": "B-102", "events": 18000, "listed": 17000},
            {"order": "B-103", "events": 22000, "listed": 23000},
            {"order": "B-104", "events": 10000, "listed": None},
            {"order": "B-999", "events": None, "listed": 10000},
        ])

    def test_correction_keeps_the_same_sum_and_two_refunds(self):
        row, = json.loads(self.run_case("--case", "corrected", "--json").stdout)
        self.assertEqual(row["differences"], [])
        self.assertEqual(row["events_total"], 95000)
        self.assertEqual(example["net_amounts"](example["EVENTS"])["B-101"], 20000)

    def test_zero_is_a_present_order(self):
        data = example["net_amounts"]([("A", 1), ("A", -1)])
        report = example["compare"](data, {"B": 0}, by_order=True)
        self.assertEqual(report["differences"], [
            {"order": "A", "events": 0, "listed": None},
            {"order": "B", "events": None, "listed": 0},
        ])

    def test_unknown_case_is_a_usage_error(self):
        self.assertIn("--case", self.run_case("--case", "unknown", code=2).stderr)


if __name__ == "__main__":
    unittest.main()
