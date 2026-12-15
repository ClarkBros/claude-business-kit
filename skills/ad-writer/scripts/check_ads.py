#!/usr/bin/env python3
"""Check the ad words before anyone sees them.   python3 check_ads.py ads.md"""
import re, sys
if len(sys.argv) != 2: sys.exit(__doc__)
s = open(sys.argv[1], encoding="utf-8").read(); bad = []; first = {}
boxes = {m[1].strip(): m[2].strip() for m in re.finditer(r"^```copy ([^\n]+)\n(.*?)^```", s, re.S | re.M)}
ads = sorted({int(n) for n in re.findall(r"^### Ad (\d+)", s, re.M)})
for n in ads:
    t, h, d = (boxes.get("Ad %d %s" % (n, k), "") for k in ("main text", "headline", "small line"))
    for k, v in (("main text", t), ("headline", h)):
        if not v: bad.append("Ad %d has no %s" % (n, k))
    line = t.split("\n")[0]
    if len(line) > 125: bad.append("Ad %d first line is %d characters, the limit is 125" % (n, len(line)))
    if len(h) > 40: bad.append("Ad %d headline is %d characters, the limit is 40" % (n, len(h)))
    if len(d) > 30: bad.append("Ad %d small line is %d characters, the limit is 30" % (n, len(d)))
    key = " ".join(line.lower().split()[:3])
    if key in first: bad.append("Ads %d and %d start the same way" % (first[key], n))
    first[key] = n
    sec = re.split(r"^### Ad \d+", s, flags=re.M)[ads.index(n) + 1]
    for must in ("Button:", "Shoot this:"):
        if must not in sec: bad.append("Ad %d is missing '%s'" % (n, must))
words = " ".join(boxes.values())
for w in ("\u2014", "best in", "#1", "most trusted", "limited time", "only a few", "guaranteed results", "act now", "don't miss", "contact us", "unlock", "elevate", "game changer"):
    if w in words.lower(): bad.append("Take out '%s' or prove it" % w)
if len(ads) != 10: bad.append("There are %d ads, there should be 10" % len(ads))
if len(re.findall(r"^## Angle \d", s, re.M)) != 5: bad.append("There should be 5 angles")
print("\n".join("FIX  " + b for b in bad) or "All %d ads pass." % len(ads)); sys.exit(bool(bad))
