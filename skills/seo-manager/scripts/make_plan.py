#!/usr/bin/env python3
"""Turn plan.json into the spreadsheet, and check it on the way.   python3 make_plan.py plan.json seo-plan.xlsx

plan.json:
{"business": "...", "made_up": false, "first": "The one thing to do this week",
 "fixes":  [{"fix": "", "change_to": "", "why": "", "time": "15 min", "who": ""}],            in order, biggest first
 "pages":  [{"page": "", "address": "/x/", "types": "what people type", "money": 3, "ready": 3, "asked": 3, "why": "", "when": ""}],
 "titles": [{"page": "", "title": "", "description": ""}],
 "links":  [{"from": "", "to": "", "words": "", "where": ""}],
 "not_making": [{"page": "", "why": ""}]}
"""
import json, os, re, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from xlsx_lite import write_xlsx
if len(sys.argv) != 3: sys.exit(__doc__)
d = json.load(open(sys.argv[1], encoding="utf-8")); bad = []; seen = {}
for t in d["titles"]:
    n, m = len(t["title"]), len(t["description"])
    if not 25 <= n <= 60: bad.append("%s: title is %d characters, aim for 25 to 60" % (t["page"], n))
    if not 70 <= m <= 155: bad.append("%s: description is %d characters, aim for 70 to 155" % (t["page"], m))
    if t["title"] in seen: bad.append("%s has the same title as %s" % (t["page"], seen[t["title"]]))
    seen[t["title"]] = t["page"]
pages = sorted(d["pages"], key=lambda p: -(p["money"] + p["ready"] + p["asked"])); names = {p["page"] for p in pages}; into = {n: set() for n in names}
for p in pages:
    if not all(0 <= p[k] <= 3 for k in ("money", "ready", "asked")): bad.append(p["page"] + ": scores go from 0 to 3")
    if p["page"] not in {t["page"] for t in d["titles"]}: bad.append(p["page"] + ": no title written")
for l in d["links"]:
    if l["to"] in into: into[l["to"]].add(l["from"])
    if re.search(r"click here|read more|learn more|^here$", l["words"], re.I): bad.append("Link words '%s' don't say where it goes" % l["words"])
for n, f in into.items():
    if len(f) < 2: bad.append("%s: only %d pages link to it, needs 2" % (n, len(f)))
if "\u2014" in json.dumps(d, ensure_ascii=False): bad.append("Take out the long dashes")
if bad: print("\n".join("FIX  " + b for b in bad)); sys.exit(1)
T = lambda s: {"v": s, "s": "title"}; N = lambda s: {"v": s, "s": "note"}; B = lambda s: {"v": s, "s": "bold"}
F = lambda s: {"v": s, "s": "flag"} if re.search(r"\[[^\]]{3,}\]", s) else s
eg = "Example only. This business is made up. " if d.get("made_up") else ""
fx = [[T("Fix list for " + d["business"])], [N(eg + "Start here: " + d["first"])], ["Order", "What to fix", "Change it to this", "Why it matters", "Time", "Who", "Done?"]] + [[i, B(x["fix"]), F(x["change_to"]), x["why"], x["time"], x["who"], "No"] for i, x in enumerate(d["fixes"], 1)]
pg = [[T("Pages to make, in order")], [N("Scores go from 0 to 3 for each. No search counts here. These come from your own prices, jobs and messages.")], ["Order", "Page", "Web address", "What people type", "Money", "Ready to buy", "Asked for", "Total", "Why", "When"]] + [[i, B(p["page"]), p["address"], p["types"], p["money"], p["ready"], p["asked"], B(p["money"] + p["ready"] + p["asked"]), p["why"], p["when"]] for i, p in enumerate(pages, 1)]
if d.get("not_making"): pg += [[], ["", B("Not making these")]] + [["", x["page"], "", "", "", "", "", "", x["why"]] for x in d["not_making"]]
ti = [[T("Titles and descriptions")], [N("Titles 25 to 60 characters. Descriptions 70 to 155.")], ["Page", "Title", "Length", "Description", "Length"]] + [[B(t["page"]), t["title"], len(t["title"]), t["description"], len(t["description"])] for t in d["titles"]]
li = [[T("Links between your pages")], [N("Use these exact words as the link.")], ["From", "To", "The words to link", "Where on the page"]] + [[B(l["from"]), B(l["to"]), l["words"], l["where"]] for l in d["links"]]
write_xlsx(sys.argv[2], [
    {"name": "Fix list", "widths": [9, 32, 52, 44, 12, 14, 11], "rows": fx, "header_row": 3, "freeze": 3, "dropdowns": {"G4:G%d" % len(fx): ["No", "Yes", "Skip"]}},
    {"name": "Pages to make", "widths": [9, 26, 22, 36, 10, 11, 11, 9, 46, 18], "rows": pg, "header_row": 3, "freeze": 3},
    {"name": "Titles", "widths": [26, 52, 10, 66, 10], "rows": ti, "header_row": 3, "freeze": 3},
    {"name": "Links", "widths": [26, 26, 42, 42], "rows": li, "header_row": 3, "freeze": 3}])
print("Made %s: %d fixes, %d pages, %d links." % (sys.argv[2], len(d["fixes"]), len(pages), len(d["links"])))
