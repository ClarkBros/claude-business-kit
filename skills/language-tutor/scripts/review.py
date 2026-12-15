#!/usr/bin/env python3
"""Keeps the progress file: what you got wrong, and the day it comes back. Standard library only.

  review.py FILE start --language Spanish --level A2 --goal "talk with my neighbors"
  review.py FILE add "I said" "better" "why"      a mistake, back tomorrow
  review.py FILE due                              what to bring into today's talk
  review.py FILE got 3 5                          used it right today, so it comes back later
  review.py FILE missed 4                         wrong again, back tomorrow
  review.py FILE log "Cafe. Ordered, asked for the bill."   end the lesson, move the plan on a day
  review.py FILE status

It comes back after 1, 3, 7, 14 and 30 days. Right five times and it moves to Known.
The file is plain text. You can read it, print it and fix it by hand."""
import argparse, os, re, sys
from datetime import date, timedelta

GAPS = [1, 3, 7, 14, 30]
HEAD = "| # | What I said | Better | Why | Right so far | Comes back |\n|---|---|---|---|---|---|"


def cell(s):
    return re.sub(r"\s+", " ", str(s)).replace("|", "/").strip()


def load(p):
    t = open(p, encoding="utf-8").read()
    f = dict(re.findall(r"^- (\w[\w ]*): (.*)$", t.split("## ")[0], re.M))
    parts = {m[0].strip(): m[1].strip() for m in re.findall(r"^## (.+?)\n(.*?)(?=^## |\Z)", t, re.S | re.M)}
    rows = []
    for line in parts.get("Coming back", "").splitlines():
        c = [x.strip() for x in line.strip().strip("|").split("|")]
        if len(c) == 6 and c[0].isdigit():
            try:
                rows.append(dict(id=int(c[0]), said=c[1], better=c[2], why=c[3], box=int(c[4]), due=date.fromisoformat(c[5])))
            except ValueError:
                sys.exit(f"STOPPED: line {c[0]} in Coming back has a date or number I can't read: {line}")
    title = re.match(r"# (.*)", t)
    return dict(title=title.group(1) if title else "My language", f=f, rows=rows, known=parts.get("Known", "").strip(), log=parts.get("Lessons", "").strip(), notes=parts.get("Notes", "").strip())


def save(p, d):
    o = [f"# {d['title']}", ""] + [f"- {k}: {v}" for k, v in d["f"].items()] + ["", "## Coming back", HEAD]
    o += [f"| {r['id']} | {r['said']} | {r['better']} | {r['why']} | {r['box']} | {r['due']} |" for r in sorted(d["rows"], key=lambda r: (r["due"], r["id"]))]
    o += ["", "## Known", d["known"] or "Nothing here yet.", "", "## Lessons", d["log"] or "None yet.", "", "## Notes", d["notes"] or "None yet.", ""]
    tmp = p + ".tmp"
    open(tmp, "w", encoding="utf-8").write("\n".join(o))
    os.replace(tmp, p)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("file")
    ap.add_argument("do", choices=["start", "add", "due", "got", "missed", "log", "status"])
    ap.add_argument("words", nargs="*")
    ap.add_argument("--language", default="Spanish")
    ap.add_argument("--level", default="A1")
    ap.add_argument("--goal", default="")
    ap.add_argument("--today", type=date.fromisoformat, default=date.today())
    ap.add_argument("--max", type=int, default=6, help="most to bring back in one lesson")
    a = ap.parse_args()
    if a.do == "start":
        if os.path.exists(a.file):
            sys.exit(f"STOPPED: {a.file} is already there. I won't write over it.")
        save(a.file, dict(title=f"My {a.language}", f={"Language": a.language, "Level": a.level, "Goal": a.goal or "[ask]", "Plan day": "1 of 30", "Last lesson": "none"}, rows=[], known="", log="", notes=""))
        return print("Started", a.file)
    d = load(a.file)
    rows = {r["id"]: r for r in d["rows"]}
    if a.do == "add":
        if len(a.words) < 2:
            sys.exit('add needs "what they said" "better" "why"')
        said, better, why = [cell(x) for x in (a.words + [""])[:3]]
        same = next((r for r in d["rows"] if r["better"].lower() == better.lower()), None)
        if same:
            same.update(box=0, due=a.today + timedelta(days=1), said=said)
            print(f"Already there as {same['id']}. It comes back tomorrow.")
        else:
            used = list(rows) + [int(x) for x in re.findall(r"^- \((\d+)\)", d["known"], re.M)]
            n = max(used or [0]) + 1
            d["rows"].append(dict(id=n, said=said, better=better, why=why, box=0, due=a.today + timedelta(days=1)))
            print(f"{n}: {better}  back {a.today + timedelta(days=1)}")
    elif a.do in ("got", "missed"):
        for w in a.words:
            r = rows.get(int(w)) if w.isdigit() else None
            if not r:
                print(f"No number {w} in the list.")
                continue
            if a.do == "missed":
                r.update(box=0, due=a.today + timedelta(days=1))
                print(f"{w}: back tomorrow")
            elif r["due"] > a.today:
                print(f"{w}: right, but it wasn't due. Left as it is.")
            else:
                r["box"] += 1
                if r["box"] >= len(GAPS):
                    d["rows"].remove(r)
                    d["known"] = (d["known"] + "\n" if d["known"] and not d["known"].startswith("Nothing") else "") + f"- ({r['id']}) {r['better']}"
                    print(f"{w}: known. Moved off the list.")
                else:
                    r["due"] = a.today + timedelta(days=GAPS[r["box"]])
                    print(f"{w}: right {r['box']} of 5. Back {r['due']}")
    elif a.do == "due":
        due = sorted([r for r in d["rows"] if r["due"] <= a.today], key=lambda r: (r["box"], r["due"], r["id"]))
        print(f"Plan day {d['f'].get('Plan day')}. Last lesson: {d['f'].get('Last lesson')}. {len(due)} due" + (f", here are {a.max}. The rest wait, no rush." if len(due) > a.max else "."))
        for r in due[:a.max]:
            print(f"{r['id']}: they said \"{r['said']}\", better \"{r['better']}\" ({r['why']})")
        return
    elif a.do == "log":
        m = re.match(r"(\d+) of (\d+)", d["f"].get("Plan day", "1 of 30"))
        n = int(m[1]) + 1
        d["f"]["Plan day"] = f"{n} of {m[2]}" if n <= int(m[2]) else f"{m[2]} of {m[2]}"
        d["f"]["Last lesson"] = str(a.today)
        d["log"] = f"- {a.today}, day {m[1]}: {cell(' '.join(a.words))}" + ("\n" + d["log"] if d["log"] and not d["log"].startswith("None") else "")
        print(f"Saved. Next time is day {n}." if n <= int(m[2]) else "Saved. That was day 30. Do the check again and pick the next plan.")
    else:
        k = len(re.findall(r"^- \(", d["known"], re.M))
        nxt = min((r["due"] for r in d["rows"]), default=None)
        print(f"{d['title']}. Level {d['f'].get('Level')}. Plan day {d['f'].get('Plan day')}.\n{len(d['rows'])} coming back, {k} known. Next one due: {nxt or 'nothing yet'}")
        return
    save(a.file, d)


if __name__ == "__main__":
    main()
