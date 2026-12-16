#!/usr/bin/env python3
"""One long video in, up to ten captioned vertical clips out. Your original is never changed.

First time:  python3 clip.py setup
1. Listen:   python3 clip.py read VIDEO [--names "Dalton, Ray"]     makes a folder with transcript.txt
2. Choose:   write picks.json in that folder (see references/picking.md)
3. Check:    python3 clip.py check FOLDER
4. Make:     python3 clip.py make FOLDER [--only 3]                 makes the clips and review.html
Stopped halfway? Run the same command again. It carries on from where it was.
"""
import argparse, hashlib, html, json, re, sys, time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import media as m

MOST, SHORT, LONG = 10, 20, 60
SCORES = {"cold_open": "First line works cold", "stands_alone": "Makes sense on its own", "one_idea": "One idea", "payoff": "Has a payoff"}
LEAN = {"so", "and", "but", "or", "because", "he", "she", "they", "it", "it's", "that", "that's", "this", "which", "also", "yeah", "then", "those", "these", "well", "anyway", "plus"}


def sentences(words):
    """Whole sentences with numbers. A clip can only start and end on one of these."""
    out, cur = [], []
    for k, w in enumerate(words):
        cur.append(w)
        gap = words[k + 1]["s"] - w["e"] if k + 1 < len(words) else 9
        nxt = words[k + 1]["w"] if k + 1 < len(words) else ""
        # A pause and then a capital letter is a new sentence even when the full stop went missing.
        stop = m.ends(w["w"]) or (gap > 0.25 and nxt[:1].isupper() and not re.match(r"I\b", nxt) and not w["w"].endswith(","))
        if stop or gap > 1.5 or (len(cur) > 40 and gap > 0.5):
            out.append({"id": f"S{len(out) + 1}", "a": cur[0]["i"], "b": cur[-1]["i"] + 1, "s": cur[0]["s"], "e": cur[-1]["e"], "whole": stop or gap > 1.5,
                        "text": " ".join(x["w"] for x in cur)})
            cur = []
    return out


def hear(job, folder):
    info = m.probe(job["video"])
    words, mask, db, total = m.hear(info, folder / "work", job["lang"], job["names"])
    return info, words, mask, db, total, sentences(words)


def load(folder):
    folder = Path(folder)
    folder = folder.parent if folder.is_file() else folder
    f = folder / "job.json"
    if not f.exists():
        raise m.Stop(f"Nothing read yet in {folder}. Run read on the video first.")
    job = json.loads(f.read_text(encoding="utf-8"))
    if not Path(job["video"]).exists():
        raise m.Stop(f"The original isn't at {job['video']} any more. Put it back there and run this again.")
    return job, folder


def read(a):
    info = m.probe(a.video)
    folder = m.folder_for(a.video, "clips")
    job = {"video": info["path"], "lang": a.lang, "names": a.names}
    m.write_json(folder / "job.json", job)
    m.say(f"{Path(a.video).name}: {m.clock(info['dur'])}, {info['w']}x{info['h']}. Listening. It saves as it goes, so it's fine to stop and run this again.")
    t0 = time.time()
    _, words, _, _, total, S = hear(job, folder)
    with open(folder / "transcript.txt", "w", encoding="utf-8") as f:
        f.write(f"{Path(a.video).name}, {m.clock(total)}, {len(S)} sentences. Number, start time, seconds long, words. (...) means a long quiet gap came before it.\n\n")
        last = 0
        for s in S:
            f.write(("(...) " if s["s"] - last > 2 else "") + f"{s['id']} {m.clock(s['s'])} {s['e'] - s['s']:.0f}s  {s['text']}{'' if s['whole'] else '  [not a full sentence]'}\n")
            last = s["e"]
    m.say(f"\nDone in {time.time() - t0:.0f}s: {len(words)} words, {len(S)} sentences.\nRead all of {folder / 'transcript.txt'}\nThen write {folder / 'picks.json'} and run: clip.py check \"{folder}\"")
    return 0


def lay_out(c, words, mask, db, total, S, fps):
    """Exact start, end and cuts for one pick."""
    by = {s["id"]: k for k, s in enumerate(S)}
    for k in ("start", "end"):
        if str(c.get(k, "")).upper() not in by:
            raise m.Stop(f"{k} '{c.get(k)}' isn't a sentence number in transcript.txt")
    i, j = by[c["start"].upper()], by[c["end"].upper()]
    if j < i:
        raise m.Stop("it ends before it starts")
    skip = {str(x).upper() for x in c.get("skip", [])}
    if skip - {s["id"] for s in S[i + 1:j]}:
        raise m.Stop("skip can only list sentences between the first and the last")
    W = words[S[i]["a"]:S[j]["b"]]
    gone = {w for s in S[i:j + 1] if s["id"] in skip for w in range(s["a"], s["b"])}
    if c.get("tidy", True):
        for t in m.find_takes(W)[0]:
            gone |= {W[x]["i"] for x in range(t["from"], t["to"])}
    before = words[W[0]["i"] - 1]["e"] if W[0]["i"] else 0
    after = words[W[-1]["i"] + 1]["s"] if W[-1]["i"] + 1 < len(words) else total
    a0 = round(max((before + W[0]["s"]) / 2 if W[0]["i"] else 0, W[0]["s"] - 0.5), 2)
    b0 = min((after + W[-1]["e"]) / 2 if after < total else total, W[-1]["e"] + 0.6)
    x, y = int(a0 * 100), int(b0 * 100) + 1
    moved = [dict(w, s=round(w["s"] - a0, 3), e=round(w["e"] - a0, 3)) for w in W]
    segs = m.segments(moved, gone, mask[x:y], db[x:y], b0 - a0, fps[0] / fps[1], pause=float(c.get("pause", 0.6)), tail=0.22)
    shown = [dict(w, h=w["w"]) for w in moved if w["i"] not in gone]
    for old, new in c.get("fix", []):
        for w in shown:
            if m.norm(w["w"]) == m.norm(old):
                w["w"] = new + re.search(r"[.,?!;:]*$", w["w"]).group(0)
    return {"start": a0, "segs": segs, "shown": shown, "i": i, "j": j, "from": W[0]["s"], "to": W[-1]["e"], "seconds": sum(q - p for p, q in segs) * fps[1] / fps[0],
            "first": next((s for s in S[i:j + 1] if s["id"] not in skip and s["a"] not in gone), S[i])}


def check(job, folder, heard=None):
    f = folder / "picks.json"
    if not f.exists():
        raise m.Stop(f"No picks yet. Write {f} first. The format is in references/picking.md.")
    try:
        picks = json.loads(f.read_text(encoding="utf-8"))
        clips = picks["clips"]
    except (ValueError, KeyError, TypeError) as e:
        raise m.Stop(f"picks.json can't be read: {e}")
    info, words, mask, db, total, S = heard or hear(job, folder)
    fps = m.pick_fps(info["fps"])
    bad, note, used = [], [], []
    if not clips:
        bad.append("There are no clips in picks.json.")
    if len(clips) > MOST:
        bad.append(f"{len(clips)} clips. Ten is the most. Drop the weakest.")
    for n, c in enumerate(clips, 1):
        tag = f"Clip {n}"
        try:
            L = lay_out(c, words, mask, db, total, S, fps)
        except m.Stop as e:
            bad.append(f"{tag}: {e}.")
            continue
        c["_"] = L
        if not SHORT <= L["seconds"] <= LONG:
            bad.append(f"{tag}: {L['seconds']:.0f} seconds after cuts. It has to be {SHORT} to {LONG}.")
        for k, (i, j) in used:
            if L["i"] <= j and i <= L["j"]:
                bad.append(f"{tag}: overlaps clip {k}.")
        used.append((n, (L["i"], L["j"])))
        for s in (S[L["i"]], S[L["j"]]):
            if not s["whole"]:
                bad.append(f"{tag}: {s['id']} isn't a full sentence.")
        if L["i"] and not S[L["i"] - 1]["whole"]:
            bad.append(f"{tag}: {S[L['i']]['id']} starts in the middle of a sentence. Start at {S[L['i'] - 1]['id']}.")
        sc = c.get("scores", {})
        miss = [k for k in SCORES if sc.get(k) not in (0, 1, 2)]
        if miss:
            bad.append(f"{tag}: needs a 0, 1 or 2 for {', '.join(miss)}.")
        elif min(sc[k] for k in SCORES) == 0 or sum(sc[k] for k in SCORES) < 6:
            bad.append(f"{tag}: scored {sum(sc[k] for k in SCORES)} out of 8" + (" with a zero" if min(sc[k] for k in SCORES) == 0 else "") + ". Needs 6 and no zeros. Move it to passed_on.")
        for k in ("title", "post", "why"):
            if not str(c.get(k, "")).strip():
                bad.append(f"{tag}: no {k}.")
        said = " ".join(w["w"] for w in L["shown"])
        nums = lambda t: {NUM.get(x, x) for x in re.findall(r"\d+|[a-z]+", re.sub(r"(?<=\d),(?=\d)", "", t.lower())) if x.isdigit() or x in NUM}
        extra = {x for x in nums(str(c.get("title", "")) + " " + str(c.get("post", ""))) - nums(said) if x not in ("1", "0")}
        if extra:
            bad.append(f"{tag}: the title or post uses {', '.join(sorted(extra))}, which isn't said in the clip.")
        if "—" in str(c.get("title", "")) + str(c.get("post", "")):
            bad.append(f"{tag}: take the long dash out of the title or post.")
        if len(str(c.get("title", ""))) > 70:
            bad.append(f"{tag}: title is {len(c['title'])} letters. Keep it under 70.")
        first = L["first"]["text"]
        if m.norm(first.split()[0]) in LEAN:
            note.append(f'{tag}: opens with "{" ".join(first.split()[:6])}...". Be sure that works for someone who saw nothing before it.')
        if len(first.split()) > 22:
            note.append(f"{tag}: the first sentence is {len(first.split())} words. Shorter first lines hold people better.")
    m.say(f"{len(clips)} clips, {len(picks.get('passed_on', []))} passed on.")
    for n, c in enumerate(clips, 1):
        if "_" in c:
            L = c["_"]
            m.say(f"  {n}. {m.clock(L['from'])} to {m.clock(L['to'])}, {L['seconds']:.0f}s  {c.get('title', '')}\n     opens: {L['first']['text']}\n     ends:  {S[L['j']]['text']}")
    for x in note:
        m.say("  LOOK:", x)
    if bad:
        m.say("FIX THESE:")
        for x in bad:
            m.say("  -", x)
    else:
        m.say("CLEAN: lengths, sentence edges, overlaps, scores and numbers all check out.")
    return picks, not bad, (info, words, mask, db, total, S, fps)


NUM = m.NUM


def make(job, folder, only, shape, frame):
    picks, ok, (info, words, mask, db, total, S, fps) = check(job, folder)
    if not ok:
        return 1
    look = picks.get("look", {})
    shape, frame = shape or look.get("shape", "9:16"), frame or look.get("frame", "auto")
    if shape not in list(m.SHAPES) + ["same"]:
        raise m.Stop(f"Shape has to be one of {', '.join(m.SHAPES)}.")
    done_f = folder / "work" / "done.json"
    done = json.loads(done_f.read_text(encoding="utf-8")) if done_f.exists() else {}
    rows, t0 = [], time.time()
    for n, c in enumerate(picks["clips"], 1):
        L = c["_"]
        slug = re.sub(r"[^a-z0-9]+", "-", c["title"].lower().replace("'", "")).strip("-")[:48].strip("-") or "clip"
        name = f"{n:02d}-{slug}"
        mp4 = folder / f"{name}.mp4"
        fr = c.get("frame", frame)
        key = hashlib.sha1(json.dumps([L["start"], L["segs"], [w["w"] for w in L["shown"]], look, shape, fr, job]).encode()).hexdigest()
        old = done.get(name)
        if old and old["key"] == key and mp4.exists():
            r = old["r"]
        elif only and n not in only:
            continue
        else:
            m.say(f"Clip {n} of {len(picks['clips'])}: {c['title']}")
            for f in folder.glob(f"{n:02d}-*"):
                if f.suffix in (".mp4", ".srt", ".jpg"):
                    f.unlink()
            r1 = m.render(info, L["segs"], L["shown"], mp4, fps, shape, look, fr, start=L["start"], zoom=look.get("zoom", True))
            m.srt(L["shown"], r1["segs"], fps[0] / fps[1], folder / f"{name}.srt")
            r = m.check(mp4, [w["h"] for w in L["shown"]], job["lang"], job["names"], r1["size"], r1["seconds"])
            r["notes"] = r1["notes"]
            m.run(["-v", "error", "-y", "-ss", "0.6", "-i", mp4, "-frames:v", 1, "-vf", "scale=540:-2", "-q:v", 4, folder / f"{name}.jpg"])
            done[name] = {"key": key, "r": r}
            m.write_json(done_f, done)
            m.say(f"  {r['seconds']:.0f}s, {r['mb']} MB, {r['lufs']:.1f} LUFS, {r['match']:.0%} of words match" + (f". LISTEN: {' | '.join(r['maybe_lost'])}" if r["maybe_lost"] else "")
                  + (f". SAID BUT NOT CAPTIONED: {' | '.join(r['extra'])}" if r["extra"] else "") + (f". PROBLEM: {'; '.join(r['problems'])}" if r["problems"] else ""))
            for x in r["notes"]:
                m.say("  Note:", x)
        rows.append((n, c, name, r))
    page(folder, Path(job["video"]).name, total, rows, picks, S)
    names = {x[2] for x in rows}
    for f in folder.glob("[0-9][0-9]-*"):
        if f.suffix in (".mp4", ".srt", ".jpg") and f.stem not in names and not only:
            f.unlink()
    if rows:
        m.sheet_many([folder / f"{x[2]}.mp4" for x in rows], folder / "check.jpg")
    m.say(f"\nFINISHED: {len(rows)} clips in {folder} ({time.time() - t0:.0f}s)\nOpen {folder / 'review.html'} to watch them. Look at check.jpg before showing anyone.")
    return 1 if any(x[3]["problems"] for x in rows) else 0


def page(folder, video, total, rows, picks, S):
    e = lambda t: html.escape(str(t), quote=True)
    cards = []
    for n, c, name, r in rows:
        L = c["_"]
        sc = c["scores"]
        marks = "".join(f"<li><b>{sc[k]}</b> of 2 &nbsp;{e(v)}</li>" for k, v in SCORES.items())
        tall = r["height"] / r["width"]
        cards.append(f"""<article id="c{n}">
<video controls playsinline preload="none" poster="{e(name)}.jpg" src="{e(name)}.mp4" style="aspect-ratio:{r['width']}/{r['height']};max-width:{300 if tall > 1.2 else 420}px"></video>
<div><h2><span>{n}</span> {e(c['title'])}</h2>
<p class="meta">{r['seconds']:.0f} seconds, from {m.clock(L['from'])} to {m.clock(L['to'])} in the original. File: {e(name)}.mp4</p>
<h3>Opening line</h3><p class="open">{e(L['first']['text'])}</p>
<h3>Post caption</h3><p class="post" id="p{n}">{e(c['post'])}</p>
<button type="button" data-copy="p{n}">Copy caption</button>
<details><summary>Why this one: {sum(sc[k] for k in SCORES)} of 8</summary><p>{e(c['why'])}</p><ul>{marks}</ul></details></div></article>""")
    at = {}
    for x in S:
        at[x["id"] + "a"], at[x["id"] + "b"] = m.clock(x["s"]), m.clock(x["e"])
    gone = "".join(f"<li><b>{e(at.get(str(p.get('start')) + 'a', p.get('start', '')))} to {e(at.get(str(p.get('end')) + 'b', p.get('end', '')))}</b> {e(p.get('why', ''))}</li>" for p in picks.get("passed_on", []))
    count = len(rows)
    short = "" if count >= MOST else f" There {'was' if count == 1 else 'were'} {count} strong enough to post, so you get {count}."
    (folder / "review.html").write_text(f"""<!DOCTYPE html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>{count} clips from {e(video)}</title>
<style>*{{box-sizing:border-box}}body{{margin:0;background:#fff;color:#111;font:18px/1.5 system-ui,-apple-system,"Segoe UI",Roboto,sans-serif}}main{{max-width:960px;margin:0 auto;padding:40px 20px 60px}}
h1{{font-size:clamp(32px,6vw,52px);line-height:1.05;letter-spacing:-.02em;margin:0 0 12px}}header{{border-bottom:4px solid #d4181f;padding-bottom:24px}}article{{display:grid;grid-template-columns:minmax(0,300px) minmax(0,1fr);gap:32px;padding:40px 0;border-bottom:1px solid #ddd}}
video{{width:100%;background:#111;border-radius:10px;display:block}}h2{{font-size:28px;line-height:1.15;margin:0 0 6px}}h2 span{{color:#d4181f}}h3{{font-size:15px;margin:22px 0 2px;color:#666}}p{{margin:0 0 8px}}.meta{{color:#666;font-size:15px;overflow-wrap:anywhere}}.open{{font-size:21px;font-weight:600}}.post{{white-space:pre-wrap}}
button{{font:inherit;font-weight:600;min-height:44px;padding:8px 20px;border:0;border-radius:8px;background:#d4181f;color:#fff;cursor:pointer;margin-top:6px}}button:focus-visible,summary:focus-visible{{outline:3px solid #111;outline-offset:2px}}details{{margin-top:18px}}summary{{cursor:pointer;min-height:44px;padding:8px 0;font-weight:600}}ul{{padding-left:20px}}footer{{color:#666;font-size:15px;margin-top:40px}}
@media(max-width:700px){{article{{grid-template-columns:1fr}}video{{margin:0 auto}}}}</style></head><body><main>
<header><h1>{count} clips from {e(video)}</h1><p>The original is {m.clock(total)} long.{short} Nothing has been posted. Watch each one, copy the caption, post it yourself.</p></header>
{''.join(cards)}
{'<h2 style="margin-top:40px">Left out, and why</h2><ul>' + gone + '</ul>' if gone else ''}
<footer>Built with Claude by Clark Bros Media</footer></main>
<script>document.querySelectorAll("button[data-copy]").forEach(function(b){{b.onclick=function(){{var p=document.getElementById(b.dataset.copy),t=p.textContent;function ok(){{b.textContent="Copied";setTimeout(function(){{b.textContent="Copy caption"}},1500)}}
function old(){{var r=document.createRange();r.selectNodeContents(p);var s=getSelection();s.removeAllRanges();s.addRange(r);try{{document.execCommand("copy")&&ok()}}catch(x){{}}}}
if(navigator.clipboard&&isSecureContext)navigator.clipboard.writeText(t).then(ok,old);else old()}}}})</script></body></html>""", encoding="utf-8")


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="do", required=True)
    sub.add_parser("setup")
    r = sub.add_parser("read")
    r.add_argument("video")
    r.add_argument("--names", default="", help="names and odd words, so they're spelled right")
    r.add_argument("--lang", default="en")
    sub.add_parser("check").add_argument("folder")
    k = sub.add_parser("make")
    k.add_argument("folder")
    k.add_argument("--only", type=int, nargs="+", default=[])
    k.add_argument("--shape", choices=list(m.SHAPES) + ["same"])
    k.add_argument("--frame", choices=["auto", "center", "left", "right", "fit"])
    a = ap.parse_args()
    if a.do == "setup":
        return m.setup()
    m.ensure()
    if a.do == "read":
        return read(a)
    job, folder = load(a.folder)
    if a.do == "check":
        return 0 if check(job, folder)[1] else 1
    return make(job, folder, a.only, a.shape, a.frame)


if __name__ == "__main__":
    try:
        sys.exit(main())
    except m.Stop as e:
        print(e, file=sys.stderr)
        sys.exit(2)
    except KeyboardInterrupt:
        sys.exit("\nStopped. Run the same command to carry on.")
