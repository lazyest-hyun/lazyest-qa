"""Compare complete, adjacent weeks from one explicit, local daily table.

The site, filters, timezone and finality must be checked at the source. Percent
columns are never used as inputs. Requires Python 3.9+, standard library only.
"""
import argparse
import datetime as dt
from fractions import Fraction
import json
from pathlib import Path
import re
import stat
import sys


LIMIT = 128 * 1024
DAYS = (7, 14, 28)
HEADERS = (
    ("Date", "Clicks", "Impressions", "CTR", "Position"),
    ("날짜", "클릭수", "노출", "CTR", "게재 순위"),
    ("날짜", "클릭수", "노출수", "CTR", "게재 순위"),
)


class Invalid(ValueError):
    """A short error code. Never echo a cell, path or file name."""


def day(value):
    if not re.fullmatch(r"(?:19|20)[0-9]{2}-[0-9]{2}-[0-9]{2}", value):
        raise Invalid("date")
    try:
        return dt.date.fromisoformat(value)
    except ValueError:
        raise Invalid("date") from None


def parse_daily(text):
    if len(text.encode("utf-8")) > LIMIT:
        raise Invalid("size")
    if text.startswith("\ufeff"):
        text = text[1:]
    lines = text.replace("\r\n", "\n").replace("\r", "\n").split("\n")
    if not lines[-1]:
        lines.pop()
    if not lines:
        raise Invalid("header")
    if len(lines) > 731:
        raise Invalid("many")
    delimiter = "\t" if "\t" in lines[0] else ","

    def cells(line):
        # The supported fields never contain embedded separators or quotes.
        values = [c.strip(" ") for c in line.split(delimiter)]
        return tuple(c[1:-1] if len(c) >= 2 and c[0] == c[-1] == '"' else c
                     for c in values)

    header = cells(lines[0])
    if len(header) not in (3, 5) or not any(header == h[:len(header)] for h in HEADERS):
        raise Invalid("header")
    result = {}
    for line in lines[1:]:
        row = cells(line)
        if len(row) != len(header):
            raise Invalid("columns")
        date = day(row[0])
        if date in result:
            raise Invalid("duplicate")
        if any(not re.fullmatch(r"0|[1-9][0-9]{0,8}", v) for v in row[1:3]):
            raise Invalid("count")
        clicks, impressions = map(int, row[1:3])
        if clicks > impressions:
            raise Invalid("scope")
        if len(row) == 5:
            if ((row[3] and not re.fullmatch(r"[0-9]{1,3}(?:\.[0-9]{1,9})?%", row[3]))
                    or (row[4] and not re.fullmatch(r"[0-9]{1,9}(?:\.[0-9]{1,9})?", row[4]))):
                raise Invalid("extra")
        result[date] = (clicks, impressions)
    if len(result) < 14:
        raise Invalid("short")
    if (max(result) - min(result)).days != len(result) - 1:
        raise Invalid("gap")
    return [(d, *result[d]) for d in sorted(result)]


def units(value, scale):
    """Nearest nonnegative integer, ties rounded up."""
    if value is None:
        return None
    return int(value * scale + Fraction(1, 2))


def period(rows):
    clicks = sum(c for _, c, _ in rows)
    impressions = sum(i for _, _, i in rows)
    ratios = [Fraction(c, i) for _, c, i in rows if i]
    return {
        "from": rows[0][0].isoformat(),
        "through": rows[-1][0].isoformat(),
        "clicks": clicks,
        "impressions": impressions,
        "zero_days": len(rows) - len(ratios),
        "ctr_bp": units(Fraction(clicks, impressions), 10000) if impressions else None,
        "mean_day_bp": units(sum(ratios) / len(ratios), 10000) if ratios else None,
    }


def sign(new, old):
    return (new > old) - (new < old)


def compare(earlier, latest):
    both = earlier["impressions"] and latest["impressions"]
    changes = {
        "clicks": latest["clicks"] - earlier["clicks"],
        "impressions": latest["impressions"] - earlier["impressions"],
        "opposite_at_display_precision": None,
        "constant_ctr_clicks_tenths": None,
    }
    if both:
        # Restrict the reversal label to changes that survive rounding to 0.01%.
        changes["opposite_at_display_precision"] = (
            sign(latest["ctr_bp"], earlier["ctr_bp"]) *
            sign(latest["mean_day_bp"], earlier["mean_day_bp"]) == -1
        )
        if earlier["clicks"]:
            changes["constant_ctr_clicks_tenths"] = units(
                Fraction(earlier["clicks"] * latest["impressions"],
                         earlier["impressions"]), 10)
    return changes


def summarize(rows, days=None, through=None):
    if days is not None and days not in DAYS:
        raise Invalid("span")
    cutoff = day(through) if through is not None else rows[-1][0]
    if not rows[0][0] <= cutoff <= rows[-1][0]:
        raise Invalid("end")
    stop = (cutoff - rows[0][0]).days + 1
    if days is None:
        days = max((n for n in DAYS if n * 2 <= stop), default=7)
    windows = min(stop // days, 3)
    if windows < 2:
        raise Invalid("short")
    start = stop - windows * days
    periods = [period(rows[i:i + days]) for i in range(start, stop, days)]
    return {
        "days": days,
        "earlier_rows": start,
        "later_rows": len(rows) - stop,
        "periods": periods,
        "to_latest": [compare(p, periods[-1]) for p in periods[:-1]],
    }


def sample():
    row = ["Date,Clicks,Impressions"]
    values = ([(10, 1000)] * 7 + [(1, 1)] + [(0, 166)] * 3
              + [(0, 167)] * 3 + [(1, 100)] * 7)
    for i, (clicks, impressions) in enumerate(values):
        date = dt.date(2026, 3, 2) + dt.timedelta(days=i)
        row.append(f"{date},{clicks},{impressions}")
    return "\n".join(row) + "\n"


def file_text(path):
    info = path.lstat()
    if not stat.S_ISREG(info.st_mode):
        raise Invalid("file")
    if info.st_size > LIMIT:
        raise Invalid("size")
    with path.open("rb") as source:
        return source.read(LIMIT + 1).decode("utf-8")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("chart", type=Path, nargs="?", help="Daily CSV or TSV, omit for demo")
    parser.add_argument("--days", type=int, choices=DAYS, help="Default is the longest span that fits twice")
    parser.add_argument("--through", help="Last included day, YYYY-MM-DD")
    args = parser.parse_args()
    try:
        text = file_text(args.chart) if args.chart is not None else sample()
        summary = summarize(parse_daily(text), args.days, args.through)
    except Invalid as error:
        print(f"Cannot compare ({error}). See the daily table guide.", file=sys.stderr)
        return 2
    except (OSError, UnicodeError):
        print("Cannot open this local UTF-8 file.", file=sys.stderr)
        return 2
    print(json.dumps({"source": "input" if args.chart else "demo", **summary}, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
