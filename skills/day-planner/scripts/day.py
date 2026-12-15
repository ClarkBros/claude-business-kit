#!/usr/bin/env python3
"""Check a day plan, make the page, and roll unfinished things over. Standard library only.

  python3 day.py plan day.json --out today.html     check the plan, write the page
  python3 day.py close day.json ticks.txt           end of day: update rollover.md
  python3 day.py open                               what rolled over, for planning tomorrow

ticks.txt is what the page's "Copy for tonight" button gives you. Or use --done 1,4,7 with the
numbers from the brain dump. --roll picks another rollover file."""
import argparse, html, json, os, re, sys
from datetime import date, datetime, timedelta

e = lambda s: html.escape(str(s if s is not None else ""))


def m(t):
    x = re.fullmatch(r"(\d{1,2}):(\d\d)", str(t))
    if not x or int(x[1]) > 24 or int(x[2]) > 59:
        sys.exit(f"STOPPED: times look like 09:30 or 14:00, not {t}")
    return int(x[1]) * 60 + int(x[2])


def show(t):
    h, n = divmod(m(t) if isinstance(t, str) else t, 60)
    return f"{(h - 1) % 12 + 1}" + (f":{n:02d}" if n else "") + (" am" if h < 12 else " pm")


def both(a, b):
    """7:30 to 8:15 am, but 11 am to 1 pm."""
    x, y = show(a), show(b)
    return (x[:-3] if x[-2:] == y[-2:] else x) + " to " + y


def span(n):
    return f"{n // 60} h {n % 60} min" if n >= 60 and n % 60 else f"{n // 60} h" if n >= 60 else f"{n} min"


def check(d):
    stop, look = [], []
    s, f = m(d["start"]), m(d["end"])
    cal = sorted(((m(c["start"]), m(c["end"]), c["what"], c.get("travel", 0)) for c in d.get("calendar", [])))
    blk = sorted(((m(b["start"]), m(b["end"]), b["what"]) for b in d.get("blocks", [])))
    for a, b, w in blk:
        if b <= a:
            stop.append(f'"{w}" ends before it starts.')
        if a < s or b > f:
            stop.append(f'"{w}" is outside the day they gave ({show(s)} to {show(f)}).')
        for c, g, v, t in cal:
            if a < g and b > c:
                stop.append(f'"{w}" ({show(a)} to {show(b)}) sits on top of "{v}" ({show(c)} to {show(g)}).')
            elif t and (0 <= c - b < t or 0 <= a - g < t):
                stop.append(f'"{w}" leaves less than the {t} minutes of travel around "{v}".')
    for x, y in zip(blk, blk[1:]):
        if y[0] < x[1]:
            stop.append(f'"{x[2]}" and "{y[2]}" overlap.')
    for x, y in zip(cal, cal[1:]):
        if y[0] < x[1]:
            look.append(f'Their calendar is double booked: "{x[2]}" and "{y[2]}".')
        elif y[3] and y[0] - x[1] < y[3]:
            look.append(f'Only {y[0] - x[1]} minutes between "{x[2]}" and "{y[2]}", and the trip takes {y[3]}. Tell them.')
    busy = []
    for a, b, _, t in cal:
        a, b = max(s, a - t), min(f, b + t)
        if busy and a <= busy[-1][1]:
            busy[-1][1] = max(busy[-1][1], b)
        elif b > a:
            busy.append([a, b])
    free = (f - s) - sum(b - a for a, b in busy)
    used = sum(b - a for a, b, _ in blk)
    if used > free * .8:
        stop.append(f"{span(used)} planned into {span(free)} of free time. Leave about a fifth open. Something always runs late.")
    three = d.get("three", [])
    if not 1 <= len(three) <= 3:
        stop.append(f"{len(three)} top things. It has to be one to three.")
    placed = []
    for k in ("three", "blocks", "quick", "later", "drop", "waiting", "calendar"):
        for x in d.get(k, []):
            placed += x.get("n", [])
    blocked = [n for b in d.get("blocks", []) for n in b.get("n", [])] + [n for c in d.get("calendar", []) for n in c.get("n", [])]
    for t in three:
        if not any(n in blocked for n in t.get("n", [])):
            stop.append(f'"{t["what"]}" is a top thing with no time for it.')
    N = len(d.get("dump", []))
    lost = [f'{i}. {d["dump"][i - 1]}' for i in range(1, N + 1) if i not in placed]
    if lost:
        stop.append("These from the brain dump went nowhere: " + "; ".join(lost))
    if any(not 1 <= n <= N for n in placed):
        stop.append("a number points to a brain dump line that doesn't exist")
    big = [w for a, b, w in blk if b - a > 120]
    for w in big:
        look.append(f'"{w}" is over two hours with no break.')
    if len(d.get("quick", [])) > 8:
        look.append(f'{len(d["quick"])} quick things is another full list. Cut it to 8.')
    for i, r in load(d.get("rollfile", "rollover.md")).items():
        if r["moved"] >= 3 and any(i == key(x) for x in d.get("dump", [])):
            look.append(f'"{r["task"]}" has moved {r["moved"]} times. First thing, make it smaller, hand it off, or drop it.')
    return stop, look, free, used


CSS = """*{box-sizing:border-box;margin:0}body{font:18px/1.45 "Avenir Next",Avenir,"Segoe UI",Roboto,Helvetica,Arial,sans-serif;color:#17191c;background:#fff;-webkit-print-color-adjust:exact;print-color-adjust:exact}main{max-width:920px;margin:0 auto;padding:28px 20px 70px}
h1{font-size:42px;letter-spacing:-.03em;line-height:1.05}.sub{color:#565b63;margin:6px 0 22px}h2{font-size:21px;letter-spacing:-.01em;margin-bottom:6px}
label{display:flex;gap:14px;align-items:flex-start;cursor:pointer;min-height:44px}input{flex:none;width:24px;height:24px;margin:2px 0 0;accent-color:#1b6b4a}input:focus-visible,button:focus-visible{outline:3px solid #2f6fed;outline-offset:2px}label:has(:checked) b,label:has(:checked) .w{text-decoration:line-through;color:#868b93}
.three{border-top:6px solid #17191c;margin-bottom:34px}.three label{padding:15px 0;border-bottom:2px solid #17191c}.three b{font-size:27px;line-height:1.2;letter-spacing:-.02em;display:block}.three small{color:#565b63;font-size:16px;display:block;margin-top:3px}.three input{width:30px;height:30px}
.g{display:grid;grid-template-columns:1.35fr 1fr;gap:34px 44px}.r{display:grid;grid-template-columns:118px 1fr;gap:14px;padding:11px 12px 11px 0;border-bottom:1px solid #d8dbdf;min-height:46px}.r .t{font-variant-numeric:tabular-nums;color:#565b63;font-size:16px;padding-top:2px}.r.c{background:#eef0f2;padding-left:12px;margin-left:-12px}.r.c .t{width:106px}.r.top{background:#e4f2ea;padding-left:12px;margin-left:-12px}.r.o{color:#868b93}.r label{min-height:0}.r small{display:block;color:#565b63;font-size:15px}
.s{margin-bottom:28px}.s label{padding:8px 0;border-bottom:1px solid #d8dbdf}.s li{padding:7px 0;border-bottom:1px solid #d8dbdf;list-style:none}.s ul{padding:0}.s small{display:block;color:#565b63;font-size:15px}.drop li span{text-decoration:line-through;text-decoration-color:#b3261e}
.end{border-top:6px solid #17191c;padding-top:16px;margin-top:20px}.end p{color:#565b63;margin-bottom:12px}button{font:600 17px system-ui,sans-serif;min-height:50px;padding:0 24px;border:0;border-radius:8px;background:#17191c;color:#fff;cursor:pointer}textarea{width:100%;min-height:120px;font:15px/1.5 ui-monospace,Menlo,monospace;margin-top:12px;padding:10px;display:none}
@media(max-width:700px){h1{font-size:34px}.g{grid-template-columns:1fr}.three b{font-size:23px}.r{grid-template-columns:96px 1fr}}
@page{size:letter;margin:.5in}@media print{body{font-size:12px}main{padding:0;max-width:none}h1{font-size:28px}.sub{margin-bottom:10px}.three{margin-bottom:16px;border-top-width:4px}.three label{padding:7px 0}.three b{font-size:17px}.three small,.r small,.s small{font-size:11px}label{min-height:0}input,.three input{width:14px;height:14px}.g{grid-template-columns:1.35fr 1fr;gap:20px 26px}.r{grid-template-columns:86px 1fr;padding-top:5px;padding-bottom:5px;min-height:0}.r .t{font-size:11.5px}.s{margin-bottom:14px}.s label,.s li{padding:4px 0}h2{font-size:15px}.end{display:none}}"""


def page(d, free, used):
    day = date.fromisoformat(d["date"])
    o = [f'<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>{day:%A} {day:%B} {day.day}</title><style>{CSS}</style></head><body><main><h1>{day:%A}, {day:%B} {day.day}</h1><p class="sub">{span(free)} of your own time today. {span(used)} planned, {span(free - used)} left open on purpose.</p>']

    def box(x, inner):
        return f'<label><input type="checkbox" data-n="{",".join(map(str, x.get("n", [])))}"><span>{inner}</span></label>'
    k = len(d["three"])
    o.append(f'<h2>{"If you only do these, it was a good day" if k > 1 else "If you only do this, it was a good day"}</h2><div class="three">' + "".join(box(t, f'<b>{e(t["what"])}</b><small>{e(t.get("why"))}</small>') for t in d["three"]) + '</div><div class="g"><div><h2>The day</h2>')
    top = {n for t in d["three"] for n in t.get("n", [])}
    rows = [(m(c["start"]), m(c["end"]), "c", c) for c in d.get("calendar", [])] + [(m(b["start"]), m(b["end"]), "top" if set(b.get("n", [])) & top else "", b) for b in d.get("blocks", [])]
    at = m(d["start"])
    for a, b, cls, x in sorted(rows, key=lambda r: r[:2]):
        if a - at >= 15:
            o.append(f'<div class="r o"><div class="t">{show(at)}</div><div>Open, {span(a - at)}</div></div>')
        cell = f'<b>{e(x["what"])}</b><small>{e(x.get("note"))}</small>'
        rest = [n for n in x.get("n", []) if n not in top]
        cell = box({"n": rest}, cell) if rest else f"<div>{cell}</div>"
        o.append(f'<div class="r {cls}"><div class="t">{both(a, b)}</div>{cell}</div>')
        at = max(at, b)
    if m(d["end"]) - at >= 15:
        o.append(f'<div class="r o"><div class="t">{show(at)}</div><div>Open, {span(m(d["end"]) - at)}</div></div>')
    o.append(f'<div class="r o"><div class="t">{show(d["end"])}</div><div>Stop</div></div></div><div>')
    if d.get("quick"):
        o.append('<div class="s"><h2>Quick ones</h2>' + "".join(box(q, f'<span class="w">{e(q["what"])}</span>' + (f'<small>{e(q["note"])}</small>' if q.get("note") else "")) for q in d["quick"]) + "</div>")
    for k, t in (("waiting", "Waiting on somebody"), ("later", "Not today"), ("drop", "Drop these")):
        if d.get(k):
            o.append(f'<div class="s {k}"><h2>{t}</h2><ul>' + "".join(f'<li><span>{e(x["what"])}</span><small>{e(x.get("when") or x.get("why") or x.get("note"))}</small></li>' for x in d[k]) + "</ul></div>")
    o.append(f'</div></div><div class="end"><h2>Tonight</h2><p>Tick what you did, press the button, and paste it to Claude. What\'s left rolls over to tomorrow.</p><button type="button" id="b">Copy for tonight</button><textarea id="x" readonly aria-label="Text to copy"></textarea></div></main>')
    o.append("<script>(function(){var day=" + json.dumps(d["date"]) + ",k='day:'+day,s={};try{s=JSON.parse(localStorage.getItem(k))||{}}catch(e){}var a=[].slice.call(document.querySelectorAll('input'));"
             "a.forEach(function(i,j){i.checked=!!s[j];i.onchange=function(){s[j]=i.checked;try{localStorage.setItem(k,JSON.stringify(s))}catch(e){}}});"
             "document.getElementById('b').onclick=function(){var t='End of day '+day+'\\n'+a.map(function(i){return(i.checked?'[x] ':'[ ] ')+i.dataset.n+' '+i.parentNode.querySelector('b,.w').textContent}).join('\\n')+'\\nClose my day.',x=document.getElementById('x'),b=this;x.value=t;x.style.display='block';"
             "function old(){x.select();try{document.execCommand('copy');b.textContent='Copied'}catch(e){b.textContent='Copy the text below'}}if(navigator.clipboard)navigator.clipboard.writeText(t).then(function(){b.textContent='Copied'},old);else old()}})()</script></body></html>")
    return "".join(o)


def key(t):
    return re.sub(r"\W+", " ", t.lower()).strip()


def load(p):
    out = {}
    if os.path.exists(p):
        for line in open(p, encoding="utf-8"):
            c = [x.strip() for x in line.strip().strip("|").split("|")]
            if len(c) == 5 and c[2].isdigit():
                out[key(c[0])] = dict(task=c[0], first=c[1], moved=int(c[2]), when=c[3], note=c[4])
    return out


def write_roll(p, r, day, done):
    nxt = day + timedelta(days=1)
    o = ["# Rollover", "", f"From {day:%A} {day}. Read this before planning the next day.", "", "| Task | First written | Times moved | When | Note |", "|---|---|---|---|---|"]
    o += [f"| {x['task']} | {x['first']} | {x['moved']} | {x['when']} | {x['note']} |" for x in sorted(r.values(), key=lambda x: (x["when"] != "next", -x["moved"], x["first"]))]
    stuck = [x for x in r.values() if x["moved"] >= 3]
    if stuck:
        o += ["", "## Stuck", "Moved three times or more. Pick one for each: first thing tomorrow, make it smaller, hand it off, or drop it."] + [f"- {x['task']} ({x['moved']} times)" for x in stuck]
    o += ["", f"## Done {day}"] + ([f"- {x}" for x in done] or ["- Nothing ticked."]) + [""]
    open(p, "w", encoding="utf-8").write("\n".join(o))
    return nxt


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("do", choices=["plan", "close", "open"])
    ap.add_argument("files", nargs="*")
    ap.add_argument("--out", default="today.html")
    ap.add_argument("--done", default="")
    ap.add_argument("--roll", default=None)
    a = ap.parse_args()
    if a.do == "open":
        r = load(a.roll or "rollover.md")
        print("Nothing rolled over." if not r else "\n".join(f"{x['task']}  (first written {x['first']}, moved {x['moved']}, {x['when']}) {x['note']}" for x in r.values()))
        return
    if not a.files:
        sys.exit("Give me the day.json file.")
    d = json.load(open(a.files[0], encoding="utf-8"))
    roll = a.roll or os.path.join(os.path.dirname(os.path.abspath(a.files[0])), "rollover.md")
    d["rollfile"] = roll
    if a.do == "plan":
        stop, look, free, used = check(d)
        for x in stop:
            print("FIX:", x)
        for x in look:
            print("LOOK:", x)
        print(f"Free time {span(free)}, planned {span(used)}. {len(d.get('dump', []))} things in, {len(d['three'])} on top, {len(d.get('drop', []))} dropped, {len(d.get('later', []))} moved to another day.")
        if stop:
            sys.exit("STOPPED: no page was written.")
        open(a.out, "w", encoding="utf-8").write(page(d, free, used))
        return print("Saved", a.out)
    done = {int(x) for x in re.findall(r"\d+", a.done)}
    if len(a.files) > 1:
        t = open(a.files[1], encoding="utf-8").read()
        g = re.search(r"End of day (\d{4}-\d\d-\d\d)", t)
        if g and g[1] != d["date"]:
            sys.exit(f"STOPPED: those ticks are for {g[1]}, but this plan is {d['date']}.")
        for line in re.findall(r"^\s*\[[xX]\]\s*([\d,]+)", t, re.M):
            done |= {int(x) for x in line.split(",") if x}
    day, r, names = date.fromisoformat(d["date"]), load(roll), d.get("dump", [])
    if f"From {day:%A} {day}." in (open(roll, encoding="utf-8").read() if os.path.exists(roll) else ""):
        sys.exit(f"STOPPED: {day} is already closed. Edit {roll} by hand if something changed.")
    dropped = {n for x in d.get("drop", []) for n in x.get("n", [])}
    later = {n: x.get("when", "later") for x in d.get("later", []) for n in x.get("n", [])}
    wait = {n: x.get("note", "") for x in d.get("waiting", []) for n in x.get("n", [])}
    fin = []
    for i, name in enumerate(names, 1):
        k = key(name)
        name = name.replace("|", "/")
        if i in done:
            fin.append(name)
            r.pop(k, None)
        elif i in dropped:
            r.pop(k, None)
        else:
            x = r.setdefault(k, dict(task=name, first=d["date"], moved=0, when="next", note=""))
            if i in later:
                x["when"] = later[i]
            elif i in wait:
                x.update(when="waiting", note=wait[i].replace("|", "/"))
            else:
                x["moved"] += 1
                x["when"] = "next"
    write_roll(roll, r, day, fin)
    print(f"{len(fin)} done, {sum(x['when'] == 'next' for x in r.values())} roll to the next day, {sum(x['when'] != 'next' for x in r.values())} parked. Saved {roll}")
    for x in r.values():
        if x["moved"] >= 3:
            print(f"STUCK: {x['task']} has moved {x['moved']} times.")


if __name__ == "__main__":
    main()
