#!/usr/bin/env python3
"""Raw talking footage in, finished captioned video out. Your original is never changed.

First time:   python3 edit.py setup
The job:      python3 edit.py go VIDEO [--shape 9:16] [--names "Dalton, Ray"]
See it:       python3 edit.py show FOLDER
Change it:    python3 edit.py change FOLDER [any of these, together or alone]
  --keep 3 P1           bring back a cut by its number
  --use-take 3          use that take and cut the later one
  --cut M1              cut something from the "you decide" list
  --cut-words "..."     cut these words (add @1:12 for the one near 1:12)
  --cut-time 12-14.5    cut this bit of the original
  --keep-time 30-41     keep this bit of the original even if nobody talks
  --fix "old=new"       fix a caption word everywhere
  --colour white --highlight yellow|none --size 1.1 --position auto|top|middle|bottom
  --shape 9:16|1:1|16:9|4:5|same   --frame auto|center|left|right|fit
  --pause 0.45          longest pause to leave alone, in seconds
  --no-captions  --captions  --upper  --no-upper  --no-zoom  --zoom  --denoise  --no-denoise  --undo
"""
import argparse, json, re, sys, time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import media as m

STYLE = ("colour", "highlight", "size", "position", "font")


def secs(t):
    try:
        v = 0.0
        for p in t.strip().split(":"):
            v = v * 60 + float(p)
        return v
    except ValueError:
        raise m.Stop(f"I can't read the time '{t}'. Use 12.5 or 1:12.")


def span(t):
    a, _, b = t.partition("-")
    if not b or secs(b) <= secs(a):
        raise m.Stop(f"'{t}' should be start-end, like 12-14.5.")
    return [secs(a), secs(b)]


def find_words(words, text):
    text, _, near = text.partition("@")
    want = [m.norm(x) for x in text.split() if m.norm(x)]
    W = [m.norm(w["w"]) for w in words]
    hits = [i for i in range(len(W) - len(want) + 1) if want and W[i:i + len(want)] == want]
    if not hits:
        raise m.Stop(f'I can\'t find "{text.strip()}" in the words. Run show to see them.')
    if near:
        hits = [min(hits, key=lambda i: abs(words[i]["s"] - secs(near)))]
    elif len(hits) > 1:
        raise m.Stop(f'"{text.strip()}" is said {len(hits)} times, at ' + ", ".join(m.clock(words[i]["s"]) for i in hits) + '. Add a time, like "' + text.strip() + f' @{m.clock(words[hits[0]]["s"])}".')
    return hits[0], hits[0] + len(want)


def plan(p, folder):
    """Everything is worked out again from the heard words plus the owner's choices, so any change can be undone."""
    info = m.probe(p["video"])
    words, mask, db, total = m.hear(info, folder / "work", p["lang"], p["names"])
    fps = m.pick_fps(info["fps"])
    rate = fps[0] / fps[1]
    cuts, maybe = m.find_takes(words)
    text = lambda a, b: " ".join(w["w"] for w in words[a:b])
    lst = []
    for k, c in enumerate(cuts, 1):
        lst.append(dict(c, id=str(k), at=words[c["from"]]["s"], text=text(c["from"], c["to"]), now="cut"))
    for k, c in enumerate(maybe, 1):
        lst.append(dict(c, id=f"M{k}", at=words[c["from"]]["s"], text=text(c["from"], c["to"]), now="kept"))
    edges = [0.0] + [x for w in words for x in (w["s"], w["e"])] + [total]
    for k, (a, b) in enumerate([(a, b) for a, b in zip(edges[::2], edges[1::2]) if b - a >= 2.5], 1):
        lst.append({"id": f"P{k}", "at": a, "end": b, "why": "nobody talking", "text": f"{b - a:.1f} seconds", "now": "cut"})
    by = {c["id"].lower(): c for c in lst}
    starts = [0] + [i for i in range(1, len(words)) if words[i]["s"] - words[i - 1]["e"] > 0.35 or re.search(r"[.?!,]$", words[i - 1]["w"])] + [len(words)]

    def real(c):
        """The take itself, without any "sorry, let me say that again" inside it."""
        out = []
        at = sorted({c["from"], c["to"]} | {s for s in starts if c["from"] < s < c["to"]})
        for a, b in zip(at, at[1:]):
            if not (b - a <= 8 and m.STRONG.search(" ".join(m.norm(w["w"]) for w in words[a:b]))):
                out += range(a, b)
        return out or list(range(c["from"], c["to"]))

    gone, hold, freed = set(), [tuple(x) for x in p["keep_time"]], set()
    for i in p["keep"] + p["cut"] + p["use"]:
        if i.lower() not in by:
            raise m.Stop(f"There's no number {i}. Run show to see the list.")
    for c in lst:
        kept = c["id"] in p["keep"] or c["id"] in p["use"]
        if "end" in c:
            if kept:
                c["now"] = "kept"
                hold.append((c["at"], c["end"]))
        elif c["now"] == "cut" and kept:
            c["now"] = "kept, you asked"
            freed |= set(real(c))
        elif c["now"] == "cut" or c["id"] in p["cut"]:
            c["now"] = "cut"
            gone |= set(range(c["from"], c["to"]))
        if c["id"] in p["use"] and "end" not in c:
            q = c["keeps"]
            e = min([s for s in starts if s > q], key=lambda s: abs(s - (q + len(real(c)))))
            gone |= set(range(q, e))
            c["now"] = f'kept instead of "{text(q, e)}"'
    for a, b in p["cut_words"]:
        gone |= set(range(a, b))
    for a, b in p["cut_time"]:
        gone |= {w["i"] for w in words if a <= (w["s"] + w["e"]) / 2 <= b}
    gone -= freed
    segs = m.segments(words, gone, mask, db, total, rate, pause=p["pause"], hold=hold)
    for a, b in p["cut_time"]:
        a, b = round(a * rate), round(b * rate)
        segs = [y for x in segs for y in ((x[0], min(x[1], a)), (max(x[0], b), x[1])) if y[1] - y[0] > 2]
    shown = [dict(w, h=w["w"]) for w in words if w["i"] not in gone]
    for old, new in p["fix"]:
        want = [m.norm(x) for x in old.split()]
        i, n = 0, 0
        while i <= len(shown) - len(want):
            if [m.norm(w["w"]) for w in shown[i:i + len(want)]] == want:
                tail = re.search(r"[.,?!;:]*$", shown[i + len(want) - 1]["w"]).group(0)
                new_w = new.split()
                if tail and new_w and not re.search(r"[.,?!]$", new_w[-1]):
                    new_w[-1] += tail
                if len(new_w) == len(want):
                    for w, x in zip(shown[i:], new_w):
                        w["w"] = x
                else:
                    first = dict(shown[i], w=" ".join(new_w), e=shown[i + len(want) - 1]["e"], h=" ".join(w["h"] for w in shown[i:i + len(want)]))
                    shown[i:i + len(want)] = [first]
                n += 1
                i += max(1, len(new_w) if len(new_w) == len(want) else 1)
            else:
                i += 1
        if not n:
            say_later.append(f'Couldn\'t find "{old}" to fix.')
    return info, words, gone, shown, lst, segs, fps, total


say_later = []


def listing(words, gone, lst, total, segs, rate):
    L = []
    new = sum(b - a for a, b in segs) / rate
    L.append(f"{m.clock(total)} of footage became {m.clock(new)}. {len(segs)} pieces.")
    a = [c for c in lst if c["id"].isdigit()]
    if a:
        L.append("\nCUT (to bring one back: --keep NUMBER)")
        for c in a:
            kept = " ".join(w["w"] for w in words[c["keeps"]:c["keeps"] + 9])
            L.append(f'  {c["id"]}. {m.clock(c["at"], 1)}  {c["why"]}: "{c["text"]}"' + ("" if c["why"] in ("um", "talking to the camera") else f'\n       kept: "{kept}..." at {m.clock(words[c["keeps"]]["s"], 1)}')
                     + ("" if c["now"] == "cut" else f"   [{c['now']}]"))
    b = [c for c in lst if c["id"].startswith("P")]
    if b:
        L.append("\nLONG QUIET PARTS (if you were showing something, bring it back with --keep)")
        L += [f'  {c["id"]}. {m.clock(c["at"], 1)}  {c["text"]}   [{c["now"]}]' for c in b]
    k = [c for c in lst if c["id"].startswith("M")]
    if k:
        L.append("\nYOU DECIDE (left in. To cut one: --cut NUMBER)")
        for c in k:
            kept = " ".join(w["w"] for w in words[c["keeps"]:c["keeps"] + 9])
            L.append(f'  {c["id"]}. {m.clock(c["at"], 1)}  "{c["text"]}"\n       then: "{kept}..."   [{c["now"]}]')
    L.append("\nEVERY WORD ([x ... x] was cut, * means the hearing was unsure, check the spelling)")
    line, on = "", False
    for i, w in enumerate(words):
        if i == 0 or w["s"] - words[i - 1]["e"] > 0.6 or m.ends(words[i - 1]["w"]):
            if line:
                L.append(line + (" x]" if on else ""))
            line, on = f"  {m.clock(w['s'], 1)} ", False
        if (i in gone) != on:
            line += " [x" if not on else " x]"
            on = not on
        line += " " + w["w"] + ("*" if w["p"] < 0.5 and i not in gone else "")
    L.append(line + (" x]" if on else ""))
    return "\n".join(L)


def make(p, folder):
    t0 = time.time()
    info, words, gone, shown, lst, segs, fps, total = plan(p, folder)
    rate = fps[0] / fps[1]
    (folder / "cuts.txt").write_text(listing(words, gone, lst, total, segs, rate) + "\n", encoding="utf-8")
    name = Path(p["video"]).stem
    out = folder / f"{name}-final.mp4"
    m.say(f"Making the video ({m.clock(sum(b - a for a, b in segs) / rate)} long)...")
    r = m.render(info, segs, shown, out, fps, p["shape"], p["style"], p["frame"], zoom=p["zoom"], denoise=p["denoise"])
    segs = r["segs"]
    m.srt(shown, segs, rate, folder / f"{name}-final.srt")
    m.say("Checking the finished file...")
    c = m.check(out, [w["h"] for w in shown], p["lang"], p["names"], r["size"], r["seconds"])
    joins, n = [], 0
    for a, b in segs:
        joins.append(n / rate + 0.15)
        n += b - a
    if len(joins) < 12:
        joins += [r["seconds"] * (i + 0.5) / 12 for i in range(12 - len(joins))]
    step = max(1, len(joins) / 18)
    m.sheet(out, sorted(joins[int(i * step)] for i in range(min(18, len(joins)))), folder / "check.jpg")
    m.write_json(folder / "edit.json", p)
    m.say(f"\nFINISHED: {out}\n  {c['width']}x{c['height']}, {m.clock(c['seconds'])}, {c['mb']} MB, {c['lufs']:.1f} LUFS, peak {c['peak']:.1f} dB")
    m.say(f"  Captions file: {name}-final.srt   Cut list: cuts.txt   Frames to look at: check.jpg")
    m.say(f"  Listened to the finished file: {c['match']:.0%} of the words match. Longest pause left: {c['longest_pause']}s. Took {time.time() - t0:.0f}s.")
    for x in r["notes"] + say_later:
        m.say("  Note:", x)
    if c["maybe_lost"]:
        m.say("  LISTEN HERE, these came back different: " + " | ".join(c["maybe_lost"]))
    if c["extra"]:
        m.say("  SAID BUT NOT IN THE CAPTIONS, may be a repeat I missed: " + " | ".join(c["extra"]) + "\n    Find it in the original and use --cut-time.")
    if c["problems"]:
        m.say("  PROBLEM: " + "; ".join(c["problems"]))
    unsure = sorted({w["w"].strip(".,?!") for w in shown if w["p"] < 0.5 and len(w["w"]) > 3 and w["w"] == w["h"]})
    if unsure:
        m.say("  Check the spelling of: " + ", ".join(unsure[:15]))
    m.say("\n" + (folder / "cuts.txt").read_text(encoding="utf-8").split("\nEVERY WORD")[0])
    return 1 if c["problems"] else 0


def load(folder):
    folder = Path(folder)
    if folder.is_file():
        folder = folder.parent
    f = folder / "edit.json"
    if not f.exists():
        raise m.Stop(f"No finished edit in {folder}. Run go first and use the folder it makes.")
    return json.loads(f.read_text(encoding="utf-8")), folder


def options(a, p):
    for k in STYLE:
        if getattr(a, k) is not None:
            p["style"][k] = str(Path(a.font).resolve()) if k == "font" else getattr(a, k)
    for k in ("shape", "frame", "pause"):
        if getattr(a, k) is not None:
            p[k] = getattr(a, k)
    for k, on, off in (("zoom", a.zoom, a.no_zoom), ("denoise", a.denoise, a.no_denoise)):
        p[k] = True if on else False if off else p[k]
    for k, on, off in (("on", a.captions, a.no_captions), ("upper", a.upper, a.no_upper)):
        if on or off:
            p["style"][k] = bool(on)
    m.hexa(p["style"].get("colour", "white"))
    if str(p["style"].get("highlight", "none")).lower() not in ("none", "off"):
        m.hexa(p["style"]["highlight"])


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="do", required=True)
    sub.add_parser("setup")
    look = argparse.ArgumentParser(add_help=False)
    look.add_argument("--shape", choices=list(m.SHAPES) + ["same"])
    look.add_argument("--frame", choices=["auto", "center", "left", "right", "fit"])
    look.add_argument("--pause", type=float)
    look.add_argument("--colour", "--color")
    look.add_argument("--highlight")
    look.add_argument("--size", type=float)
    look.add_argument("--position", choices=["auto", "top", "middle", "bottom"])
    look.add_argument("--font")
    for f in ("captions", "no-captions", "upper", "no-upper", "zoom", "no-zoom", "denoise", "no-denoise"):
        look.add_argument("--" + f, action="store_true")
    g = sub.add_parser("go", parents=[look])
    g.add_argument("video")
    g.add_argument("--names", default="", help="names and odd words, so they're spelled right")
    g.add_argument("--lang", default="en")
    c = sub.add_parser("change", parents=[look])
    c.add_argument("folder")
    for f in ("keep", "cut", "use-take"):
        c.add_argument("--" + f, nargs="+", default=[])
    for f in ("cut-words", "cut-time", "keep-time", "fix"):
        c.add_argument("--" + f, nargs="+", action="extend", default=[])
    c.add_argument("--undo", action="store_true")
    sub.add_parser("show").add_argument("folder")
    a = ap.parse_args()
    if a.do == "setup":
        return m.setup()
    m.ensure()
    if a.do == "go":
        info = m.probe(a.video)
        p = {"video": info["path"], "lang": a.lang, "names": a.names, "shape": "9:16", "frame": "auto", "pause": 0.45, "zoom": True, "denoise": False, "style": {},
             "keep": [], "cut": [], "use": [], "cut_words": [], "cut_time": [], "keep_time": [], "fix": []}
        options(a, p)
        folder = m.folder_for(a.video, "edit")
        m.say(f"{Path(a.video).name}: {m.clock(info['dur'])}, {info['w']}x{info['h']}, {info['fps']:g} fps, {info['codec']}" + (", HDR" if info["hdr"] else "") + (f", turned {info['rotation']}" if info["rotation"] else ""))
        m.say("Listening...")
        return make(p, folder)
    p, folder = load(a.folder)
    if not Path(p["video"]).exists():
        raise m.Stop(f"The original isn't at {p['video']} any more. Put it back there, or run go on it again.")
    if a.do == "show":
        info, words, gone, shown, lst, segs, fps, total = plan(p, folder)
        m.say(listing(words, gone, lst, total, segs, fps[0] / fps[1]))
        return 0
    before = folder / "work" / "before.json"
    if a.undo:
        if not before.exists():
            raise m.Stop("Nothing to undo.")
        return make(json.loads(before.read_text(encoding="utf-8")), folder)
    old = json.loads(json.dumps(p))
    options(a, p)
    words = m.hear(m.probe(p["video"]), folder / "work", p["lang"], p["names"])[0]
    up = lambda xs: [x.strip(",#").upper() for x in xs]
    for i in up(a.keep):
        p["cut"] = [x for x in p["cut"] if x != i]
        p["keep"] += [i] if i not in p["keep"] else []
    for i in up(a.cut):
        p["keep"], p["use"] = [x for x in p["keep"] if x != i], [x for x in p["use"] if x != i]
        p["cut"] += [i] if i not in p["cut"] else []
    p["use"] += [i for i in up(a.use_take) if i not in p["use"]]
    p["cut_words"] += [list(find_words(words, t)) for t in a.cut_words]
    p["cut_time"] += [span(t) for t in a.cut_time]
    p["keep_time"] += [span(t) for t in a.keep_time]
    for f in a.fix:
        o, eq, n = f.partition("=")
        if not eq or not o.strip() or not n.strip():
            raise m.Stop('A fix looks like --fix "dolton=Dalton". To remove a word, use --cut-words.')
        p["fix"].append([o.strip(), n.strip()])
    if p == old:
        raise m.Stop("No change given. Run with --help to see them.")
    code = make(p, folder)
    m.write_json(before, old)
    return code


if __name__ == "__main__":
    try:
        sys.exit(main())
    except m.Stop as e:
        print(e, file=sys.stderr)
        sys.exit(2)
    except KeyboardInterrupt:
        sys.exit("\nStopped. Run the same command to carry on.")
