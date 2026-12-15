#!/usr/bin/env python3
"""How long is each script when you say it out loud?   python3 time_script.py scripts.md

Reads the tables under "### The script". Counts about 2.5 spoken words a second, which is normal talking.
A number like 650 counts as three words, because that's how long it takes to say.
"""
import re, sys
if len(sys.argv) != 2: sys.exit(__doc__)
s = open(sys.argv[1], encoding="utf-8").read(); bad = 0
def cells(l): return [c.strip() for c in l.strip().strip("|").split("|")]
for part in re.split(r"^## (?=Script )", s, flags=re.M)[1:]:
    name = part.split("\n")[0]; m = re.search(r"Length: (\d+)", part); want = int(m[1]) if m else 45
    body = part.split("### The script")[-1]; words = 0
    for l in body.split("\n"):
        if not l.startswith("|") or re.match(r"\|[\s:-]+\|", l): continue
        c = cells(l)
        t = re.match(r"(\d+) to (\d+)", c[0])
        if not t: continue
        say = re.sub(r"\([^)]*\)", "", c[1]); n = len(re.findall(r"[\w$'.,]*\w", say)) + 2 * len(re.findall(r"\$?\d{2,}", say)); words += n; sec = int(t[2]) - int(t[1])
        if n / 2.5 > sec + 1: bad += 1; print("  TOO FAST  %s seconds: %d words needs about %d seconds" % (c[0], n, round(n / 2.5)))
        if len(re.findall(r"\w+", c[2])) > 9: bad += 1; print("  TOO LONG  on screen at %s: \"%s\"" % (c[0], c[2]))
    talk = words / 2.5
    print("%-58s %3d words, about %d seconds of talking in %d" % (name[:58], words, round(talk), want))
    if talk > want: bad += 1; print("  Cut about %d words" % round((talk - want) * 2.5))
    if len(re.findall(r"^\| [ABC] \|", part, re.M)) != 3: bad += 1; print("  Needs 3 openings")
sys.exit(bool(bad))
