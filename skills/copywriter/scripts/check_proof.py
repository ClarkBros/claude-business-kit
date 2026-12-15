#!/usr/bin/env python3
"""Is everything on the page really in the owner's files?

  python3 check_proof.py sales-page.html business.md policies.txt prices.csv

Lists every number and every claim word on the page and says where it was found.
It can't tell if a fact is used the right way. Read the NOT FOUND lines, then read the page yourself.
"""
import html, os, re, sys
if len(sys.argv) < 3: sys.exit(__doc__)
raw = open(sys.argv[1], encoding="utf-8").read()
raw = re.sub(r"<(style|script|title)\b.*?</\1>|<!--.*?-->", " ", raw, flags=re.S)
raw = re.sub(r"</(p|h\d|li|td|th|dt|dd|summary|div|cite|blockquote|a)>", ".\n", raw); page = html.unescape(re.sub(r"<[^>]+>", "", raw))
src = {os.path.basename(f): open(f, encoding="utf-8", errors="ignore").read().lower().replace(",", "") for f in sys.argv[2:]}
CLAIMS = "insured licensed certified bonded guarantee guaranteed refund family-owned years award rated stars reviews best fastest cheapest safest only one thousands hundreds same-day 24/7 eco-friendly non-toxic pet-safe veteran warranty local experts trained free".split(" ")
NUM = {"one": "1", "two": "2", "three": "3", "five": "5"}
miss = 0
def line(i):
    return re.sub(r"\s+", " ", re.split(r"[.!?]\s", page[:i])[-1] + re.split(r"[.!?]\s", page[i:])[0]).strip()[:95]
def say(what, i):
    global miss
    k = what.lower().strip("$").replace(",", "").replace(" ", " ")
    pat = r"(?<![\w.])%s(?:\.0+)?(?![\w]|\.\d)" % re.escape(k)
    where = [f for f, t in src.items() if re.search(pat, t)]
    if not where: miss += 1
    print("%-10s %-12s %s\n%24s\"%s\"" % ("found" if where else "NOT FOUND", what, "in " + ", ".join(where) if where else "", "", line(i)))
seen = set()
for m in re.finditer(r"\$?\d[\d,]*(?:\.\d+)?%?", page):
    if m[0] in seen or "[" in line(m.start()): continue
    seen.add(m[0]); say(m[0].rstrip(","), m.start())
for c in CLAIMS:
    c = c.replace(" ", " "); m = re.search(r"\b%s\b" % re.escape(c), page, re.I)
    if m: say(c, m.start())
left = re.findall(r"\[[^\]\n]{3,90}\]", page)
for b in dict.fromkeys(left): print("FILL IN    " + b)
for w in ("\u2014", "solutions", "trusted", "hassle-free", "world-class", "next level", "top-notch", "professional", "affordable", "passionate", "act now"):
    if w in page.lower(): print("REWRITE    '%s' says nothing" % w); miss += 1
print("\n%d to look at." % miss); sys.exit(bool(miss))
