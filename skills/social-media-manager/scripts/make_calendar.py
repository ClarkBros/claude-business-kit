#!/usr/bin/env python3
"""Turn posts.json into the 30-day spreadsheet, and check the posts on the way.

  python3 make_calendar.py posts.json 30-days.xlsx --keep-out "Karen,Ortiz"

Python 3 only, nothing to install.
"""
import collections, datetime, json, os, re, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from xlsx_lite import write_xlsx
a = sys.argv[1:]; names = []
if "--keep-out" in a: i = a.index("--keep-out"); names = [x.strip() for x in a[i + 1].split(",") if x.strip()]; a = a[:i] + a[i + 2:]
if len(a) != 2: sys.exit(__doc__)
d = json.load(open(a[0], encoding="utf-8")); P = sorted(d["posts"], key=lambda p: p["date"]); fix = []; starts = {}; last = None
BR = re.compile(r"\[[^\]\n]{3,}\]")
for p in P:
    t = p["text"]; day = p["date"]; first = t.split("\n")[0]
    for k in ("date", "where", "kind", "text", "picture", "shoot", "from"):
        if not p.get(k): fix.append("%s: missing %s" % (day, k))
    for n in names:
        if re.search(r"\b%s\b" % re.escape(n), t + p["picture"], re.I): fix.append("%s: has the name %s in it" % (day, n))
    if len(first) > 125: fix.append("%s: first line is %d characters, only about 125 show" % (day, len(first)))
    if len(t) > 900: fix.append("%s: %d characters, cut it" % (day, len(t)))
    if len(re.findall(r"#\w", t)) > 3: fix.append(day + ": more than 3 hashtags")
    k = " ".join(re.findall(r"\w+", first.lower())[:3])
    if k in starts: fix.append("%s starts the same way as %s" % (day, starts[k]))
    starts[k] = day
    if p["kind"] == last: fix.append("%s: two '%s' posts in a row" % (day, last))
    last = p["kind"]
    for w in ("\u2014", "elevate", "transform", "curb appeal", "don't wait", "look no further", "we are proud", "excited to", "thrilled", "game changer", "what do you think?", "book today"):
        if w in t.lower(): fix.append("%s: take out '%s'" % (day, w))
asks = sum(p["kind"] == "ask" for p in P); days = [p["date"] for p in P]
if asks > len(P) / 5: fix.append("%d of %d posts sell, keep it to 1 in 5" % (asks, len(P)))
if len(set(days)) < len(days): fix.append("Two posts on one day")
need = [(p["date"], b) for p in P for b in BR.findall(p["text"])]
if fix: print("\n".join("FIX  " + f for f in fix)); sys.exit(1)
D = datetime.date.fromisoformat; H = lambda *x: [{"v": v, "s": "head"} for v in x]
note = "Example only. This business is made up." if d.get("made_up") else "Copy the words, take the picture, change the status."
rows = [[{"v": "30 days of posts for " + d["business"], "s": "title"}], [{"v": note, "s": "note"}], H("Day", "Where", "Kind", "The post, ready to paste", "Picture or video", "Where it came from", "Status")]
for p in P: rows.append([D(p["date"]), p["where"], p["kind"], {"v": p["text"], "s": "flag" if BR.search(p["text"]) else "body"}, p["picture"], p["from"], "Fill in first" if BR.search(p["text"]) else "Ready"])
shots = collections.OrderedDict()
for p in P: shots.setdefault(p["shoot"], []).append(p)
s2 = [[{"v": "Photos to take, grouped by trip", "s": "title"}], [{"v": "One job can cover a week of posts. Ask the owner of the house first.", "s": "note"}], H("When and where", "What to shoot", "For the post on", "Got it?")]
for k, ps in shots.items():
    for i, p in enumerate(ps): s2.append([{"v": k if i == 0 else "", "s": "bold"}, p["picture"], D(p["date"]), "No"])
s3 = [[{"v": "Fill in first", "s": "title"}], [{"v": "Yellow posts need one of these before they go up.", "s": "note"}], H("Post on", "What I need from you", "Your answer")] + [[D(x), b.strip("[]"), ""] for x, b in need]
for x in d.get("check", []): s3.append(["Check", x, ""])
write_xlsx(a[1], [
    {"name": "Posts", "widths": [13, 14, 11, 62, 38, 34, 14], "rows": rows, "header_row": 3, "freeze": 3, "dropdowns": {"G4:G%d" % len(rows): ["Ready", "Fill in first", "Posted", "Skip"]}},
    {"name": "Photos to take", "widths": [30, 62, 16, 12], "rows": s2, "header_row": 3, "freeze": 3, "dropdowns": {"D4:D%d" % len(s2): ["No", "Yes"]}},
    {"name": "Fill in first", "widths": [14, 70, 50], "rows": s3, "header_row": 3, "freeze": 3}])
print("Made %s: %d posts, %s to %s. %d sell. %d need a fact from the owner." % (a[1], len(P), days[0], days[-1], asks, len(set(x for x, _ in need))))
print("Mix: " + ", ".join("%s %d" % x for x in collections.Counter(p["kind"] for p in P).most_common()))
