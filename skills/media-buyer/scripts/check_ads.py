#!/usr/bin/env python3
"""Check the new ads before anyone sees them.   python3 check_ads.py new-ads.md"""
import re, sys
if len(sys.argv) != 2: sys.exit(__doc__)
s = open(sys.argv[1], encoding="utf-8").read(); bad = []; first = {}
boxes = {m[1].strip(): m[2].strip() for m in re.finditer(r"^```copy ([^\n]+)\n(.*?)^```", s, re.S | re.M)}
ads = [int(n) for n in re.findall(r"^### New ad (\d+)", s, re.M)]
parts = re.split(r"^### New ad \d+", s, flags=re.M)[1:]
google = "Google" in s.split("### New ad")[0]
if not ads: bad.append("No '### New ad 1' headings found")
if len(set(ads)) != len(ads): bad.append("Two ads have the same number")
for n, sec in zip(ads, parts):
    t, h, d = (boxes.get("New ad %d %s" % (n, k), "") for k in ("main text", "headline", "small line"))
    for k, v in (("main text", t), ("headline", h)):
        if not v: bad.append("New ad %d has no %s" % (n, k))
    if google:
        heads, descs = [x for x in h.split("\n") if x.strip()], [x for x in t.split("\n") if x.strip()]
        bad += ['New ad %d headline is %d characters, Google allows 30: "%s"' % (n, len(x), x) for x in heads if len(x) > 30]
        bad += ['New ad %d description is %d characters, Google allows 90: "%s"' % (n, len(x), x[:40]) for x in descs if len(x) > 90]
        if len(heads) < 8: bad.append("New ad %d has %d headlines. Write 8 to 15, one on each line" % (n, len(heads)))
        if len(descs) < 2: bad.append("New ad %d needs at least 2 descriptions, one on each line" % n)
    else:
        line = t.split("\n")[0]
        if len(line) > 125: bad.append("New ad %d first line is %d characters, the limit is 125" % (n, len(line)))
        if len(h) > 40: bad.append("New ad %d headline is %d characters, the limit is 40" % (n, len(h)))
        if len(d) > 30: bad.append("New ad %d small line is %d characters, the limit is 30" % (n, len(d)))
    key = " ".join(t.lower().split()[:3])
    if t and key in first: bad.append("New ads %d and %d start the same way" % (first[key], n))
    first[key] = n
    for must in ("Replaces:", "What's different:") + (() if google else ("Button:", "Shoot this:")):
        if must not in sec: bad.append("New ad %d is missing '%s'" % (n, must))
words = " ".join(boxes.values()).lower()
for w in ("—", "best in", "#1", "most trusted", "limited time", "only a few", "guaranteed results", "act now", "don't miss", "contact us", "unlock", "elevate", "game changer"):
    if w in words: bad.append("Take out '%s' or prove it" % w)
print("\n".join("FIX  " + b for b in bad) or "All %d new ads pass." % len(ads)); sys.exit(bool(bad))
