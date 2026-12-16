#!/usr/bin/env python3
"""Add up the scores, check the proof, and write the ranked spreadsheet.

  python3 rank_resumes.py --dir screening --musts musts.json --check      what's done so far, and any bad quotes
  python3 rank_resumes.py --dir screening --musts musts.json --job "Window cleaner" --out resume-ranking.xlsx

musts.json       [{"id": "M1", "must": "Drives a company truck", "double": true, "counts": "..."}, ...]   five at most
scores/*.json    [{"id": "R001", "M1": [2, "quote from the resume"], "M2": [0, ""]}, ...]
finalists.json   {"R001": {"why": "...", "ask": ["...", "..."], "tie": 1}, ...}   inside --dir, written last

Grades: 3 shown with detail, 2 shown, 1 hinted at, 0 not there. A 1, 2 or 3 needs a quote that is
really in that resume. It stops if anybody is missing or any quote can't be found.
Python 3 standard library only.
"""
import argparse, glob, json, os, re, sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from xlsxlite import Book  # noqa: E402

WORD = {3: "Shown with detail", 2: "Shown", 1: "Hinted at", 0: "Not there"}
NOT_JOB = (r"\bage[ds]?\b|\byoung|\bolder\b|\bgaps?\b(?! in the (?:seal|schedule))|\bschool\b|universit|college|graduat|\baccent|born in|married|\bkids\b|children|pregnan|"
           r"religio|church|disab|\bhealth\b|name sounds|foreign|\bphoto of (?:him|her|them)|neighborhood|zip code|native")


def flat(s):
    s = re.sub("[‘’]", "'", s.lower())
    return re.sub(r"[^\w$%']+", " ", s).strip()


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--dir", default="screening")
    ap.add_argument("--musts", default="musts.json")
    ap.add_argument("--job", default="This job")
    ap.add_argument("--out", default="resume-ranking.xlsx")
    ap.add_argument("--top", type=int, default=5)
    ap.add_argument("--check", action="store_true")
    a = ap.parse_args()
    people = {m["id"]: m for m in json.load(open(os.path.join(a.dir, "manifest.json"), encoding="utf-8"))["people"]}
    musts = json.load(open(a.musts, encoding="utf-8"))
    if not 1 <= len(musts) <= 5:
        sys.exit("STOP: use one to five must-haves. More than that and nobody good gets through.")
    for m in musts:
        if re.search(NOT_JOB, m["must"], re.I):
            print('LOOK the must-have "%s" may not be about the job. Make sure the job really needs it.' % m["must"])
    weight = {m["id"]: 2 if m.get("double") else 1 for m in musts}
    full = 3 * sum(weight.values())
    seen = {}
    for f in glob.glob(os.path.join(a.dir, "batches", "*.txt")):
        for rid, t in re.findall(r"={10} (R\d+) ={10}\n(.*?)(?=\n={10} R\d+ ={10}|\Z)", open(f, encoding="utf-8").read(), re.S):
            seen[rid] = flat(t)
    stop, got = [], {}
    for f in sorted(glob.glob(os.path.join(a.dir, "scores", "*.json"))):
        name = os.path.basename(f)
        try:
            rows = json.load(open(f, encoding="utf-8"))
        except ValueError as e:
            stop.append("%s isn't valid JSON: %s" % (name, e))
            continue
        for r in rows:
            rid = r.get("id")
            if rid not in people:
                stop.append("%s scores %s, and there is no such resume" % (name, rid))
            elif people[rid]["status"] != "ok":
                stop.append("%s scores %s, which is marked %s" % (name, rid, people[rid]["status"]))
            elif rid in got:
                stop.append("%s is scored twice" % rid)
            else:
                got[rid] = r
    for rid, r in got.items():
        pts = 0
        for m in musts:
            v = r.get(m["id"])
            if not (isinstance(v, list) and len(v) == 2 and v[0] in (0, 1, 2, 3)):
                stop.append('%s needs "%s": [grade 0 to 3, "quote"]' % (rid, m["id"]))
                continue
            g, q = v
            if g and not re.sub(r"\[[^\]]*\]|\W", "", q):
                stop.append("%s %s has a grade of %d and no real quote" % (rid, m["id"], g))
            elif q and " " + flat(q) + " " not in " " + seen.get(rid, "") + " ":
                stop.append('%s %s quote is not in the resume: "%s"' % (rid, m["id"], q[:80]))
            pts += g * weight[m["id"]]
        r["pts"] = pts
    ready = [p for p in people.values() if p["status"] == "ok"]
    missing = [p["id"] for p in ready if p["id"] not in got]
    print("%d files. %d to score, %d scored, %d still to do." % (len(people), len(ready), len(got), len(missing)))
    per = {}
    for p in ready:
        per.setdefault(p["batch"], []).append(p["id"])
    for b, ids in sorted(per.items()):
        left = [i for i in ids if i in missing]
        if left:
            print("  batch-%02d still needs %s" % (b, ", ".join(left)))
    for x in stop:
        print("FIX", x)
    if stop:
        sys.exit(1)
    if len(got) >= 30:
        mean = sum(r["pts"] for r in got.values()) / len(got)
        for b, ids in sorted(per.items()):
            v = [got[i]["pts"] for i in ids if i in got]
            if len(v) >= 6 and abs(sum(v) / len(v) - mean) > full * .2:
                print("LOOK batch-%02d averages %.1f and everybody together %.1f. Read three of them again in case the grading got %s" % (
                    b, sum(v) / len(v), mean, "easier" if sum(v) / len(v) > mean else "harder"))
    if a.check:
        return
    if missing:
        sys.exit("STOP: %d people have no score. Nobody gets left out. Score them, then run this again." % len(missing))

    fpath = os.path.join(a.dir, "finalists.json")
    fin = json.load(open(fpath, encoding="utf-8")) if os.path.exists(fpath) else {}
    for rid, v in fin.items():
        hit = re.search(NOT_JOB, " ".join([v.get("why", "")] + v.get("ask", [])), re.I)
        if hit:
            sys.exit('FIX finalists.json: %s mentions "%s". Reasons and questions have to be about the job.' % (rid, hit.group(0)))
    order = [m["id"] for m in sorted(musts, key=lambda m: -weight[m["id"]])]

    def key(rid):           # points, then fewest blanks, then the heavier must-haves
        r = got[rid]
        return (-r["pts"], sum(r[m][0] == 0 for m in order), [-r[m][0] for m in order], fin.get(rid, {}).get("tie", 99))

    other = {}              # two versions from one person: the better one is ranked
    for p in ready:
        q = p.get("same_person")
        if q in got and people[q]["status"] == "ok":
            keep, drop = sorted((q, p["id"]), key=key)
            while keep in other:
                keep = other[keep]
            other[drop] = keep
    ranked = sorted((p["id"] for p in ready if p["id"] not in other), key=lambda i: (key(i), i))
    place = {}
    for i, rid in enumerate(ranked):
        place[rid] = place[ranked[i - 1]] if i and key(ranked[i - 1]) == key(rid) else i + 1
    top, near = ranked[:a.top], ranked[a.top:a.top + 7]
    cut = [i for i in ranked[a.top:] if place[i] == place[top[-1]]]

    def proof(r, m):
        g, q = r[m["id"]]
        return WORD[g] + (': "%s"' % q if q else "")

    def W(v):
        return {"v": v, "s": "wrap"}

    def H(*x):
        return [{"v": v, "s": "head"} for v in x]

    def N(v):
        return {"v": v, "s": "int"}

    def reach(p):
        return W("\n".join(x for x in (p["phone"], p["email"]) if x) or "[not on the resume]")

    T = [[{"v": "%s: the best %d of %d" % (a.job, len(top), len(people)), "s": "title"}],
         [{"v": "The score is only about the must-haves. You decide who to call.", "s": "note"}], [],
         H("Place", "Who", "How to reach them", "Score out of %d" % full, "Why they're here", "Proof, from their resume", "Ask them", "File")]
    for i in top:
        p, r, f = people[i], got[i], fin.get(i, {})
        look = "\nCHECK: " + "; ".join(p["flags"]) if p["flags"] else ""
        T.append([N(place[i]), {"v": "%s (%s)" % (p["name"], i), "s": "strong"}, reach(p), N(r["pts"]), W(f.get("why", "[reason goes here]") + look),
                  W("\n".join("%s. %s" % (m["must"], proof(r, m)) for m in musts)),
                  W("\n".join("%d. %s" % x for x in enumerate(f.get("ask", ["[questions go here]"]), 1))), W(p["file"])])
    T += [[], [{"v": "Just missed it", "s": "group"}]]
    for i in near:
        p, r = people[i], got[i]
        weak = min(musts, key=lambda m: (r[m["id"]][0], -weight[m["id"]]))
        why = "Tied with number %d" % place[i] if i in cut else "Weakest on: %s. %s" % (weak["must"], WORD[r[weak["id"]][0]])
        T.append([N(place[i]), W("%s (%s)" % (p["name"], i)), reach(p), N(r["pts"]), W(fin.get(i, {}).get("why") or why),
                  W("\n".join("%s. %s" % (m["must"], proof(r, m)) for m in musts)), "", W(p["file"])])
    E = [[{"v": "Everybody, %d files" % len(people), "s": "title"}],
         [{"v": "Same place means a real tie. 'Not there' means the resume doesn't say. It doesn't mean they can't.", "s": "note"}], [],
         H("Place", "No.", "Who", "Score out of %d" % full, *[m["must"] + (" (counts double)" if m.get("double") else "") for m in musts],
           "What happened", "Phone", "Email", "File", "Look at")]

    def line(i, where, what, scored):
        p = people[i]
        mid = [N(got[i]["pts"])] + [W(proof(got[i], m)) for m in musts] if scored else [""] * (len(musts) + 1)
        E.append([where, i, W(p["name"]), *mid, what, p["phone"], p["email"], W(p["file"]), W("; ".join(p["flags"]))])
    for i in ranked:
        line(i, N(place[i]), {"v": "Top %d" % a.top, "s": "good"} if i in top else "Ranked", True)
    for i, keep in other.items():
        line(i, "", W("Second version of %s. The better one is ranked" % keep), True)
    copies = [i for i, p in people.items() if p["status"] == "copy"]
    bad = [i for i, p in people.items() if p["status"] == "unreadable"]
    for i in copies:
        line(i, "", W(people[i]["why"]), False)
    for i in bad:
        line(i, "", {"v": "NOT SCORED. " + people[i]["why"], "s": "flag"}, False)
    if len(E) - 4 != len(people) or {r[1] for r in E[4:]} != set(people):
        sys.exit("STOP: %d files went in and %d came out. Don't use this." % (len(people), len(E) - 4))
    B = [[{"v": "Couldn't be read: %d" % len(bad), "s": "title"}],
         [{"v": "Nobody here was judged. Open these yourself, or ask the person to send it again.", "s": "note"}], [], H("No.", "File", "Why", "What to do")]
    for i in bad:
        p = people[i]
        again = re.search("damaged|empty|password|no words in it|Almost nothing", p["why"])
        B.append([i, W(p["file"]), W(p["why"]), W("Ask them to send it again as a PDF or Word file" if again else "Open it and read it, or let Claude look at the page")])
    Q = [[{"v": "How the score works", "s": "title"}], [], H("Must-have", "Most points", "What counts")]
    for m in musts:
        Q.append([W(m["must"]), N(3 * weight[m["id"]]), W(m.get("counts", ""))])
    Q += [[]] + [[W(x)] for x in (
        "3 = shown with detail (how long, how much, what kind). 2 = shown. 1 = hinted at. 0 = the resume doesn't say.",
        "Every grade above 0 has a quote, and a script checked that the quote is really in that resume.",
        "Same points? Fewest blanks goes first, then the must-have that counts double.",
        "Never counted: name, address, age, graduation year, gaps in work, photo, school.",
        "Names, emails, phones, addresses, schools and school years were hidden while scoring, as far as a script can find them.",
        "A resume shows what somebody wrote, not what they can do. Good workers often write bad resumes.",
        "This is a list to help you read. The owner decides who gets a call and who gets hired.",
        "Some places have laws about using AI or automatic tools in hiring. Check the rules where the job is.",
        "Count check: %d files in. %d ranked + %d second versions + %d copies + %d not readable = %d." % (
            len(people), len(ranked), len(other), len(copies), len(bad), len(ranked) + len(other) + len(copies) + len(bad)))]
    b = Book()
    b.sheet("Best %d" % a.top, T, [7, 24, 26, 9, 40, 62, 48, 26], freeze=4, landscape=True)
    b.sheet("Everybody", E, [7, 8, 24, 9] + [38] * len(musts) + [26, 17, 28, 30, 36], freeze=4, filter_row=4, landscape=True)
    b.sheet("Couldn't read", B, [8, 40, 46, 44])
    b.sheet("How it was scored", Q, [80, 12, 60])
    b.save(a.out)
    print("Saved %s. %d in, %d out." % (a.out, len(people), len(E) - 4))
    for i in top:
        print("  %d. %s  %s  %d/%d%s" % (place[i], i, people[i]["name"], got[i]["pts"], full,
                                         "" if i in fin else "   (needs a reason and questions in finalists.json)"))
    if cut:
        print("  TIE for the last spot: %s. Read them side by side on the must-haves and put \"tie\": 1, 2, 3 in finalists.json, or tell the owner it's a tie." % ", ".join(
            [i for i in top if place[i] == place[cut[0]]] + cut))
    print("  Just missed: " + ", ".join("%s %s" % (i, people[i]["name"]) for i in near))


if __name__ == "__main__":
    main()
