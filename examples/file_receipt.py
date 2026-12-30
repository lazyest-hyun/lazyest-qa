"""Offline handoff check for Python 3.9+. Only the standard library is used.

The receipt exposes a size and a SHA-256 digest for each file, in order.
Get it from a trusted source. The receipt does not prove authorship or safety.
Use explicit regular files in directories that you control.
"""
import argparse
import hashlib
import json
import os
import stat
import sys
from pathlib import Path


FORMAT = "lazyest.files.v1"
PER_FILE = 16 * 1024 * 1024
PER_SET = 2 * PER_FILE
MAX_COUNT = 20
MAX_RECEIPT = 4096


def validate(sizes):
    if not 1 <= len(sizes) <= MAX_COUNT:
        raise ValueError("count")
    if any(type(n) is not int or not 1 <= n <= PER_FILE for n in sizes):
        raise ValueError("file")
    if sum(sizes) > PER_SET:
        raise ValueError("set")


def encode(rows):
    validate([n for n, _ in rows])
    for _, value in rows:
        if type(value) is not str or len(value) != 64 or any(
            c not in "0123456789abcdef" for c in value
        ):
            raise ValueError("digest")
    value = {"format": FORMAT, "files": rows}
    return (json.dumps(value, separators=(",", ":")) + "\n").encode("ascii")


def decode(data):
    if len(data) > MAX_RECEIPT:
        raise ValueError("size")
    try:
        obj = json.loads(data.decode("ascii"))
        if type(obj) is not dict or type(obj.get("files")) is not list:
            raise ValueError("structure")
        rows = obj["files"]
        if any(type(pair) is not list or len(pair) != 2 for pair in rows):
            raise ValueError("row")
        # Re-encoding also rejects duplicate keys, extra data and changed numbers.
        if encode(rows) != data:
            raise ValueError("format")
        return rows
    except (TypeError, ValueError, RecursionError, OverflowError):
        raise ValueError("receipt") from None


def snapshot(info):
    if not stat.S_ISREG(info.st_mode):
        raise ValueError("regular")
    return (info.st_dev, info.st_ino, info.st_size, info.st_mtime_ns, info.st_ctime_ns)


def read_file(path, prior):
    flags = os.O_RDONLY
    for attr in ("O_NOFOLLOW", "O_NONBLOCK", "O_BINARY"):
        flags |= getattr(os, attr, 0)
    with os.fdopen(os.open(path, flags), "rb") as file:
        if snapshot(os.fstat(file.fileno())) != prior:
            raise ValueError("changed")
        data = file.read(prior[2] + 1)
        if len(data) != prior[2] or snapshot(os.fstat(file.fileno())) != prior:
            raise ValueError("changed")
    if snapshot(path.lstat()) != prior:
        raise ValueError("replaced")
    return data


def measure(paths):
    if not 1 <= len(paths) <= MAX_COUNT:
        raise ValueError("count")
    copies = [snapshot(p.lstat()) for p in paths]
    validate([info[2] for info in copies])
    rows = []
    for path, info in zip(paths, copies):
        value = hashlib.sha256(read_file(path, info)).hexdigest()
        rows.append([info[2], value])
    if copies != [snapshot(p.lstat()) for p in paths]:
        raise ValueError("changed")
    return rows


def compare(expected, received):
    # Each received occurrence can only satisfy one slot. Positions start at 1.
    unused = list(range(1, len(received) + 1))
    pairs, missing = [], []
    for slot, wanted in enumerate(expected, 1):
        for pos in unused:
            if wanted == received[pos - 1]:
                pairs.append([slot, pos])
                unused.remove(pos)
                break
        else:
            missing.append(slot)
    return {"match": not missing and not unused, "pairs": pairs,
            "missing": missing, "extra": unused}


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    modes = parser.add_subparsers(dest="action", required=True)
    make = modes.add_parser("make", help="write a NEW receipt in a trusted directory")
    make.add_argument("-o", "--output", type=Path, required=True)
    check = modes.add_parser("check", help="compare files against a trusted receipt")
    check.add_argument("receipt", type=Path)
    for child in (make, check):
        child.add_argument("files", type=Path, nargs="+", help="1 to 20 regular files")
    args = parser.parse_args(argv)
    try:
        if args.action == "make":
            data = encode(measure(args.files))
            flags = os.O_CREAT | os.O_WRONLY | os.O_EXCL | getattr(os, "O_BINARY", 0)
            with os.fdopen(os.open(args.output, flags, 0o600), "wb") as out:
                if out.write(data) != len(data):
                    raise OSError("short write")
            print(json.dumps({"written": len(args.files), "format": FORMAT}))
            return 0
        info = snapshot(args.receipt.lstat())
        if not 0 < info[2] <= MAX_RECEIPT:
            raise ValueError("size")
        expected = decode(read_file(args.receipt, info))
        outcome = compare(expected, measure(args.files))
        if snapshot(args.receipt.lstat()) != info:
            raise ValueError("changed")
        print(json.dumps(outcome))
        return 0 if outcome["match"] else 1
    except (OSError, ValueError, OverflowError):
        print("No result. Check the receipt, new output path and input files. "
              "Use 1 to 20 nonempty regular files, up to 16 MiB each and "
              "32 MiB in total. If a write failed, discard any incomplete output.",
              file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
