"""Tests for the static multi-version exercise. Only local synthetic files are used."""
import base64
from collections import Counter
import hashlib
import itertools
import json
from pathlib import Path
import re
import runpy
import subprocess
import sys
import tempfile
import unittest
from unittest import mock


EXAMPLES = Path(__file__).resolve().parents[1] / "examples"
PAGE = EXAMPLES / "release-match.html"
PROGRAM = EXAMPLES / "release_match.py"
api = runpy.run_path(str(PROGRAM))
options = list(api["VERSIONS"])
table = api["reference"]()
sample = api["sample"](table)
receipt = api["receipt"]


def report(rows):
    return api["identify"](rows, table)


def invoke(*args, status=0):
    p = subprocess.run([sys.executable, "-I", "-B", str(PROGRAM), *args],
                       capture_output=True, timeout=10, text=True)
    if p.returncode != status:
        raise AssertionError(p.returncode)
    return p


class ReleaseMatch(unittest.TestCase):
    def test_distinct_files_across_four_versions(self):
        self.assertEqual(len(table), 64)
        self.assertEqual(Counter(len(v) for _, v in table.values()),
                         {1: 38, 2: 8, 3: 7, 4: 11})
        self.assertEqual([sum(i in v for _, v in table.values()) for i in options],
                         [29, 30, 30, 30])
        self.assertEqual(len({k[1] for k in table}), len(table))

    def test_equal_sizes_conflicting_editions(self):
        a, b, c = sample
        self.assertEqual(a[0], b[0])
        self.assertEqual(a[0], 37640)
        self.assertNotEqual(a[1], b[1])
        out = report(sample)
        self.assertEqual(out["status"], "mixed")
        self.assertEqual(out["common"], [])
        self.assertEqual([r["versions"] for r in out["items"]],
                         [[options[1]], [options[2]], options])
        self.assertEqual(report([c])["status"], "several")

    def test_each_edition_as_a_batch(self):
        for version in options:
            rows = [key for key, (_, v) in table.items() if version in v]
            r = report(rows)
            self.assertEqual((r["status"], r["common"]), ("one", [version]))
            self.assertTrue(all(x["repeat_of"] is None for x in r["items"]))

    def test_every_pair_and_occurrence(self):
        for a, b in itertools.product(table, repeat=2):
            r = report([a, b])
            common = [v for v in options if v in table[a][1] and v in table[b][1]]
            self.assertEqual(r["common"], common)
            self.assertEqual(r["items"][1]["repeat_of"], 1 if a == b else None)
            self.assertEqual(r["status"], "mixed" if not common else
                             ("one" if len(common) == 1 else "several"))

    def test_unknown_is_inconclusive(self):
        n, h = sample[0]
        for bad in ((n + 1, h), (n, "0" * 64)):
            for records in ([bad], [sample[2], bad], [*sample, bad]):
                r = report(records)
                self.assertEqual(r["status"], "incomplete")
                self.assertEqual(r["common"], [])
                self.assertIsNone(r["items"][-1]["reference"])

    def test_invalid_measurements(self):
        for inputs in ([], [(0, "a" * 64)], [(1, "x")], [(1, "A" * 64)],
                       [(True, "0" * 64)], [(1, "0" * 64 + "\n")],
                       [(1, None)], [(1, "c" * 64)] * 41):
            with self.assertRaises(ValueError):
                report(inputs)
        M = 16 * 1024 * 1024
        check = api["check_sizes"]
        for sizes in ([1] * 40, [M] * 4):
            check(sizes)
        for sizes in ([M + 1], [M] * 4 + [1], [1] * 41):
            with self.assertRaises(ValueError):
                check(sizes)

    def test_v1_receipt_and_no_names(self):
        with tempfile.TemporaryDirectory() as d:
            path = Path(d) / "private-handoff.json"
            path.write_bytes(receipt.encode([list(k) for k in sample]))
            p = invoke("--receipt", path)
            result = json.loads(p.stdout)
            self.assertNotIn(str(path.name), p.stdout + p.stderr)
            self.assertEqual(result.pop("source"), "receipt")
            self.assertEqual(result, report(sample))
            self.assertEqual(json.loads(invoke().stdout)["source"], "example")

    def test_reject_unrecognized_and_oversize_receipts(self):
        raw = receipt.encode([list(sample[0])])
        with tempfile.TemporaryDirectory() as d:
            p = Path(d) / "bad.json"
            for invalid in (b"", b"\x00", b"1" * 4097, raw.strip(),
                            b"  " + raw, raw.replace(b"{", b'{"x":0,')):
                p.write_bytes(invalid)
                with self.assertRaises(ValueError):
                    api["from_receipt"](p)

    def test_named_like_an_installer_is_still_unknown(self):
        with tempfile.TemporaryDirectory() as d:
            p = Path(d) / "Lazyest-Apps-0.15.0-arm64.dmg"
            q = Path(d) / "private-copy"
            p.write_bytes(b"an example")
            q.write_bytes(p.read_bytes())
            out = invoke(p, q)
            items = json.loads(out.stdout)["items"]
            self.assertEqual(items[1]["repeat_of"], 1)
            self.assertEqual(items[0]["kind"], "unknown")
            for unsafe in (p.name, q.name, "an example", hashlib.sha256(p.read_bytes()).hexdigest()):
                self.assertNotIn(unsafe, out.stdout + out.stderr)
            q.write_bytes(b"")
            self.assertEqual(invoke(p, q, status=2).stdout, "")
            self.assertEqual(invoke(d, status=2).stdout, "")

    def test_changed_during_batch(self):
        read = receipt.read_file
        with tempfile.TemporaryDirectory() as d:
            first, second = Path(d) / "a", Path(d) / "b"
            first.write_bytes(b"a")
            second.write_bytes(b"b")

            def edit_prior(path, info):
                if path == second:
                    first.write_bytes(b"edited")
                return read(path, info)

            with mock.patch.object(receipt, "read_file", side_effect=edit_prior):
                with self.assertRaises(ValueError):
                    api["from_files"]([first, second])

    def test_csp_and_one_table(self):
        page = PAGE.read_text(encoding="utf-8")
        self.assertIn("connect-src 'none'", page)
        self.assertIn("form-action 'none'", page)
        for tag in ("script", "style"):
            [source] = re.findall(f"<{tag}>(.+?)</{tag}>", page, re.S)
            key = base64.b64encode(hashlib.sha256(source.encode()).digest()).decode()
            self.assertIn(f"{tag}-src 'sha256-{key}'", page)
        self.assertEqual(page.count("\nconst catalogue="), 1)

    def test_table_change_rejected(self):
        original = PAGE.read_bytes()
        for new_data in (original + original, b"", original.replace(b"Agents.zip", b"x.zip")):
            with mock.patch.object(Path, "read_bytes", return_value=new_data):
                with self.assertRaises(ValueError):
                    api["reference"]()


if __name__ == "__main__":
    unittest.main()
