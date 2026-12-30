"""Compare local files or a v1 handoff receipt with a fixed Lazyest Apps sample.

Keep release-match.html and file_receipt.py next to this file. Python 3.9+.
Run from a trusted checkout. Only use explicit files in trusted directories.
No package is unpacked, executed or sent. A match only identifies recorded bytes.
"""
import argparse
import hashlib
import json
import re
import sys
from pathlib import Path

# -I omits the script directory on older Python versions.
HERE = Path(__file__).resolve().parent
if str(HERE) not in sys.path:
    sys.path.insert(0, str(HERE))
import file_receipt as receipt


VERSIONS = ("0.15.0", "0.14.1", "0.14.0", "0.13.0")
FIXTURE = "d526ed0c09092fe5b4882c4d32e55a3f968f76c92985e30d5b2077af4391d470"
MAX_FILES = 40
MAX_TOTAL = 64 * 1024 * 1024


def reference():
    # One embedded table for the browser, Python and tests. No JavaScript runs here.
    raw = (HERE / "release-match.html").read_bytes()
    start = b"\nconst catalogue="
    if raw.count(start) != 1:
        raise ValueError("catalogue")
    data, tag, _ = raw.split(start)[1].partition(b";\n")
    if not tag or hashlib.sha256(data).hexdigest() != FIXTURE:
        raise ValueError("snapshot changed")
    return {(n, h): (name, [VERSIONS[i] for i in indexes])
            for name, n, h, indexes in json.loads(data)}


def check_sizes(sizes):
    if (not 1 <= len(sizes) <= MAX_FILES
            or any(type(n) is not int or not 1 <= n <= receipt.PER_FILE for n in sizes)
            or sum(sizes) > MAX_TOTAL):
        raise ValueError("limits")


def identify(rows, table):
    check_sizes([n for n, _ in rows])
    common = set(VERSIONS)
    results, seen = [], {}
    unknown = False
    for i, (n, h) in enumerate(rows, 1):
        if type(h) is not str or not re.fullmatch("[0-9a-f]{64}", h):
            raise ValueError("digest")
        name, versions = table.get((n, h), (None, []))
        hits = len(versions)
        state = "unknown" if not hits else ("unique" if hits == 1 else "shared")
        unknown |= not hits
        common.intersection_update(versions)
        results.append({"slot": i, "reference": name, "versions": versions,
                        "kind": state, "repeat_of": seen.get((n, h))})
        seen.setdefault((n, h), i)

    # Unknowns must never be reported as a confirmed mismatch across releases.
    state = "incomplete" if unknown else (
        "mixed" if not common else ("one" if len(common) == 1 else "several"))
    return {"status": state, "common": [v for v in VERSIONS if v in common],
            "items": results}


def from_files(paths):
    before = [receipt.snapshot(p.lstat()) for p in paths]
    check_sizes([info[2] for info in before])
    rows = []
    for path, prior in zip(paths, before):
        h = hashlib.sha256(receipt.read_file(path, prior)).hexdigest()
        rows.append([prior[2], h])
    if before != [receipt.snapshot(p.lstat()) for p in paths]:
        raise ValueError("changed")
    return rows


def from_receipt(path):
    info = receipt.snapshot(path.lstat())
    if not 1 <= info[2] <= receipt.MAX_RECEIPT:
        raise ValueError("receipt size")
    return receipt.decode(receipt.read_file(path, info))


def sample(table):
    # Equal-size manifests from two editions, plus a file shared by all four.
    def one(name, version):
        [key] = [k for k, (n, vs) in table.items() if n == name and version in vs]
        return key
    return [one("official-plugins.json", v) for v in VERSIONS[1:3]] + [
        one("Agents.zip", VERSIONS[0])]


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    parser.add_argument("--receipt", type=Path, help="read a lazyest.files.v1 receipt")
    parser.add_argument("files", type=Path, nargs="*", help="up to 40 local regular files")
    args = parser.parse_args(argv)
    if args.receipt is not None and args.files:
        parser.error("choose files or a receipt")
    try:
        table = reference()
        if args.receipt is not None:
            source, rows = "receipt", from_receipt(args.receipt)
        elif args.files:
            source, rows = "files", from_files(args.files)
        else:
            source, rows = "example", sample(table)
        print(json.dumps({"source": source, **identify(rows, table)}, indent=2))
        # This is a lookup. A shared version is not a pass/fail criterion.
        return 0
    except (ValueError, OverflowError, OSError, RuntimeError):
        print("No result. Check the two companion files, receipt or local files. "
              "Use 1 to 40 regular files, 1 byte to 16 MiB each, 64 MiB total.",
              file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
