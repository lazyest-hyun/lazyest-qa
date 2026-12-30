"""Public contract tests for the two local file-handoff examples."""
import base64
import hashlib
from html.parser import HTMLParser
import json
from pathlib import Path
import re
import runpy
import subprocess
import sys
import tempfile
import unittest


ROOT = Path(__file__).resolve().parents[1]
TOOL = ROOT / "examples" / "file_receipt.py"
PAGE = ROOT / "examples" / "file-receipt.html"
api = runpy.run_path(str(TOOL))


class FileReceiptTests(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.base = Path(folder.name)
        self.a = self.base / "one"
        self.b = self.base / "two"
        self.a.mkdir()
        self.b.mkdir()
        self.s = self.base / "receipt.json"
        self.left = self.a / "do-not-include-this-name.csv"
        self.right = self.b / self.left.name
        self.left.write_bytes(b"order,amount\nA,11\nB,12\n")
        self.right.write_bytes(b"order,amount\nA,12\nB,11\n")

    def run_tool(self, *args, code=0):
        p = subprocess.run(
            [sys.executable, "-I", "-B", "-S", str(TOOL), *map(str, args)],
            cwd=self.base, capture_output=True, timeout=10,
        )
        self.assertEqual(p.returncode, code, p.stderr)
        self.assertNotIn(self.left.name.encode(), p.stdout + p.stderr)
        self.assertNotIn(str(self.base).encode(), p.stdout + p.stderr)
        if code == 2:
            self.assertFalse(p.stdout)
            self.assertTrue(p.stderr)
            return
        self.assertFalse(p.stderr)
        return json.loads(p.stdout)

    def make(self, *files):
        self.run_tool("make", "-o", self.s, *files)
        return self.s.read_bytes()

    def test_receipt_exact_bytes_without_paths_names_or_data(self):
        data = self.left.read_bytes()
        d = hashlib.sha256(data).hexdigest()
        expected = '{"format":"lazyest.files.v1","files":[[%d,"%s"]]}\n' % (len(data), d)
        self.assertEqual(self.make(self.left), expected.encode("ascii"))
        self.assertEqual(self.left.read_bytes(), data)

    def test_same_name_size_and_total_can_differ(self):
        self.make(self.left)
        self.assertEqual(self.left.stat().st_size, self.right.stat().st_size)
        result = self.run_tool("check", self.s, self.right, code=1)
        self.assertEqual(result, dict(match=False, pairs=[], missing=[1], extra=[1]))

    def test_swap_order_and_rename_both(self):
        self.make(self.left, self.right)
        a = self.left.rename(self.a / "변경.dat")
        b = self.right.rename(self.b / "copy.txt")
        result = self.run_tool("check", self.s, b, a)
        self.assertEqual(result, dict(match=True, pairs=[[1, 2], [2, 1]], missing=[], extra=[]))

    def test_two_equal_entries_need_two_copies(self):
        self.make(self.left, self.left)
        self.assertEqual(self.run_tool("check", self.s, self.left, code=1)["missing"], [2])
        self.assertEqual(self.run_tool("check", self.s, self.left, self.left)["pairs"],
                         [[1, 1], [2, 2]])
        self.assertEqual(self.run_tool("check", self.s, self.left, self.left,
                                       self.left, code=1)["extra"], [3])

    def test_no_overwrite_even_on_second_run(self):
        original = self.make(self.left)
        self.run_tool("make", "-o", self.s, self.right, code=2)
        self.assertEqual(self.s.read_bytes(), original)
        data = self.left.read_bytes()
        self.run_tool("make", "-o", self.left, self.left, code=2)
        self.assertEqual(self.left.read_bytes(), data)

    def test_empty_missing_directory_oversize_no_output(self):
        empty = self.a / "empty"
        empty.touch()
        big = self.a / "large"
        with big.open("wb") as fp:
            fp.truncate(16 * 1024 * 1024 + 1)
        for bad in (empty, self.a / "not_here", self.a, big):
            with self.subTest(file=bad):
                self.run_tool("make", "-o", self.s, self.left, bad, code=2)
                self.assertFalse(self.s.exists())

    def test_reject_link_where_supported(self):
        link = self.a / "link"
        try:
            link.symlink_to(self.left)
        except (NotImplementedError, OSError):
            self.skipTest("Symlinks unavailable on this system")
        self.run_tool("make", "-o", self.s, link, code=2)
        self.assertFalse(self.s.exists())

    def test_changed_file_aborts_read(self):
        prior = api["snapshot"](self.left.lstat())
        self.left.write_bytes(b"new version")
        with self.assertRaises(ValueError):
            api["read_file"](self.left, prior)

    def test_boundaries(self):
        limit = 16 * 1024 * 1024
        validate = api["validate"]
        validate([limit, limit])
        validate([1] * 20)
        for bad in ([], [1] * 21, [True], [1.0], [0], [-1], [limit+1], [limit, limit, 1]):
            with self.assertRaises(ValueError):
                validate(bad)

    def test_receipt_format_is_strict(self):
        size = self.left.stat().st_size
        d = hashlib.sha256(self.left.read_bytes()).hexdigest().encode()
        good = self.make(self.left)
        n = b"[" + str(size).encode() + b","
        invalid = [
            good[:-1], good+b"\n", b"\xef\xbb\xbf"+good,
            good.replace(b"files.v1", b"files.v2"),
            good.replace(b"{", b'{"other":1,'),
            good.replace(b"{", b'{"files":[],'),
            good.replace(n, b"[true,"), good.replace(n, b"[0,"),
            good.replace(n, b"[1.0,"), good.replace(n, b'[":",'),
            good.replace(d, d.upper()), good.replace(d, d[1:]),
            good.replace(d, d[:-1] + b"g"),
            b"{}", b"null", b"\xff", b"["*1600+b"]"*1600, b"x"*4097,
        ]
        self.assertEqual(api["decode"](good), [[size, d.decode()]])
        for raw in invalid:
            self.assertNotEqual(raw, good)
            with self.assertRaises(ValueError):
                api["decode"](raw)
        self.s.write_bytes(invalid[5])
        self.run_tool("check", self.s, self.left, code=2)

    def test_browser_example_is_standalone_and_pinned(self):
        page = PAGE.read_text(encoding="utf-8")
        self.assertIn("lazyest.files.v1", page)
        self.assertIn("default-src 'none'", page)
        self.assertIn("connect-src 'none'", page)
        tags, attrs = set(), set()

        class Inspect(HTMLParser):
            def handle_starttag(self, name, attributes):
                tags.add(name)
                attrs.update(key for key, _ in attributes)

        inspector = Inspect()
        inspector.feed(page)
        inspector.close()
        self.assertFalse({"iframe", "form", "object", "base", "embed"} & tags)
        self.assertFalse({"src", "href", "action", "formaction", "srcset", "ping"} & attrs)
        self.assertFalse(any(key.startswith("on") for key in attrs))
        self.assertNotRegex(page, r'(?i)https?:')
        for part in ("script", "style"):
            values = re.findall(r"<%s>(.*?)</%s>" % (part, part), page, re.S)
            self.assertEqual(len(values), 1)
            binary = hashlib.sha256(values[0].encode()).digest()
            key = base64.b64encode(binary).decode()
            self.assertIn(part + "-src 'sha256-" + key + "'", page)


if __name__ == "__main__":
    unittest.main()
