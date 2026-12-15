#!/usr/bin/env python3
"""Checks a hiring pack before anyone sees it. Plain Python, no installs.
Usage: python3 check_pack.py pack.md
Catches wording that isn't about the job, missing pay, a post that's too long, and points that don't add up.
It can miss things. Read the questions yourself too.
"""
import re, sys

BAD_POST = {r"\byoung\b|youthful|digital native|recent (college )?grad": "sounds like an age limit",
    r"\bsalesman\b|\bwaitress\b|\bhandyman\b|\bgirl\b|\bguys?\b|manpower": "sounds like men only or women only",
    r"native (english )?speaker|no accent|us citizens? only": "is about where someone was born",
    r"able.?bodied|\bhealthy\b|physically fit": "screens out people with a disability. Say the real task",
    r"competitive (pay|salary|wage)|\bDOE\b|pay depends": "hides the pay. Put the range",
    r"rock ?star|ninja|guru|we('re| are) (like )?a family": "says nothing. Delete it"}
BAD_ASK = {r"how old|what year (did|were) you|date of birth|birth ?day|graduat\w+ (from )?high school": "age",
    r"married|husband|wife|\bkids\b|children|pregnan|babysit|child ?care|boyfriend|girlfriend": "family",
    r"church|religio|pray|sabbath|holidays do you": "religion",
    r"where (are|were) you (from|born)|accent|native language|citizen": "where someone was born",
    r"disab|medic|health|injur|workers.? comp|sick days|illness|doctor": "health, before an offer",
    r"arrested|convict|felon|criminal": "criminal record. Check your state's timing first",
    r"(last|current|previous) (job )?(pay|salary)|what (did|do) you (make|earn)|salary history": "past pay. Ask what they want to earn",
    r"union|who did you vote|political": "politics or unions"}


def main(path):
    md = open(path, encoding="utf-8").read()
    problems = []
    m = re.search(r"## 2\..*?\n(.*?)(?=\n## )", md, re.S)
    post = "\n".join(l[1:].strip() for l in (m.group(1) if m else "").split("\n") if l.startswith(">"))
    if not post:
        problems.append("No job post found under '## 2.'")
    for pat, why in BAD_POST.items():
        for hit in re.finditer(pat, post, re.I):
            problems.append(f'Job post says "{hit.group(0)}": {why}.')
    first = "\n".join([l for l in post.split("\n") if l.strip()][:3])
    if post and not re.search(r"\$\s?\d", first):
        problems.append("No dollar pay in the first three lines of the post.")
    n = len(re.findall(r"\w[\w'$.,/]*", post))
    if post and not 120 <= n <= 320:
        problems.append(f"Job post is {n} words. Aim for 150 to 300.")
    body = re.split(r"\n## 10\.", md)[0]
    for q in re.findall(r"[^.?!|>\n]*\?", body):
        for pat, why in BAD_ASK.items():
            if re.search(pat, q, re.I):
                problems.append(f'Question about {why}: "{q.strip()}"')
    for sec, label in (("6", "Paid test"),):
        s = re.search(rf"## {sec}\..*?(?=\n## )", md, re.S)
        if s:
            if not re.search(r"\$\s?\d", s.group(0)):
                problems.append("The test has no pay amount.")
            pts = [int(x) for x in re.findall(r"^\|[^|]+\|\s*(\d+)\s*\|\s*\|?\s*$", s.group(0), re.M)]
            tot = re.search(r"\|\s*\*\*Total\*\*\s*\|\s*\*\*(\d+)\*\*", s.group(0))
            if tot and sum(pts) != int(tot.group(1)):
                problems.append(f"{label} points add up to {sum(pts)}, but the total says {tot.group(1)}.")
    bar = re.search(r"\|\s*The bar\s*\|.*?(\d+) out of (\d+)", md)
    mx = re.search(r"Most points possible:\s*\**(\d+)", md)
    if bar and mx and bar.group(2) != mx.group(1):
        problems.append(f"The bar is out of {bar.group(2)}, the sheets add to {mx.group(1)}.")
    if "not legal advice" not in md.lower():
        problems.append("Missing the line: This is a hiring guide, not legal advice.")
    if "—" in md:
        problems.append("Long dashes found.")
    print(f"Job post: {n if post else 0} words")
    if problems:
        print("FIX THESE:"); [print(" -", p) for p in problems]; return 1
    print("CLEAN: wording, pay, length and points all check out."); return 0


if __name__ == "__main__":
    if len(sys.argv) != 2:
        sys.exit(__doc__)
    sys.exit(main(sys.argv[1]))
