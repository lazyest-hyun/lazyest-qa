"""Behavior and packaging checks for the daily search comparison."""
import base64
import datetime as dt
import hashlib
import json
from pathlib import Path
import re
import runpy
import subprocess
import sys
import tempfile
import unittest


ROOT = Path(__file__).resolve().parents[1]
TOOL = ROOT / "examples" / "search_periods.py"
PAGE = ROOT / "examples" / "search-periods.html"
api = runpy.run_path(str(TOOL))
sample = api["sample"]
parse = api["parse_daily"]
summarize = api["summarize"]
Invalid = api["Invalid"]


def fixture(days, values="0,1", start=dt.date(2024, 2, 22)):
    return "Date,Clicks,Impressions\n" + "".join(
        f"{start + dt.timedelta(days=i)},{values}\n" for i in range(days)
    )


class SearchPeriods(unittest.TestCase):
    def test_reversal_and_longer_baseline(self):
        report = summarize(parse(sample()), 7)
        self.assertEqual([p["clicks"] for p in report["periods"]], [70, 1, 7])
        self.assertEqual([p["impressions"] for p in report["periods"]], [7000, 1000, 700])
        self.assertEqual([p["ctr_bp"] for p in report["periods"]], [100, 10, 100])
        self.assertEqual([p["mean_day_bp"] for p in report["periods"]], [100, 1429, 100])
        first, previous = report["to_latest"]
        self.assertEqual([first["clicks"], previous["clicks"]], [-63, 6])
        self.assertFalse(first["opposite_at_display_precision"])
        self.assertTrue(previous["opposite_at_display_precision"])
        self.assertEqual(previous["constant_ctr_clicks_tenths"], 7)

    def test_zero_impressions_are_not_zero_ctr(self):
        rows = parse(fixture(14, "0,0").replace("0,0\n", "0,5\n", 1))
        report = summarize(rows, 7)
        left, right = report["periods"]
        self.assertEqual([left["ctr_bp"], left["mean_day_bp"], left["zero_days"]], [0, 0, 6])
        self.assertEqual([right["ctr_bp"], right["mean_day_bp"], right["zero_days"]], [None, None, 7])
        change = report["to_latest"][0]
        self.assertIsNone(change["opposite_at_display_precision"])
        self.assertIsNone(change["constant_ctr_clicks_tenths"])

    def test_no_division_by_previous_clicks(self):
        report = summarize(parse(fixture(14).rstrip()[:-3] + "1,1\n"), 7)
        self.assertIsNone(report["to_latest"][0]["constant_ctr_clicks_tenths"])
        self.assertEqual(report["to_latest"][0]["clicks"], 1)

    def test_leap_day_sort_bom_and_tsv(self):
        text = fixture(14)
        lines = text.splitlines()[1:]
        tsv = '\ufeff"날짜"\t클릭수\t노출수\r\n' + "\r\n".join(
            line.replace(",", "\t") for line in lines[::-1])
        self.assertEqual(parse(text), parse(tsv))
        report = summarize(parse(tsv), 7)
        self.assertEqual(report["periods"][-1]["from"], "2024-02-29")

    def test_discard_rounded_optional_fields(self):
        table = fixture(14, "1,3")
        compact = table.splitlines()[1:]
        for header in ("날짜,클릭수,노출,CTR,게재 순위", "Date,Clicks,Impressions,CTR,Position"):
            full = header + "\n" + "\n".join(x + ",33%,1.3" for x in compact)
            self.assertEqual(parse(table), parse(full))
            self.assertEqual(summarize(parse(full), 7)["periods"][0]["ctr_bp"], 3333)

    def test_end_date_and_excluded_days(self):
        data = parse(fixture(91))
        report = summarize(data, 28, data[-3][0].isoformat())
        self.assertEqual((report["earlier_rows"], report["later_rows"]), (5, 2))
        self.assertEqual(report["periods"][-1]["through"], data[-3][0].isoformat())
        self.assertEqual(report["periods"][0]["from"], data[5][0].isoformat())
        short = summarize(data, 14, data[28][0].isoformat())
        self.assertEqual(len(short["periods"]), 2)
        self.assertEqual(short["earlier_rows"], 1)
        for n, end, code in ((21, None, "span"), (28, "2024-03-13", "short"),
                             (7, "2023-12-12", "end"), (7, "2025-02-29", "date")):
            with self.assertRaisesRegex(Invalid, code):
                summarize(data, n, end)

    def test_default_period_respects_the_selected_end(self):
        data = parse(fixture(91))
        self.assertEqual(summarize(data)["days"], 28)
        for n, expected in ((14, 7), (27, 7), (28, 14), (55, 14), (56, 28)):
            self.assertEqual(summarize(data, through=data[n - 1][0].isoformat())["days"], expected)
        with self.assertRaisesRegex(Invalid, "short"):
            summarize(data, through=data[12][0].isoformat())

    def test_bounds_and_rounding(self):
        self.assertEqual(summarize(parse(fixture(14, "1,32")), 7)["periods"][0]["ctr_bp"], 313)
        report = summarize(parse(fixture(730, "999999999,999999999")), 28)
        self.assertEqual(report["periods"][1]["clicks"], 28 * 999999999)
        self.assertEqual(report["to_latest"][0]["constant_ctr_clicks_tenths"], 280 * 999999999)
        for text, code in ((fixture(13), "short"), (fixture(731), "many"), ("a" * 131073, "size")):
            with self.assertRaisesRegex(Invalid, code):
                parse(text)

    def test_reject_inconsistent_dates_and_non_daily_data(self):
        lines = fixture(16).splitlines()
        for text, code in [
            ("\n".join(lines[:4] + lines[5:]), "gap"),
            ("\n".join(lines + lines[2:3]), "duplicate"),
            (fixture(15).replace("2024-02-29", "2024-02-31"), "date"),
            (fixture(15).replace("Date", "Hour"), "header"),
            (fixture(15).replace("Date", "Page"), "header"),
            (fixture(15).replace("2024-02-22", "2024-02-22T00:00"), "date"),
            (fixture(15) + "\n", "columns"),
            (fixture(15, "1,3,33%"), "columns"),
            (fixture(15, "2,1"), "scope"),
            (fixture(15, "0,1,=B2/C2,3").replace("Impressions", "Impressions,CTR,Position"), "extra"),
        ]:
            with self.subTest(code=code), self.assertRaisesRegex(Invalid, code):
                parse(text)

    def test_refuse_ambiguous_counts(self):
        for count in ("", "1.0", "1e1", "+1", "-1", "01", "=A2", "１", "1_002", "1234567890"):
            with self.subTest(count=count), self.assertRaisesRegex(Invalid, "count"):
                parse(fixture(15, count + ",9"))

    def test_cli_both_paths_and_error_output(self):
        command = [sys.executable, "-I", "-B", str(TOOL)]
        self.assertEqual(json.loads(subprocess.check_output(command))["source"], "demo")
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "unpublished.csv"
            path.write_bytes(sample().encode())
            result = json.loads(subprocess.check_output(command + [str(path)]))
            self.assertEqual(result, {"source": "input", **summarize(parse(sample()), 7)})
            for data in (b"\xff", b"private,sensitive,values", b"PK\x03\x04"):
                path.write_bytes(data)
                process = subprocess.run(command + [str(path)], capture_output=True)
                self.assertEqual((process.returncode, process.stdout), (2, b""))
                self.assertNotIn(b"unpublished", process.stderr)
                self.assertNotIn(b"private", process.stderr)

    def test_single_file_policy_and_fixture(self):
        page = PAGE.read_text(encoding="utf-8")
        self.assertNotRegex(page, r'(?i)\b(?:src|href|action|ping|formaction)\s*=|https?:|</?(?:form|iframe|embed)\b')
        for kind in ("style", "script"):
            entries = re.findall("<" + kind + ">(.*?)</" + kind + ">", page, re.S)
            self.assertEqual(len(entries), 1)
            digest = base64.b64encode(hashlib.sha256(entries[0].encode()).digest()).decode()
            self.assertIn(kind + "-src 'sha256-" + digest + "'", page)
        for directive in ("connect-src", "form-action", "default-src", "base-uri"):
            self.assertIn(directive + " 'none'", page)
        built_in = json.loads(re.search(r"^const demo = (.*);$", page, re.M).group(1))
        self.assertEqual(built_in, sample())


if __name__ == "__main__":
    unittest.main()
