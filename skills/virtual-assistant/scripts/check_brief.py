#!/usr/bin/env python3
"""Check the morning brief before the owner sees it.   python3 check_brief.py morning-brief.md --year 2026

Looks for: weekdays that don't match their dates, emails that went missing, filler lines,
long dashes, threats in payment notes, and facts still in [brackets] that aren't listed."""
import datetime as dt, re, sys
if len(sys.argv) < 2: sys.exit(__doc__)
s = open(sys.argv[1], encoding="utf-8").read(); bad = []
year = int(sys.argv[sys.argv.index("--year") + 1]) if "--year" in sys.argv else dt.date.today().year
MON = "january february march april may june july august september october november december".split()
DAY = "monday tuesday wednesday thursday friday saturday sunday".split()
for m in re.finditer(r"\b(mon|tues?|wed(?:nes)?|thu(?:rs)?|fri|sat(?:ur)?|sun)(?:day)?,? (?:the )?(%s)[a-z]*\.? (\d{1,2})(?:st|nd|rd|th)?\b" % "|".join(x[:3] for x in MON), s, re.I):
    mo = [x[:3] for x in MON].index(m[2].lower()) + 1
    best = []
    for y in (year, year + 1) if mo <= 3 else (year,):
        try: best.append(DAY[dt.date(y, mo, int(m[3])).weekday()])
        except ValueError: bad.append('"%s" is not a real date' % m[0])
    if best and not any(b.startswith(m[1].lower()[:3]) for b in best): bad.append('"%s" is wrong. That date is a %s' % (m[0], " or ".join(best)))
m = re.search(r"Emails: (\d+) in\. (.+)", s)
if not m: bad.append("Add the count line: Emails: 9 in. 4 to answer, 1 promise, 3 to know, 1 skip.")
elif sum(map(int, re.findall(r"(\d+) (?!in\b)[a-z]", m[2]))) != int(m[1]): bad.append("%s emails came in, but the parts don't add up to that: %s" % (m[1], m[2]))
boxes = re.findall(r"^```copy [^\n]+\n(.*?)^```", s, re.S | re.M)
if not boxes: bad.append("No replies in copy boxes")
need = re.search(r"^## I need from you\n(.*?)(?=^## |\Z)", s, re.S | re.M)
for b in boxes:
    for x in re.findall(r"\[([^\]\n]{2,80})\]", b):
        if not need: bad.append('[%s] is in a reply, and there is no "I need from you" list' % x)
    for w in ("just checking in", "touching base", "circling back", "i hope this email finds you", "haven't heard from you", "last chance", "lawyer", "attorney", "collections", "credit report", "small claims", "legal action", "at your earliest convenience"):
        if w in b.lower(): bad.append('A reply says "%s". Take it out' % w)
if "—" in s: bad.append("Long dashes found")
for h in ("## Today", "## Fix these on the calendar", "## Answer these"):
    if h not in s: bad.append("Missing the part called '%s'" % h[3:])
print("\n".join("FIX  " + b for b in dict.fromkeys(bad)) or "Brief passes. %d messages ready." % len(boxes)); sys.exit(bool(bad))
