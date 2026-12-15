#!/usr/bin/env python3
"""Check the emails before anyone sees them.   python3 check_emails.py emails.md"""
import re, sys
if len(sys.argv) != 2: sys.exit(__doc__)
s = open(sys.argv[1], encoding="utf-8").read(); bad = []; seen = {}; n = 0
for part in re.split(r"^## (?=(?:Welcome|After|Win-back|Monthly))", s, flags=re.M)[1:]:
    name = part.split("\n")[0].split(":")[0]; n += 1
    part = re.split(r"^## ", part, flags=re.M)[0]
    box = {m[1].strip(): m[2].strip() for m in re.finditer(r"^```copy ([^\n]+)\n(.*?)^```", part, re.S | re.M)}
    body = box.get("Body", ""); subs = [v for k, v in box.items() if k.startswith("Subject")]
    if not body: bad.append(name + ": no body"); continue
    if len(subs) < 2: bad.append(name + ": needs two subject lines")
    if "Sends:" not in part: bad.append(name + ": doesn't say when it sends")
    for x in subs:
        if len(x) > 45: bad.append("%s: subject is %d characters, the limit is 45" % (name, len(x)))
        if re.match(r"(re|fwd?):", x, re.I): bad.append(name + ": fake reply in the subject")
        if x.lower() in seen: bad.append("%s: same subject as %s" % (name, seen[x.lower()]))
        seen[x.lower()] = name
    main = body.split("\n--\n")[0]; w = len(main.split())
    if w > 150: bad.append("%s: %d words, the limit is 150" % (name, w))
    q = main.count("?"); links = len(re.findall(r"https?://|\[[^\]]*link[^\]]*\]", main))
    if links > 1: bad.append("%s: %d links, use one" % (name, links))
    if q > 3: bad.append("%s: %d questions, pick one" % (name, q))
    if not re.search(r"unsubscribe|\*\|UNSUB\|\*", body, re.I): bad.append(name + ": no way to unsubscribe")
    if not re.search(r"address", body, re.I): bad.append(name + ": no mailing address")
    for x in ("\u2014", "just checking in", "hope this email finds you", "hope you're well", "circle back", "touch base", "valued customer", "act now", "limited time", "don't miss", "exclusive"):
        if x in (main + " ".join(subs)).lower(): bad.append("%s: take out '%s'" % (name, x))
    print("%-16s %3d words   %s" % (name, w, subs[0] if subs else ""))
print("\n" + ("\n".join("FIX  " + b for b in bad) or "All %d emails pass." % n)); sys.exit(bool(bad))
