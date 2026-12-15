#!/usr/bin/env python3
"""Checks a contract review against the contract. Plain Python, no installs.
python3 check_review.py contract.txt review.md

- every numbered clause in the contract has a row in the review with a color
- every quote in the clause table and every "Theirs:" line is really in the contract, word for word
- no words only a lawyer should use
"""
import re, sys


def norm(t):
    for a, b in (("“", '"'), ("”", '"'), ("’", "'"), ("‘", "'")):
        t = t.replace(a, b)
    return re.sub(r"\s+", " ", t).strip().lower()


def main(cpath, rpath):
    con, rev = open(cpath, encoding="utf-8").read(), open(rpath, encoding="utf-8").read()
    bad = []
    nums = re.findall(r"^\s*(?:section\s+)?(\d{1,2})[.)]\s+\S", con, re.M | re.I)
    sec = re.search(r"## Every clause.*?(?=\n## )", rev, re.S)
    rows = {}
    for l in (sec.group(0) if sec else "").split("\n"):
        m = re.match(r"\|\s*(\d+)\s*\|", l)
        if m:
            rows[m.group(1)] = l
    if not nums:
        print("NOTE: no numbered clauses found in the contract. Check coverage by hand.")
    for n in dict.fromkeys(nums):
        if n not in rows:
            bad.append(f"Clause {n} isn't in the review.")
        elif not re.search(r"\b(RED|YELLOW|GREEN)\b", rows[n]):
            bad.append(f"Clause {n} has no grade.")
    nc, quotes = norm(con), []
    for l in list(rows.values()) + re.findall(r"^\*\*Theirs:\*\*.*$", rev, re.M):
        quotes += re.findall(r'"([^"]{6,})"', l.replace("“", '"').replace("”", '"'))
    for q in quotes:
        for piece in q.split("..."):
            if norm(piece).strip(" .,") not in nc:
                bad.append(f'Not word for word in the contract: "{piece.strip()}"')
    for n, l in rows.items():
        if re.search(r"\b(RED|YELLOW)\b", l):
            if '"' not in l.replace("“", '"'):
                bad.append(f"Clause {n} is graded red or yellow without a quote.")
            if "RED" in l and not re.search(rf"### Clause {n}\b", rev):
                bad.append(f"Clause {n} is red but has no wording to ask for.")
    main_part = re.split(r"\n## Take these to a lawyer", rev)[0]
    for w in ("illegal", "unenforceable", "not enforceable", "void"):
        if re.search(rf"\b{w}\b", main_part, re.I):
            bad.append(f'Says "{w}". Move that to the lawyer questions.')
    if "not legal advice" not in rev.lower():
        bad.append("Missing: This is not legal advice.")
    g = {c: sum(1 for l in rows.values() if re.search(rf"\b{c}\b", l)) for c in ("RED", "YELLOW", "GREEN")}
    print(f"{len(rows)} of {len(set(nums))} clauses graded. {g['RED']} red, {g['YELLOW']} yellow, {g['GREEN']} green. {len(quotes)} quotes checked.")
    if bad:
        print("FIX THESE:"); [print(" -", b) for b in bad]; return 1
    print("CLEAN"); return 0


if __name__ == "__main__":
    if len(sys.argv) != 3:
        sys.exit(__doc__)
    sys.exit(main(*sys.argv[1:]))
