#!/usr/bin/env python3
"""Shared video engine: find ffmpeg, hear the words, follow the face, draw captions, render, check.
Used by the main script in this folder. Nothing here changes the file you give it.
"""
import bisect, difflib, json, math, os, re, shutil, subprocess, sys, tempfile, time
from pathlib import Path

HERE = Path(__file__).resolve().parent
ASSETS = HERE.parent / "assets"
VENV = Path.home() / ".video-kit" / "venv"
NEEDS = {"faster_whisper": "faster-whisper", "PIL": "pillow", "numpy": "numpy", "onnxruntime": "onnxruntime",
         "imageio_ffmpeg": "imageio-ffmpeg"}
SHAPES = {"9:16": (1080, 1920), "1:1": (1080, 1080), "16:9": (1920, 1080), "4:5": (1080, 1350)}
COLOURS = {"white": "#FFFFFF", "yellow": "#FFE23D", "red": "#FF3B30", "green": "#3DFF7A", "blue": "#4DB5FF",
           "orange": "#FF9F1C", "pink": "#FF6FB5", "black": "#000000"}


class Stop(Exception):
    """A problem the person can fix. Printed as plain words, no traceback."""


def say(*a):
    print(*a, flush=True)


# ---------- setup ----------

def missing():
    import importlib.util as u
    return [p for m, p in NEEDS.items() if u.find_spec(m) is None and not (m == "imageio_ffmpeg" and shutil.which("ffmpeg"))]


def venv_python():
    p = VENV / ("Scripts/python.exe" if os.name == "nt" else "bin/python")
    return p if p.exists() else None


def ensure():
    """If packages are missing but setup was run before, carry on inside that setup."""
    for s in (sys.stdout, sys.stderr):
        try:
            s.reconfigure(encoding="utf-8", errors="replace")
        except Exception:
            pass
    if not missing():
        return
    vp = venv_python()
    if vp and Path(sys.prefix).resolve() != VENV.resolve():
        sys.exit(subprocess.call([str(vp)] + sys.argv))
    raise Stop("First time on this computer. Run this once, then try again:\n"
               f'  "{sys.executable}" "{sys.argv[0]}" setup\nMissing: ' + ", ".join(missing()))


def setup():
    if sys.version_info < (3, 9):
        raise Stop("This needs Python 3.9 or newer. Get it from python.org.")
    if missing():
        if Path(sys.prefix).resolve() == VENV.resolve():
            raise Stop("These would not install: " + ", ".join(missing()))
        say(f"Installing the tools into {VENV} (nothing else on the computer changes).")
        if not venv_python():
            subprocess.check_call([sys.executable, "-m", "venv", str(VENV)])
        subprocess.check_call([str(venv_python()), "-m", "pip", "install", "-q", "--upgrade", "pip"])
        subprocess.check_call([str(venv_python()), "-m", "pip", "install", "-q"] + list(NEEDS.values()))
        return subprocess.call([str(venv_python()), sys.argv[0], "setup"])
    say("ffmpeg:", ffmpeg())
    say("Getting the speech model ready. The first time is a download of about 500 MB.")
    model("en")
    say("Ready.")
    return 0


_FF = None


def ffmpeg():
    global _FF
    if not _FF:
        _FF = shutil.which("ffmpeg")
        if not _FF or os.environ.get("VIDEO_KIT_PIP_FFMPEG"):
            try:
                import imageio_ffmpeg
                _FF = imageio_ffmpeg.get_ffmpeg_exe()
            except Exception:
                if not _FF:
                    raise Stop("No ffmpeg found. Run the setup command once.")
    return _FF


def run(args):
    r = subprocess.run([ffmpeg(), "-hide_banner", "-nostdin"] + [str(a) for a in args], capture_output=True)
    err = r.stderr.decode("utf-8", "replace")
    if r.returncode:
        raise Stop("ffmpeg stopped with an error:\n" + "\n".join(err.strip().splitlines()[-6:]))
    return r.stdout, err


# ---------- look at the file ----------

def probe(path):
    path = Path(path)
    if not path.is_file():
        raise Stop(f"Can't find that file: {path}")
    r = subprocess.run([ffmpeg(), "-hide_banner", "-nostdin", "-i", str(path)], capture_output=True)
    t = r.stderr.decode("utf-8", "replace").split("At least one output")[0]
    d = re.search(r"Duration: (\d+):(\d+):([\d.]+)", t)
    vids = [l for l in t.splitlines() if re.search(r"Stream #.*: Video:", l) and "attached pic" not in l]
    if not d or not vids:
        raise Stop(f"{path.name} doesn't open as a video. If it plays on your phone, send the original file again. The copy may be broken.")
    v = vids[0]
    w, h = map(int, re.search(r"[ ,](\d{2,5})x(\d{2,5})[ ,]", v + " ").groups())
    sar = re.search(r"SAR (\d+):(\d+)", v)
    if sar and int(sar.group(1)) and int(sar.group(2)):
        w = int(round(w * int(sar.group(1)) / int(sar.group(2))))
    block = re.split(r"\n\s*Stream #", t.split(v, 1)[1])[0]
    rot = re.search(r"rotation of (-?[\d.]+)", block) or re.search(r"rotate\s*:\s*(-?\d+)", block)
    rot = round(float(rot.group(1))) if rot else 0
    if abs(rot) % 180 == 90:
        w, h = h, w
    f = re.search(r"([\d.]+)(k?) fps", v) or re.search(r"([\d.]+)(k?) tbr", v)
    fps = float(f.group(1)) * (1000 if f.group(2) else 1) if f else 30.0
    auds = re.findall(r"Stream #0:\d+.*?: Audio: (\w+)", t)
    good = [i for i, c in enumerate(auds) if c not in ("none", "unknown", "apac")]
    trc = "hlg" if "arib-std-b67" in v else "pq" if "smpte2084" in v else None
    pix = re.search(r"\b((?:yuv|gbr|nv|p0|rgb)\w+)", v.split("Video:")[1])
    return {"path": str(path.resolve()), "w": w, "h": h, "fps": fps, "rotation": rot,
            "codec": re.search(r"Video: (\w+)", v).group(1), "pix": pix.group(1) if pix else "", "hdr": trc,
            "audio": good[0] if good else None, "vstream": int(re.search(r"Stream #0:(\d+)", v).group(1)),
            "dur": int(d.group(1)) * 3600 + int(d.group(2)) * 60 + float(d.group(3))}


def pick_fps(src):
    """Phones record a drifting frame rate. Lock it to the nearest normal one, 30 or lower."""
    f = src
    while f > 33:
        f /= 2
    best = min([(24000, 1001), (24, 1), (25, 1), (30000, 1001), (30, 1)], key=lambda r: abs(r[0] / r[1] - f))
    return best if abs(best[0] / best[1] - f) < 1.5 else (30, 1)


def audio(info, start=0.0, dur=None, sr=16000, ch=1):
    """Sound as a numpy array, lined up so sample 0 is picture time `start`."""
    import numpy as np
    if info["audio"] is None:
        raise Stop("This video has no sound I can read, so there are no words to cut or caption.")
    a = ["-v", "error"] + (["-ss", f"{start:.4f}"] if start else []) + (["-t", f"{dur:.4f}"] if dur else [])
    a += ["-i", info["path"], "-map", f"0:a:{info['audio']}", "-vn", "-af", f"aresample={sr}:async=1:first_pts=0",
          "-ac", ch, "-f", "s16le", "-"]
    out, _ = run(a)
    return np.frombuffer(out, dtype=np.int16).reshape(-1, ch)


# ---------- hear the words ----------

_M = {}


def model(lang):
    name = "small.en" if lang == "en" else "small"
    if name not in _M:
        os.environ.setdefault("HF_HUB_DISABLE_PROGRESS_BARS", "1")
        os.environ.setdefault("HF_HUB_DISABLE_SYMLINKS_WARNING", "1")
        from faster_whisper import WhisperModel
        kw = dict(device="cpu", compute_type="int8", cpu_threads=os.cpu_count() or 4)
        try:
            try:
                _M[name] = WhisperModel(name, local_files_only=True, **kw)
            except Exception:
                _M[name] = WhisperModel(name, **kw)
        except Exception as e:
            raise Stop("Couldn't get the speech model. It downloads once from huggingface.co (about 500 MB), so check "
                       f"the internet connection or ask whoever runs your network to allow it.\n({str(e)[:200]})")
    return _M[name]


def loud_db(pcm, hop=160):
    """Loudness every 10 ms."""
    import numpy as np
    x = pcm.astype(np.float32).reshape(-1) / 32768
    n = len(x) // hop
    if not n:
        return np.zeros(0)
    return 10 * np.log10((x[:n * hop].reshape(n, hop) ** 2).mean(1) + 1e-10)


def voice(pcm):
    """Where someone is making sound with their voice, as a True/False every 10 ms."""
    import numpy as np
    from faster_whisper.vad import VadOptions, get_speech_timestamps
    db = loud_db(pcm)
    x = pcm.astype(np.float32).reshape(-1) / 32768
    peak = float(np.percentile(np.abs(x), 99.9)) if len(x) else 0
    if 0 < peak < 0.3:
        x = np.clip(x * (0.3 / peak), -1, 1)
    mask = np.zeros(len(db), bool)
    for s in get_speech_timestamps(x, VadOptions(threshold=0.35, min_silence_duration_ms=100, speech_pad_ms=60, min_speech_duration_ms=60)):
        mask[s["start"] // 160: s["end"] // 160 + 1] = True
    if mask.any():
        talk = np.percentile(db[mask], 80)
        quiet = np.percentile(db, 5)
        # Quiet end sounds (s, t, f) sit 25 to 30 dB under the voice. Stay above the room noise.
        mask &= db > min(max(talk - 32, quiet + 5), talk - 14)
    return mask


def spans(mask, join=6, least=3):
    out, i, n = [], 0, len(mask)
    while i < n:
        if mask[i]:
            j = i
            while j < n and mask[j]:
                j += 1
            if out and i - out[-1][1] <= join:
                out[-1][1] = j
            else:
                out.append([i, j])
            i = j
        else:
            i += 1
    return [(a / 100, b / 100) for a, b in out if b - a >= least]


def whisper(pcm, lang="en", names="", at=0.0, prompt=None):
    import numpy as np
    x = pcm.astype(np.float32).reshape(-1) / 32768
    kw = dict(language=lang, beam_size=3, word_timestamps=True, condition_on_previous_text=False, vad_filter=False,
              temperature=[0.0, 0.4], hotwords=names or None, initial_prompt=prompt)
    segs, _ = model(lang).transcribe(x, **kw)
    out = []
    for s in segs:
        if s.no_speech_prob > 0.8 and s.avg_logprob < -1:
            continue
        for w in s.words or []:
            t = w.word.strip()
            if not re.search(r"\w", t):
                if out and t:
                    out[-1]["w"] += t
                continue
            if out and not w.word.startswith(" ") and re.match(r"[-'%.,\d]", t):
                out[-1]["w"] += t
                out[-1]["e"] = round(at + float(w.end), 3)
                continue
            out.append({"w": t, "s": round(at + float(w.start), 3), "e": round(at + float(w.end), 3), "p": round(float(w.probability), 2)})
    return out


STOPS = "Okay. Here is the first point. Why does it matter? Because it works, and it's simple."


def listen(pcm, mask, lang="en", names="", lo=0.0, hi=None, depth=0):
    """Hear the sound in short pieces that start and end on a pause. Long windows are where speech models skip
    lines or loop on one line, so each piece is checked and split in two if it looks wrong."""
    hi = len(pcm) / 16000 if hi is None else hi
    sp = [(a, b) for a, b in spans(mask, join=12) if b > lo and a < hi]
    if not sp:
        return []
    most, least = (26, 9) if not depth else ((hi - lo) / 1.6, 1.5)
    cuts, at = [], max(lo, sp[0][0] - 0.3)
    while True:
        rest = [(b1, a2) for (_, b1), (a2, _) in zip(sp, sp[1:]) if at + least < (b1 + a2) / 2 < at + most]
        if sp[-1][1] + 0.3 - at <= most or not rest:
            if sp[-1][1] + 0.3 - at > most:  # no pause at all: cut at the most and carry on
                cuts.append((at, at + most))
                at += most
                continue
            cuts.append((at, min(hi, sp[-1][1] + 0.3)))
            break
        # The longest pause wins, with a nudge toward fuller pieces.
        b1, a2 = max(rest, key=lambda g: min(g[1] - g[0], 1.5) + 0.02 * (g[0] - at))
        cuts.append((at, min((b1 + a2) / 2, b1 + 0.4)))
        at = max((b1 + a2) / 2, a2 - 0.3)
    out = []
    for a, b in cuts:
        ws = whisper(pcm[int(a * 16000):int(b * 16000)], lang, names, at=a)
        heard = sum(min(y, b) - max(x, a) for x, y in sp if y > a and x < b)
        t = [norm(w["w"]) for w in ws]
        loop = any(t[i:i + k] == t[i + k:i + 2 * k] == t[i + 2 * k:i + 3 * k] for k in range(2, 12) for i in range(len(t) - 3 * k + 1))
        rush = len(ws) > 6.5 * heard + 4 or sum(1 for w in ws if w["e"] - w["s"] < 0.05) > max(3, len(ws) * 0.15)
        thin = heard > 4 and len(ws) < 1.1 * heard
        if (loop or rush or thin) and depth < 2 and b - a > 4:
            again = listen(pcm, mask, lang, names, a, b, depth + 1)
            ws = again if again or loop or rush else ws
        elif lang == "en" and run_on(ws) > 22:
            # It came back as one long run with no full stops. Show it what full stops look like and ask again.
            tries = [lambda: whisper(pcm[int(a * 16000):int(b * 16000)], lang, names, at=a, prompt=STOPS)]
            if not depth:
                tries.append(lambda: listen(pcm, mask, lang, names, a, b, 1))
            for t in tries:
                again = t()
                if run_on(again) < run_on(ws) and abs(len(again) - len(ws)) <= max(2, len(ws) * 0.12):
                    ws = again
                if run_on(ws) <= 22:
                    break
        if out and ws and norm(out[-1]["w"]) == norm(ws[0]["w"]) and ws[0]["s"] - out[-1]["s"] < 0.5:
            out.pop()  # the same word caught at both sides of the split
        out += ws
    return out


def run_on(ws):
    """Most words in a row without a full stop."""
    best = now = 0
    for w in ws:
        now = 0 if ends(w["w"]) else now + 1
        best = max(best, now)
    return best


def tidy(words, mask):
    """Whisper's word times can be a little off. Pull each edge to where the sound really is."""
    out, n = [], len(mask)
    for k, w in enumerate(words):
        a, b = max(0, int(w["s"] * 100)), max(int(w["e"] * 100), int(w["s"] * 100) + 5)
        sp = spans(mask[a:min(n, b)], join=8)
        if sp:
            # A word stretched over a pause belongs to the bigger piece of sound.
            x, y = max(sp, key=lambda p: p[1] - p[0])
            w = dict(w, s=round(a / 100 + x, 3), e=round(a / 100 + y, 3))
        elif mask[b:b + 70].any():
            # Put down in silence, just ahead of the sound it belongs to. Left alone, the caption shows too early.
            on = (b + int(mask[b:b + 70].argmax())) / 100
            room = words[k + 1]["e"] - on if k + 1 < len(words) else 0.3
            if room > 0.1:
                w = dict(w, s=round(on, 3), e=round(on + min(0.16, room * 0.35), 3))
        out.append(w)
    for a, b in zip(out, out[1:]):
        if b["s"] < a["e"]:
            a["e"] = max(a["s"] + 0.04, b["s"])
            b["s"] = max(b["s"], a["e"])
            b["e"] = max(b["e"], b["s"] + 0.04)
    return out


def second_listen(pcm, words, mask, lang, names):
    """Speech models quietly skip repeated takes and ums. Find voice with no words on it and listen again."""
    import numpy as np
    covered = np.zeros(len(mask), bool)
    for w in tidy(words, mask):
        covered[max(0, int(w["s"] * 100) - 15):int(w["e"] * 100) + 15] = True
    holes = [(a, b) for a, b in spans(mask & ~covered, join=25) if b - a >= 0.3][:40]
    found = []
    for a, b in holes:
        lo, hi = max(0, a - 0.15), b + 0.15
        for w in whisper(pcm[int(lo * 16000):int(hi * 16000)], lang, names, at=lo):
            mid = (w["s"] + w["e"]) / 2
            echo = any(norm(x["w"]) == norm(w["w"]) and abs(x["s"] - w["s"]) < 0.8 for x in words)
            if a - 0.1 <= mid <= b + 0.1 and w["p"] > 0.3 and not echo:
                found.append(w)
    return unstretch(pcm, tidy(sorted(words + found, key=lambda w: w["s"]), mask), mask, lang, names)


def unstretch(pcm, words, mask, lang, names):
    """One short word that lasts over a second usually means the model jumped over a repeated line.
    Go back to the pause before it and hear that part again on its own."""
    k = 0
    while k < len(words):
        w = words[k]
        a, b = int(w["s"] * 100), int(w["e"] * 100)
        if float(mask[a:b].sum()) / 100 > 0.6 + 0.07 * len(w["w"]):
            lo = max(0, a - 130)
            quiet = [(x + lo / 100, y + lo / 100) for x, y in spans(~mask[lo:b], join=0, least=5)]
            at = max(quiet, key=lambda g: g[1] - g[0])[1] if quiet else w["s"]
            i = next(n for n, x in enumerate(words) if x["e"] > at + 0.02)
            j = k + 1
            while j < len(words) and words[j]["e"] - at < 14 and words[j]["s"] - words[j - 1]["e"] < 0.8 and not ends(words[j - 1]["w"]):
                j += 1
            lo2 = max(0, at - 0.1)
            new = whisper(pcm[int(lo2 * 16000):int((words[j - 1]["e"] + 0.25) * 16000)], lang, names, at=lo2)
            if len(new) > j - i and sum(x["p"] for x in new) / len(new) > 0.6:
                words = words[:i] + tidy(new, mask) + words[j:]
                k = i + len(new)
                continue
        k += 1
    return words


def relisten(pcm, words, lang, names, most=15):
    """When a word was a guess, hear that sentence again on its own and keep whichever hearing is surer."""
    out, i, done = [], 0, 0
    while i < len(words):
        j = i + 1
        while j < len(words) and words[j]["s"] - words[j - 1]["e"] < 0.35 and not ends(words[j - 1]["w"]):
            j += 1
        bit = words[i:j]
        if done < most and any(w["p"] < 0.2 and len(norm(w["w"])) > 3 for w in bit):
            done += 1
            lo = max(0, bit[0]["s"] - 0.15, words[i - 1]["e"] if i else 0)
            hi = min(bit[-1]["e"] + 0.2, words[j]["s"] if j < len(words) else 1e9)
            new = whisper(pcm[int(lo * 16000):int(hi * 16000)], lang, names, at=lo)
            if new and abs(len(new) - len(bit)) <= max(2, len(bit) * 0.3) and min(w["p"] for w in new) > min(w["p"] for w in bit) + 0.1:
                bit = new
        out += bit
        i = j
    return out


def hear(info, cache, lang="en", names="", chunk=300):
    """Words with times. Works in 5 minute pieces and saves each one, so a stopped job picks up where it left off."""
    import numpy as np
    cache = Path(cache)
    cache.mkdir(parents=True, exist_ok=True)
    st = os.stat(info["path"])
    key = {"size": st.st_size, "mtime": int(st.st_mtime), "lang": lang, "names": names, "chunk": chunk, "v": 11}
    kf = cache / "key.json"
    if not kf.exists() or json.loads(kf.read_text(encoding="utf-8")) != key:
        for f in cache.glob("part-*.json"):
            f.unlink()
        kf.write_text(json.dumps(key), encoding="utf-8")
    pcm = audio(info)
    total = len(pcm) / 16000
    db = loud_db(pcm)
    if not len(db) or db.max() < -60:
        raise Stop("The sound in this video is silent. Check the mic was on, or send the version with sound.")
    edges, t = [0.0], 0.0
    while total - t > chunk * 1.25:
        lo, hi = int((t + chunk * 0.93) * 100), int((t + chunk * 1.07) * 100)
        win = np.convolve(db[lo:hi], np.ones(40) / 40, "same")
        t = (lo + 20 + int(win[20:-20].argmin())) / 100
        edges.append(t)
    edges.append(total)
    words, mask = [], np.zeros(len(db), bool)
    for i, (a, b) in enumerate(zip(edges, edges[1:])):
        f = cache / f"part-{i:03d}.json"
        part = pcm[int(a * 16000):int(b * 16000)]
        m, o = voice(part), int(round(a * 100))
        m = m[:len(mask) - o]
        mask[o:o + len(m)] = m
        if f.exists():
            words += json.loads(f.read_text(encoding="utf-8"))
            continue
        t0 = time.time()
        ws = second_listen(part, listen(part, m, lang, names), m, lang, names)
        ws = relisten(part, tidy(ws, m), lang, names)
        ws = [dict(w, s=round(w["s"] + a, 3), e=round(w["e"] + a, 3)) for w in ws]
        write_json(f, ws)
        words += ws
        say(f"  heard {clock(b)} of {clock(total)} ({time.time() - t0:.0f}s)")
    if not words:
        raise Stop("I can't hear any words in this video, so there's nothing to cut around or caption.")
    words = tidy(words, mask)
    for i, w in enumerate(words):
        w["i"] = i
    return words, mask, db, total


# ---------- decide the cuts ----------

FILL = {"um", "uh", "umm", "uhh", "uhm", "erm", "er", "mmm", "hmm", "ah"}
STUTTER = {"i", "the", "a", "and", "we", "to", "it", "is", "so", "but", "you", "of", "in", "my", "if", "for", "it's", "i'm", "this", "they", "what", "when"}
STRONG = re.compile(r"\b(let me (start|do|try|say|redo|take) (that |this |it )?(over|again|from the top)|start(ing)? over|scratch that|take (two|three|four|2|3|4)|"
                    r"let me (restart|redo)|cut that|from the top|messed (that|it) up|one more time|do it again|try (that|it) again|say that again|sorry( about that)?)\b")
ABBR = {"mr.", "mrs.", "ms.", "dr.", "st.", "vs.", "etc.", "e.g.", "i.e.", "no.", "jr.", "sr.", "a.m.", "p.m."}


def norm(w):
    return re.sub(r"[^\w']", "", w.lower().replace("\u2019", "'"))


def ends(w):
    return bool(re.search(r"[.?!]['\")\]]*$", w)) and not w.endswith("...") and w.lower() not in ABBR


def alike(a, b):
    return difflib.SequenceMatcher(None, [norm(x) for x in a], [norm(x) for x in b], autojunk=False).ratio()


def same(x, y):
    x, y = norm(x), norm(y)
    return x == y or (min(len(x), len(y)) >= 3 and (x.startswith(y) or y.startswith(x))) or (min(len(x), len(y)) > 3 and difflib.SequenceMatcher(None, x, y).ratio() > 0.8)


def find_takes(words):
    """Looks again after each round of cuts, because a dropped half-try can hide a repeat on either side of it."""
    left, sure, maybe = list(range(len(words))), [], []
    for _ in range(4):
        new, maybe = _find_takes([words[i] for i in left])
        real = [dict(c, **{"from": left[c["from"]], "to": left[c["to"] - 1] + 1, "keeps": left[min(c["keeps"], len(left) - 1)]}) for c in new]
        maybe = [dict(c, **{"from": left[c["from"]], "to": left[c["to"] - 1] + 1, "keeps": left[c["keeps"]]}) for c in maybe]
        if not new:
            break
        sure += real
        gone = {left[i] for c in new for i in range(c["from"], c["to"])}
        left = [i for i in left if i not in gone]
    return sorted(sure, key=lambda c: c["from"]), maybe


def _find_takes(words, pause=0.35, reach=45):
    """Returns (sure, maybe). Each item: from, to (word numbers, `to` is not included), why, keeps (where the kept take starts)."""
    W = [w["w"] for w in words]
    n = len(W)
    if not n:
        return [], []
    starts = [0] + [i for i in range(1, n) if words[i]["s"] - words[i - 1]["e"] >= pause or re.search(r"[.?!,\-\u2026]['\")]*$", W[i - 1])] + [n]

    def gap(i):
        return 9 if i in (0, n) else words[i]["s"] - words[i - 1]["e"]

    sure, maybe, at, dead = [], [], 0, [False] * n
    while at < len(starts) - 1:
        p, hit = starts[at], None
        for q in ([] if dead[p] else starts[at + 1:-1]):
            if words[q]["s"] - words[p]["s"] > reach:
                break
            flat = " ".join(norm(x) for x in W[p:q])
            body, marked = STRONG.sub("", flat).split(), bool(STRONG.search(flat))
            if len(body) < 2:
                continue
            m = 0
            while m < len(body) and q + m < n and same(body[m], W[q + m]):
                m += 1
            stop = next(s for s in starts if s > q and (s == n or gap(s) >= pause or ends(W[s - 1])))
            if m >= stop - q and m < len(body) and not ends(W[stop - 1]):
                continue  # the later try is the one that got dropped, so it can't replace this one
            unfinished = not ends(W[q - 1])
            r = alike(body, W[q:q + len(body)])
            if m < min(3, len(body)) and not (m and r >= 0.75):
                continue
            if m == len(body) and (len(body) >= 3 or (unfinished and gap(q) > 0.2)):
                hit = (q, "false start" if unfinished else "said it again", True)
            elif unfinished and len(body) >= 4 and m >= len(body) - 1 and gap(q) > 0.15:
                hit = (q, "false start", True)
            elif marked and (m >= 3 or r >= 0.6):
                hit = (q, "started over", True)
            elif r >= (0.9 if len(body) < 10 else 0.8):
                hit = (q, "said it again", True)
            elif not hit and r >= 0.5:
                hit = (q, "might be a second try", False)
            if hit and hit[2]:
                break
        if hit:
            q, why, ok = hit
            # Two finished sentences that only match because one word was a guess: let a person decide.
            if ok and why == "said it again" and q - p < 10 and any(w["p"] < 0.3 for w in words[p:q] + words[q:q + q - p]):
                why, ok = "might be a second try", False
            (sure if ok else maybe).append({"from": p, "to": q, "why": why, "keeps": q})
            if ok:
                dead[p:q] = [True] * (q - p)
                at = starts.index(q)
                continue
        at += 1
    # A later try that was left unfinished: keep the earlier full one.
    for a, b in zip(starts, starts[1:]):
        if dead[a] or b - a < 3 or ends(W[b - 1]) or gap(b) < pause:
            continue
        for p in [s for s in starts if s < a and not dead[s] and words[a]["s"] - words[s]["s"] < reach]:
            if all(p + k < a and same(W[a + k], W[p + k]) for k in range(b - a)):
                sure.append({"from": a, "to": b, "why": "unfinished repeat", "keeps": p})
                dead[a:b] = [True] * (b - a)
                break
    # The same few words twice in a row inside a sentence, and stutters.
    i = 0
    while i < n:
        for k in range(min(10, (n - i) // 2), 0, -1):
            x, y = [norm(v) for v in W[i:i + k]], [norm(v) for v in W[i + k:i + 2 * k]]
            if x == y and not any(dead[i:i + 2 * k]) and (k >= 2 or x[0] in STUTTER) and not (k < 3 and ends(W[i + k - 1])):
                sure.append({"from": i, "to": i + k, "why": "repeated words", "keeps": i + k})
                dead[i:i + k] = [True] * k
                break
        i += 1
    for i in range(n):
        if not dead[i] and norm(W[i]) in FILL:
            sure.append({"from": i, "to": i + 1, "why": "um", "keeps": min(i + 1, n - 1)})
            dead[i] = True
    # "Let me start over" on its own.
    for a, b in zip(starts, starts[1:]):
        t = " ".join(norm(x) for x in W[a:b])
        hit = STRONG.search(t)
        if hit and not dead[a]:
            whole = len(hit.group(0).split()) >= (b - a) * 0.6
            (sure if whole and t not in ("one more time", "sorry") else maybe).append({"from": a, "to": b, "why": "talking to the camera", "keeps": min(b, n - 1)})
            if whole and t not in ("one more time", "sorry"):
                dead[a:b] = [True] * (b - a)
    sure.sort(key=lambda c: c["from"])
    return sure, [m for m in maybe if not dead[m["from"]]]


def segments(words, gone, mask, db, total, fps, pause=0.45, head=0.09, tail=0.16, hold=()):
    """The parts to keep, as frame numbers [start, end). Never cuts through a kept word."""
    N = len(mask)
    keep = [w for w in words if w["i"] not in gone]
    if not keep:
        raise Stop("Every word is cut. Bring something back with --keep.")

    def sound_end(t, limit):
        i, quiet = int(t * 100), 0
        stop = min(N, int(limit * 100), i + 45)
        while i < stop and quiet < 5:
            quiet = 0 if mask[i] else quiet + 1
            i += 1
        return max(t, (i - quiet) / 100)

    def sound_start(t, limit):
        i, quiet = min(N, int(t * 100)), 0
        stop = max(0, int(limit * 100), i - 25)
        while i > stop and quiet < 4:
            quiet = 0 if mask[i - 1] else quiet + 1
            i -= 1
        return min(t, (i + quiet) / 100)

    def low(a, b):
        a, b = max(0, int(a * 100)), min(N, int(b * 100) + 1)
        return (a + int(db[a:b].argmin())) / 100 if b > a else a / 100

    base, out, cur, prev = words[0]["i"], [], None, None
    for w in keep:
        j = w["i"] - base
        before = words[j - 1] if j else None
        after = words[j + 1] if j + 1 < len(words) else None
        joined = prev is not None and prev["i"] == w["i"] - 1
        b_end, a_start = before["e"] if before else 0, after["s"] if after else total
        s = sound_start(w["s"], b_end)
        if before and not joined and s - b_end < 0.06:
            s = low(b_end - 0.03, w["s"] + 0.02)
        else:
            s = max(s - head, (b_end + s) / 2 if before else 0, 0)
        e = sound_end(w["e"], a_start)
        if after and after["i"] in gone and a_start - e < 0.06:
            e = low(w["e"] - 0.02, a_start + 0.03)
        else:
            e = min(e + tail, (e + a_start) / 2 if after else total, total)
        if cur and ((joined and w["s"] - prev["e"] < pause) or s <= cur[1]):
            cur[1] = max(cur[1], e)
        else:
            cur = [s, e]
            out.append(cur)
        prev = w
    out = sorted(out + [[max(0, a), min(total, b)] for a, b in hold])
    fr = []
    for a, b in out:
        a, b = max(0, math.floor(a * fps)), math.ceil(b * fps)
        if fr and a <= fr[-1][1] + 1:
            fr[-1][1] = max(fr[-1][1], b)
        else:
            fr.append([a, b])
    return [tuple(x) for x in fr]


def to_out(t, segs, fps):
    """Time in the original to time in the finished video."""
    f, done = t * fps, 0
    for a, b in segs:
        if f < a:
            return done / fps
        if f <= b:
            return (done + f - a) / fps
        done += b - a
    return done / fps


# ---------- follow the face ----------

def faces(info, start, dur, rate=3):
    """Face boxes a few times a second, plus the exact time of every camera change."""
    import numpy as np
    import onnxruntime as ort
    k = 640 / max(info["w"], info["h"])
    w, h = int(info["w"] * k) // 2 * 2, int(info["h"] * k) // 2 * 2
    o = ort.SessionOptions()
    o.log_severity_level = 3
    net = ort.InferenceSession(str(ASSETS / "face_detection_yunet_2023mar.onnx"), o, providers=["CPUExecutionProvider"])
    names = [x.name for x in net.get_outputs()]
    log = tempfile.TemporaryFile()
    cmd = [ffmpeg(), "-hide_banner", "-nostdin", "-loglevel", "info", "-ss", f"{start:.4f}", "-t", f"{dur:.4f}", "-i", info["path"], "-filter_complex",
           f"[0:{info['vstream']}]split[a][b];[a]fps={rate}:start_time=0,scale={w}:{h},format=bgr24[o];[b]scale=320:-2,select='gt(scene,0.35)',showinfo[s]",
           "-map", "[o]", "-f", "rawvideo", "-", "-map", "[s]", "-f", "null", "-"]
    p = subprocess.Popen(cmd, stdout=subprocess.PIPE, stderr=log)
    out, i, pad = [], 0, np.zeros((640, 640, 3), np.uint8)
    while True:
        buf = p.stdout.read(w * h * 3)
        if len(buf) < w * h * 3:
            break
        pad[:h, :w] = np.frombuffer(buf, np.uint8).reshape(h, w, 3)
        res = dict(zip(names, net.run(None, {"input": pad.transpose(2, 0, 1)[None].astype(np.float32)})))
        boxes = []
        for s in (8, 16, 32):
            g = 640 // s
            sc = np.sqrt(np.clip(res[f"cls_{s}"][0, :, 0], 0, 1) * np.clip(res[f"obj_{s}"][0, :, 0], 0, 1))
            for j in np.where(sc > 0.7)[0]:
                dx, dy, dw, dh = res[f"bbox_{s}"][0, j]
                boxes.append((float(sc[j]), (j % g + dx) * s / w, (j // g + dy) * s / h, math.exp(dw) * s / w, math.exp(dh) * s / h))
        boxes.sort(reverse=True)
        keep = []
        for b in boxes:
            if all(abs(b[1] - c[1]) > (b[3] + c[3]) / 3 or abs(b[2] - c[2]) > (b[4] + c[4]) / 3 for c in keep):
                keep.append(b)
        out.append((i / rate, [tuple(round(float(v), 4) for v in b[1:]) for b in keep[:6]]))
        i += 1
    p.wait()
    log.seek(0)
    cuts = [float(x) for x in re.findall(r"pts_time:([\d.]+)", log.read().decode("utf-8", "replace"))]
    log.close()
    return out, cuts


def camera(info, segs, fps, size, sample, scene, frame="auto"):
    """Where the crop sits on every finished frame: scaled size, [(frame, (x, y))], show-all ranges, chin height."""
    import numpy as np
    W, H = size
    k = max(W / info["w"], H / info["h"])
    sw, sh = max(W, int(round(info["w"] * k / 2)) * 2), max(H, int(round(info["h"] * k / 2)) * 2)
    spare = max(sw / W, sh / H)
    total = sum(b - a for a, b in segs)
    even = lambda p: (int(p[0] / 2) * 2, int(p[1] / 2) * 2)
    home = even(((sw - W) * {"left": 0.0, "right": 1.0}.get(frame, 0.5), (sh - H) * 0.35))
    if frame == "fit":
        return (sw, sh), [(0, home)], [(0, total)], None
    if frame != "auto" or not sample:
        return (sw, sh), [(0, home)], [], None
    edges, shots = [0.0] + sorted(scene) + [1e9], []
    for a, b in zip(edges, edges[1:]):
        got, seen, last, two = [(t, f) for t, f in sample if a <= t < b], [], None, 0
        for t, f in got:
            if not f:
                continue
            big = max(x[2] * x[3] for x in f)
            c = [x for x in f if x[2] * x[3] > big * 0.45]
            if (max(x[0] for x in c) - min(x[0] for x in c)) * sw > W * 0.75:
                two += 1
            last = min(c, key=lambda x: abs(x[0] - last[0]) + abs(x[1] - last[1])) if last else max(c, key=lambda x: x[2] * x[3])
            seen.append((t, last))
        wide = spare > 1.15 and got and (len(seen) < 0.2 * len(got) or two > 0.5 * len(got))
        shots.append((seen, wide))
    path, fit, chins, n, cam, was, panning = [], [], [], 0, home, None, False
    for a, b in segs:
        for f in range(a, b):
            t = f / fps
            si = min(bisect.bisect_right(edges, t + 1e-4) - 1, len(shots) - 1)
            seen, wide = shots[si]
            if wide:
                if fit and fit[-1][1] == n:
                    fit[-1][1] = n + 1
                else:
                    fit.append([n, n + 1])
            elif seen:
                j = bisect.bisect_left(seen, (t,))
                near = seen[max(0, j - 2):j + 3]
                cx, cy = (float(np.median([x[1][q] for x in near])) for q in (0, 1))
                want = (min(max(cx * sw - W / 2, 0), sw - W), min(max(cy * sh - H * 0.40, 0), sh - H))
                off = max(abs(want[0] - cam[0]) / W, abs(want[1] - cam[1]) / H)
                if si != was or (f == a and off > 0.05):
                    cam, panning = want, False
                elif off > 0.10:
                    panning = True
                if panning:
                    cam = (cam[0] + (want[0] - cam[0]) * 0.10, cam[1] + (want[1] - cam[1]) * 0.10)
                    panning = off > 0.015
                if n % 15 == 0:
                    chins.append((cy + near[0][1][3] / 2) * sh - cam[1])
            was = si
            xy = even(cam)
            if not path or path[-1][1] != xy:
                path.append((n, xy))
            n += 1
    return (sw, sh), path, [tuple(x) for x in fit], float(np.percentile(chins, 75)) if chins else None


# ---------- captions ----------

def groups(words, segs, fps, most=3, chars=15):
    """1 to 3 words at a time. Breaks where a person would breathe."""
    ws = []
    for w in words:
        a, b = to_out(w["s"], segs, fps), to_out(w["e"], segs, fps)
        if w["w"].strip():
            ws.append({"w": w["w"], "a": a, "b": max(b, a + 0.06)})
    out, cur = [], []
    for w in ws:
        size = len(" ".join(x["w"] for x in cur)) + 1 + len(w["w"])
        if cur and (len(cur) >= most or size > chars or w["a"] - cur[-1]["b"] > 0.3 or re.search(r"[.?!,;:]['\")]*$", cur[-1]["w"])):
            out.append(cur)
            cur = []
        cur.append(w)
    if cur:
        out.append(cur)
    res = []
    for k, g in enumerate(out):
        nxt = out[k + 1][0]["a"] if k + 1 < len(out) else 1e9
        res.append({"a": g[0]["a"], "b": nxt if nxt - g[-1]["b"] < 0.5 else g[-1]["b"] + 0.2, "words": g})
    return res


def hexa(c):
    c = COLOURS.get(str(c).lower(), str(c))
    if not re.fullmatch(r"#?[0-9a-fA-F]{6}", c):
        raise Stop(f"I don't know the colour {c}. Use one of: {', '.join(COLOURS)}, or a code like #FFE23D.")
    c = c.lstrip("#")
    return tuple(int(c[i:i + 2], 16) for i in (0, 2, 4)) + (255,)


class Captions:
    """Draws caption pictures. No special ffmpeg build needed."""

    def __init__(self, size, style, chin=None):
        from PIL import ImageFont
        W, H = size
        self.W, tall = W, H / W > 1.5
        self.px = int(min(W, H) * 0.092 * float(style.get("size", 1)))
        path = style.get("font") or str(ASSETS / "Poppins-Bold.ttf")
        try:
            self.font = lambda s: ImageFont.truetype(path, s)
            self.font(20)
        except Exception:
            raise Stop(f"Can't open the font {path}.")
        self.h = int(self.px * 1.5) // 2 * 2
        # Reels and TikTok cover the top 250, the bottom 370 and the sides of a 1080x1920 picture.
        lo, hi = (0.1302, 0.8073) if tall else (0.06, 0.94)
        self.inside = int(W * (780 / 1080 if tall else 0.86))
        pos = style.get("position", "auto")
        mid = {"top": lo + 0.07, "middle": 0.5, "bottom": hi - 0.06}.get(pos)
        if mid is None:
            mid = 0.66 if tall else 0.84
            if chin and tall:
                mid = min(max(mid, chin / H + 0.07), hi)
        self.y = int(min(max(mid * H - self.h / 2, lo * H), hi * H - self.h)) // 2 * 2
        self.base, hot = hexa(style.get("colour", "white")), str(style.get("highlight", "yellow"))
        self.hot = None if hot.lower() in ("none", "off") else hexa(hot)
        self.upper, self.cache, self.blank = style.get("upper", False), {}, bytes(W * self.h * 4)

    def draw(self, texts, on):
        from PIL import Image, ImageDraw, ImageFilter
        key = (tuple(texts), on if self.hot else -1)
        if key in self.cache:
            return self.cache[key]
        texts = [re.sub(r"[,.;:]+$", "", t) for t in texts]
        if self.upper:
            texts = [t.upper() for t in texts]
        s = self.px
        while True:
            f, gap, edge = self.font(s), int(s * 0.27), max(3, int(s * 0.10))
            wide = [f.getlength(t) for t in texts]
            full = sum(wide) + gap * (len(texts) - 1)
            if full + 2 * edge <= self.inside or s <= 14:
                break
            s -= 2
        line = (255, 255, 255, 255) if sum(self.base[:3]) < 200 else (0, 0, 0, 255)
        im, sh = (Image.new("RGBA", (self.W, self.h), (0, 0, 0, 0)) for _ in range(2))
        d, ds = ImageDraw.Draw(im), ImageDraw.Draw(sh)
        x, y = (self.W - full) / 2, self.h / 2 + s * 0.35
        for layer in range(3):
            cx = x
            for i, t in enumerate(texts):
                if layer == 0:
                    ds.text((cx, y + s * 0.06), t, font=f, fill=(0, 0, 0, 170), anchor="ls", stroke_width=edge, stroke_fill=(0, 0, 0, 170))
                elif layer == 1:
                    d.text((cx, y), t, font=f, fill=line, anchor="ls", stroke_width=edge, stroke_fill=line)
                else:
                    d.text((cx, y), t, font=f, fill=self.hot if self.hot and i == on else self.base, anchor="ls")
                cx += wide[i] + gap
        out = Image.alpha_composite(sh.filter(ImageFilter.GaussianBlur(s * 0.07)), im).tobytes()
        if len(self.cache) > 60:
            self.cache.clear()
        self.cache[key] = out
        return out

    def frames(self, grp, fps, total):
        k = 0
        for n in range(total):
            t = (n + 0.5) / fps
            while k < len(grp) and t >= grp[k]["b"]:
                k += 1
            if k < len(grp) and t >= grp[k]["a"]:
                ws = grp[k]["words"]
                yield self.draw([w["w"] for w in ws], max([i for i, w in enumerate(ws) if t >= w["a"]] or [0]))
            else:
                yield self.blank


def srt(words, segs, fps, path):
    def ts(t):
        ms = int(round(t * 1000))
        return f"{ms // 3600000:02d}:{ms // 60000 % 60:02d}:{ms // 1000 % 60:02d},{ms % 1000:03d}"
    with open(path, "w", encoding="utf-8", newline="\n") as f:
        for i, x in enumerate(groups(words, segs, fps, most=9, chars=42), 1):
            f.write(f"{i}\n{ts(x['a'])} --> {ts(x['b'])}\n{' '.join(w['w'] for w in x['words'])}\n\n")


# ---------- colour and sound ----------

def sdr_lut(kind, path, n=33):
    """Phone HDR looks grey and washed out when saved as a normal video. This maps it properly."""
    import numpy as np
    g = np.linspace(0, 1, n)
    b, gr, r = np.meshgrid(g, g, g, indexing="ij")
    v = np.stack([r, gr, b], -1).reshape(-1, 3)
    if kind == "hlg":
        lin = np.where(v <= 0.5, v * v / 3, (np.exp((v - 0.55991073) / 0.17883277) + 0.28466892) / 12)
        y = lin @ np.array([0.2627, 0.678, 0.0593])
        nits = 1000 * lin * np.power(np.maximum(y, 1e-6), 0.2)[:, None]
    else:
        p = np.power(v, 1 / 78.84375)
        nits = 10000 * np.power(np.maximum(p - 0.8359375, 0) / (18.8515625 - 18.6875 * p), 1 / 0.1593017578125)
    m = np.array([[1.6605, -0.5876, -0.0728], [-0.1246, 1.1329, -0.0083], [-0.0182, -0.1006, 1.1187]])
    x = np.maximum((nits / 203.0) @ m.T, 0)
    # Leave it alone up to 75% white, then roll the bright parts off so the sky isn't a flat patch.
    top, k, peak = x.max(1), 0.75, 4.9
    u = np.clip((top - k) / (peak - k), 0, 1)
    roll = np.where(top <= k, top, k + (1 - k) * (1 - np.power(1 - u, 4.5)))
    x = np.power(np.clip(x * (roll / np.maximum(top, 1e-6))[:, None], 0, 1), 1 / 2.4)
    with open(path, "w", newline="\n") as f:
        f.write(f"LUT_3D_SIZE {n}\n" + "\n".join("%.5f %.5f %.5f" % tuple(q) for q in x) + "\n")


def loudness(path):
    _, e = run(["-v", "info", "-i", path, "-vn", "-filter_complex", "[0:a]ebur128=peak=true[o]", "-map", "[o]", "-f", "null", "-"])
    s = e.rsplit("Summary:", 1)[-1]
    i, p = re.search(r"I:\s+(-?[\d.]+) LUFS", s), re.search(r"Peak:\s+(-?[\d.]+) dBFS", s)
    return (float(i.group(1)) if i else -70.0), (float(p.group(1)) if p else 0.0)


def cut_sound(info, segs, fps, work, start=0.0, target=-14.0, denoise=False):
    """Joins the kept sound with tiny fades so cuts don't click, then levels it."""
    import numpy as np
    sr, note = 48000, ""
    x = audio(info, start, segs[-1][1] / fps + 0.5, sr, 2).astype(np.float32)
    r = [float(np.sqrt((x[:, c] ** 2).mean()) + 1e-3) for c in (0, 1)]
    if max(r) / min(r) > 8:
        x = np.repeat(x[:, [int(np.argmax(r))]], 2, axis=1)
        note = "The mic was only on one side, so I put it in both ears."
    out, f = [], int(0.008 * sr)
    ramp = np.linspace(0, 1, f, dtype=np.float32)[:, None]
    for a, b in segs:
        i, j = round(a / fps * sr), round(b / fps * sr)
        p = np.zeros((j - i, 2), np.float32)
        p[:len(x[i:j])] = x[i:j]
        if j - i > 2 * f:
            p[:f] *= ramp
            p[-f:] *= ramp[::-1]
        out.append(p)
    raw, mid, final = work / "cut.s16", work / "a.wav", work / "final.wav"
    np.clip(np.concatenate(out), -32768, 32767).astype(np.int16).tofile(raw)
    chain = "highpass=f=70," + ("afftdn=nf=-28," if denoise else "") + "acompressor=threshold=-22dB:ratio=2.2:attack=8:release=160"
    run(["-v", "error", "-y", "-f", "s16le", "-ar", sr, "-ac", 2, "-i", raw, "-af", chain, "-c:a", "pcm_f32le", mid])
    gain = min(target - loudness(mid)[0], 40)
    for _ in range(3):
        run(["-v", "error", "-y", "-i", mid, "-af", f"volume={gain:.2f}dB,aresample=192000,alimiter=limit=0.80:attack=3:release=60:level=false,aresample=48000",
             "-c:a", "pcm_s16le", final])
        now = loudness(final)[0]
        if abs(now - target) < 0.4:
            break
        gain += target - now
    return final, note


# ---------- make the video ----------

def trim_flashes(segs, words, scene, fps):
    """If the camera changes just before the first word or just after the last word of a piece, drop the few
    frames from the other shot. They show up as a flash."""
    out = []
    for a, b in segs:
        ws = [w for w in words if a <= (w["s"] + w["e"]) / 2 * fps <= b]
        if ws:
            for c in scene:
                f = round(c * fps)
                if a < f <= (ws[0]["s"] + 0.06) * fps and f - a < fps * 0.6:
                    a = f
                elif ws[-1]["e"] * fps <= f < b and b - f < fps * 0.6:
                    b = f
        out.append((a, b))
    return out


def render(info, segs, words, out, fps, shape="9:16", style=None, frame="auto", start=0.0, zoom=True, denoise=False, quality=20):
    """segs are frame numbers counted from `start`. `words` already use the same clock."""
    out = Path(out)
    if out.exists() and os.path.samefile(out, info["path"]):
        raise Stop("That would write over your original. Pick another name.")
    size = SHAPES[shape] if shape in SHAPES else (info["w"] // 2 * 2, info["h"] // 2 * 2)
    (num, den), (W, H) = fps, size
    rate, total, style, notes = num / den, sum(b - a for a, b in segs), style or {}, []
    with tempfile.TemporaryDirectory(prefix="video-kit-") as tmp:
        work = Path(tmp)
        window = segs[-1][1] / rate + 0.5
        sample, scene = faces(info, start, window) if frame == "auto" else ([], [])
        scene = [math.floor(c * rate + 0.5) / rate for c in scene]  # the same rounding ffmpeg uses to place frames
        segs = trim_flashes(segs, words, scene, rate)
        total = sum(b - a for a, b in segs)
        _, note = cut_sound(info, segs, rate, work, start, denoise=denoise)
        if note:
            notes.append(note)
        (sw, sh), path, fit, chin = camera(info, segs, rate, size, sample, scene, frame)
        if fit:
            part = sum(b - a for a, b in fit) / total
            notes.append("Showed the whole picture with a blurred edge " + ("all the way through" if part > 0.98 else f"for {part:.0%} of it")
                         + (", because there was no face to follow or two people too far apart to crop." if frame == "auto" else "."))
        pick = "+".join(f"between(n,{a},{b - 1})" for a, b in segs)
        head = f"[0:{info['vstream']}]fps={num}/{den}:start_time=0,select='{pick}',setpts=N*{den}/({num}*TB)"
        if info["hdr"]:
            sdr_lut(info["hdr"], work / "sdr.cube")
            head += f",scale={sw}:{sh}:in_color_matrix=bt2020:flags=bicubic,format=gbrp10le,lut3d=sdr.cube,scale=out_color_matrix=bt709:out_range=tv,format=yuv420p,setsar=1"
        else:
            head += f",scale={sw}:{sh}:out_color_matrix=bt709:out_range=tv:flags=bicubic,format=yuv420p,setsar=1"
        g = [head + "[v0]"]
        src = "v0"
        if fit:
            fw, fh = W, int(round(W * info["h"] / info["w"] / 2)) * 2
            if fh > H:
                fw, fh = int(round(H * info["w"] / info["h"] / 2)) * 2, H
            g.append(f"[v0]split=3[v1][f1][f2];[f1]crop={W}:{H},scale={W // 8 * 2}:{H // 8 * 2},boxblur=14:2,lutyuv=y=val*0.72,scale={W}:{H}[bg];"
                     f"[f2]scale={fw}:{fh}[fg];[bg][fg]overlay=(W-w)/2:(H-h)/2[whole]")
            src = "v1"
        with open(work / "cam.txt", "w", newline="\n") as f:
            for n, (x, y) in path[1:]:
                f.write(f"{(n - 0.5) * den / num:.5f} crop@cam x {x}, crop@cam y {y};\n")
        g.append(f"[{src}]" + ("sendcmd=f=cam.txt," if len(path) > 1 else "") + f"crop@cam={W}:{H}:{path[0][1][0]}:{path[0][1][1]}[c]")
        last = "c"
        # Every other cut sits 6% closer, so a jump cut looks like a second camera and not a glitch.
        near, n = [], 0
        for k, (a, b) in enumerate(segs):
            if k % 2:
                near.append((n, n + b - a - 1))
            n += b - a
        if zoom and near and frame != "fit":
            on = "+".join(f"between(n,{a},{b})" for a, b in near)
            g.append(f"[c]split[z1][z2];[z2]scale={int(W * 0.53) * 2}:{int(H * 0.53) * 2},crop={W}:{H}:(iw-ow)/2:(ih-oh)*0.35[z];[z1][z]overlay=enable='{on}'[zz]")
            last = "zz"
        if fit:
            on = "+".join(f"between(n,{a},{b - 1})" for a, b in fit)
            g.append(f"[{last}][whole]overlay=enable='{on}'[m]")
            last = "m"
        cap, grp = None, []
        args = ["-y", "-v", "error"] + (["-ss", f"{start:.4f}"] if start else []) + ["-t", f"{window:.3f}", "-i", info["path"], "-i", "final.wav"]
        if style.get("on", True) and words:
            cap, grp = Captions(size, style, chin), groups(words, segs, rate)
            args += ["-f", "rawvideo", "-pix_fmt", "rgba", "-s", f"{W}x{cap.h}", "-r", f"{num}/{den}", "-i", "-"]
            g.append(f"[{last}][2:v]overlay=0:{cap.y}[t]")
            last = "t"
        g.append(f"[{last}]format=yuv420p[vout]")
        (work / "graph.txt").write_text(";\n".join(g), encoding="utf-8")
        ver = re.search(r"version n?(\d+)\.", subprocess.run([ffmpeg(), "-version"], capture_output=True).stdout.decode("utf-8", "replace"))
        old = ver and int(ver.group(1)) < 7
        args += ["-filter_complex_script" if old else "-/filter_complex", "graph.txt", "-map", "[vout]", "-map", "1:a", "-frames:v", total,
                 "-c:v", "libx264", "-preset", "veryfast", "-crf", quality, "-profile:v", "high", "-pix_fmt", "yuv420p", "-colorspace", "bt709", "-color_primaries", "bt709",
                 "-color_trc", "bt709", "-g", int(rate * 2), "-c:a", "aac", "-b:a", "192k", "-movflags", "+faststart", "-map_metadata", "-1", "-f", "mp4"]
        out.parent.mkdir(parents=True, exist_ok=True)
        part = out.with_name(out.stem + ".part").resolve()
        with open(work / "err.txt", "wb") as err:
            p = subprocess.Popen([ffmpeg(), "-hide_banner"] + [str(a) for a in args + [part]], cwd=tmp, stdin=subprocess.PIPE if cap else subprocess.DEVNULL, stderr=err)
            if cap:
                try:
                    for n, fr in enumerate(cap.frames(grp, rate, total)):
                        p.stdin.write(fr)
                        if total > 1800 and n and n % (total // 4) == 0:
                            say(f"  {100 * n // total}%")
                    p.stdin.close()
                except OSError:
                    pass
            p.wait()
        if p.returncode:
            if part.exists():
                part.unlink()
            raise Stop("Couldn't make the video:\n" + "\n".join((work / "err.txt").read_text("utf-8", "replace").strip().splitlines()[-6:]))
        os.replace(part, out)
    return {"notes": notes, "size": size, "caption_y": [cap.y, cap.y + cap.h] if cap else None, "seconds": total / rate, "segs": segs}


# ---------- check the finished file ----------

NUM = dict(zip("zero one two three four five six seven eight nine ten eleven twelve".split(), map(str, range(13))))


def plain(words):
    out = []
    for w in words:
        for t in re.split(r"[-\s]+", w.replace("\u2019", "'")):
            t = norm(t).replace("'", "")
            if t and t not in FILL:
                out.append(NUM.get(t, t))
    return out


def check(path, expect, lang="en", names="", size=None, seconds=None):
    """Opens the finished file like a stranger would: listens to it, measures it, compares."""
    info = probe(path)
    pcm = audio(info)
    mask = voice(pcm)
    got = [w["w"] for w in second_listen(pcm, listen(pcm, mask, lang, names), mask, lang, names)]
    a, b = plain(expect), plain(got)
    sm = difflib.SequenceMatcher(None, a, b, autojunk=False)
    lost = []
    for op, i1, i2, j1, j2 in sm.get_opcodes():
        if op == "delete" or (op == "replace" and difflib.SequenceMatcher(None, "".join(a[i1:i2]), "".join(b[j1:j2])).ratio() < 0.5):
            lost.append(" ".join(a[max(0, i1 - 2):i1] + ["[" + " ".join(a[i1:i2]) + "]"] + a[i2:i2 + 2]))
    extra = [" ".join(b[j1:j2]) for op, i1, i2, j1, j2 in sm.get_opcodes() if op != "equal" and (j2 - j1) - (i2 - i1) >= 3]
    lufs, peak = loudness(path)
    sp = spans(mask, join=1)
    quiet = max([y[0] - x[1] for x, y in zip(sp, sp[1:])] or [0])
    bad = []
    if size and (info["w"], info["h"]) != tuple(size):
        bad.append(f"size is {info['w']}x{info['h']}")
    if seconds and abs(info["dur"] - seconds) > 0.25:
        bad.append(f"length is {info['dur']:.1f}s, expected {seconds:.1f}s")
    if abs(lufs + 14) > 1.5:
        bad.append(f"loudness is {lufs:.1f} LUFS, wanted about -14")
    if info["codec"] != "h264" or not info["pix"].startswith("yuv420p"):
        bad.append(f"format is {info['codec']} {info['pix']}")
    if sm.ratio() < 0.9:
        bad.append("the words I hear don't match the plan well")
    return {"match": round(sm.ratio(), 3), "maybe_lost": lost[:12], "extra": extra[:6], "lufs": lufs, "peak": peak, "longest_pause": round(quiet, 2),
            "width": info["w"], "height": info["h"], "seconds": info["dur"], "mb": round(os.path.getsize(path) / 1e6, 1), "problems": bad}


def sheet(path, times, out, cols=6, w=230):
    """One picture with a frame from each time, so the result can be looked at and not guessed at."""
    from PIL import Image, ImageDraw, ImageFont
    f, ims = ImageFont.truetype(str(ASSETS / "Poppins-Bold.ttf"), 16), []
    with tempfile.TemporaryDirectory() as t:
        for i, x in enumerate(times):
            p = Path(t) / f"{i}.jpg"
            run(["-v", "error", "-y", "-ss", f"{max(0, x):.3f}", "-i", path, "-frames:v", 1, "-vf", f"scale={w}:-2", "-q:v", 4, p])
            if p.exists():
                with Image.open(p) as im:
                    ims.append((x, im.convert("RGB")))
    if not ims:
        return
    h, cols = ims[0][1].height, min(cols, len(ims))
    S = Image.new("RGB", (cols * (w + 6) + 6, math.ceil(len(ims) / cols) * (h + 30) + 6), "white")
    d = ImageDraw.Draw(S)
    for i, (x, im) in enumerate(ims):
        X, Y = 6 + i % cols * (w + 6), 6 + i // cols * (h + 30)
        S.paste(im, (X, Y + 22))
        d.text((X, Y), clock(x, 1), font=f, fill="#111111")
    S.save(out, quality=82)


def sheet_many(files, out):
    """Start, middle and end of each clip, one clip per row."""
    from PIL import Image
    rows = []
    with tempfile.TemporaryDirectory() as t:
        for i, f in enumerate(files):
            d = probe(f)["dur"]
            p = Path(t) / f"{i}.jpg"
            sheet(f, [0.1, d * 0.25, d * 0.5, d * 0.75, d - 0.35], p, w=170)
            with Image.open(p) as im:
                rows.append(im.convert("RGB"))
    half = math.ceil(len(rows) / 2) if len(rows) > 3 else len(rows)
    w, h = max(r.width for r in rows), max(r.height for r in rows)
    S = Image.new("RGB", (w * (2 if half < len(rows) else 1) + 20, h * half), "white")
    for i, r in enumerate(rows):
        S.paste(r, (i // half * (w + 20), i % half * h))
    S.save(out, quality=80)


# ---------- small things ----------

def clock(t, dec=0):
    t = round(max(0, t), dec)
    s = f"{t % 60:0{3 + dec if dec else 2}.{dec}f}"
    return f"{int(t // 3600)}:{int(t // 60 % 60):02d}:{s}" if t >= 3600 else f"{int(t // 60)}:{s}"


def folder_for(src, tag):
    """Next to the video if we can write there, else where we are."""
    src = Path(src).resolve()
    for base in (src.parent, Path.cwd()):
        d = base / f"{src.stem}-{tag}"
        try:
            d.mkdir(exist_ok=True)
            (d / ".t").write_text("x")
            (d / ".t").unlink()
            return d
        except OSError:
            continue
    raise Stop("I can't save next to that video or in this folder. Copy the video somewhere you can save, like your Desktop.")


def write_json(path, data):
    tmp = Path(str(path) + ".tmp")
    tmp.write_text(json.dumps(data, indent=1, ensure_ascii=False), encoding="utf-8")
    os.replace(tmp, path)
