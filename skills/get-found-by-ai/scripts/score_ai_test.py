#!/usr/bin/env python3
"""Adds up a filled-in ai-test.csv. Run: python3 score_ai_test.py ai-test.csv"""
import csv, sys
from collections import OrderedDict


def main(path):
    rows = OrderedDict()
    with open(path, encoding="utf-8-sig", newline="") as f:
        for r in csv.reader(f):
            r += [""] * (8 - len(r))
            if r[0] == "Month" or not r[1] or not r[3].strip():
                continue
            rows.setdefault((r[0].strip() or "no month", r[1].strip()), []).append(r)
    if not rows:
        sys.exit("No answers filled in yet. Put 0 or 1 in the \"Named you?\" column and run this again.")
    num = lambda x: int(x) if x.strip().isdigit() else 0
    print("%-14s %-10s %-12s %-14s %-12s" % ("Month", "App", "Named you", "Facts points", "Linked"))
    for (m, app), rs in rows.items():
        n = len(rs)
        print("%-14s %-10s %-12s %-14s %-12s" % (m, app, "%d of %d" % (sum(num(r[3]) for r in rs), n), "%d of %d" % (sum(num(r[4]) for r in rs), 2 * n), "%d of %d" % (sum(num(r[5]) for r in rs), n)))
    wrong = [(r[1], r[6]) for rs in rows.values() for r in rs if r[6].strip()]
    if wrong:
        print("\nWrong facts to chase:")
        for a, w in wrong:
            print("  %s: %s" % (a, w))


if __name__ == "__main__":
    main(sys.argv[1]) if len(sys.argv) > 1 else sys.exit(__doc__)
