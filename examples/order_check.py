"""A passing total can hide four order errors. Run with Python 3.9+.

No arguments replay three expected verdicts. Use --case to run a single
check with exit code 0 for a match and 1 for a discrepancy. All data are
fictional, in integer KRW. This is a test-design example for Lazyest-qa.
"""
import argparse
import json
import sys
from collections import Counter


# Each row is an independent event. Two rows refund part of the same order.
EVENTS = (
    ("B-101", 28000), ("B-102", 18000), ("B-103", 22000),
    ("B-104", 10000), ("B-105", 25000),
    ("B-101", -3000), ("B-101", -5000),
)

# Independent reference statements. For the exercise the event log is correct.
ORIGINAL = {
    "B-101": 20000, "B-102": 17000, "B-103": 23000, "B-999": 10000, "B-105": 25000,
}
CORRECTED = {
    "B-101": 20000, "B-102": 18000, "B-103": 22000, "B-104": 10000, "B-105": 25000,
}


def net_amounts(events):
    amounts = Counter()
    for order, amount in events:
        amounts[order] += amount
    # Preserve zero balances. A missing order is different from a full refund.
    return dict(amounts)


def compare(amounts, statement, *, by_order):
    left, right = sum(amounts.values()), sum(statement.values())
    differences = []
    if by_order:
        for order in sorted(amounts.keys() | statement.keys()):
            actual, listed = amounts.get(order), statement.get(order)
            if actual != listed:
                differences.append({"order": order, "events": actual, "listed": listed})
    return {
        "events_total": left,
        "listed_total": right,
        "verdict": "PASS" if left == right and not differences else "FAIL",
        "differences": differences if by_order else None,
    }


# State the expected result before running any check.
CASES = {
    "total": (ORIGINAL, False, "PASS"),
    "orders": (ORIGINAL, True, "FAIL"),
    "corrected": (CORRECTED, True, "PASS"),
}


def replay(names):
    amounts = net_amounts(EVENTS)
    for name in names:
        statement, by_order, expected = CASES[name]
        yield dict(case=name, expected=expected,
                   **compare(amounts, statement, by_order=by_order))


def amount(value):
    return "missing" if value is None else f"{value:,}"


def display(rows):
    print("Case           Events    Listed   Verdict   Orders to review")
    for row in rows:
        issues = row["differences"]
        count = "unchecked" if issues is None else str(len(issues))
        print(f"{row['case']:<11} {row['events_total']:>9,} {row['listed_total']:>9,}"
              f"   {row['verdict']:<7}   {count}")
    for row in rows:
        if row["differences"]:
            print("\nOrder      Events    Listed  (KRW)")
            for diff in row["differences"]:
                print(f"{diff['order']:<7} {amount(diff['events']):>9}"
                      f" {amount(diff['listed']):>9}")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--case", choices=CASES, help="run one check")
    parser.add_argument("--json", action="store_true", help="emit a JSON array")
    args = parser.parse_args()
    rows = list(replay([args.case] if args.case else CASES))
    if args.json:
        print(json.dumps(rows, indent=2))
    else:
        display(rows)
    if args.case:
        return int(rows[0]["verdict"] != "PASS")
    matches = sum(r["verdict"] == r["expected"] for r in rows)
    if not args.json:
        print(f"\nExercise: {matches}/{len(rows)} expected verdicts reproduced.")
    return int(matches != len(rows))


if __name__ == "__main__":
    sys.exit(main())
