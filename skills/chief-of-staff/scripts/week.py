#!/usr/bin/env python3
"""Open hours and the one-page week. Plain Python, no installs.

See the open hours in a pasted calendar:
  python3 week.py open calendar.txt --from 2026-12-16 --days 7 --hours 8-17 --travel 30
Check a plan against that calendar and make the page:
  python3 week.py page plan.json week.html --calendar calendar.txt --hours 8-17 --travel 30

Calendar lines look like:  Wed Dec 16: 9-11 job Ortiz, 12-1 lunch, 1-3:30 job Beck
--travel adds minutes before and after everything except what you do from home: lunch, calls, office work. Change that list with --home.
It also saves week.md next to the page. Keep it. Next Sunday it's how you find what slipped.
"""
import argparse, datetime as dt, html, json, os, re, sys

MON = "jan feb mar apr may jun jul aug sep oct nov dec".split()


def clock(t, after=None, pm_guess=True):
    m = re.fullmatch(r"(\d{1,2})(?::?(\d{2}))?\s*(am|pm|a|p)?", t.strip().lower())
    if not m:
        return None
    h, mi, ap = int(m.group(1)), int(m.group(2) or 0), (m.group(3) or "")[:1]
    if h > 23 or mi > 59:
        return None
    if ap == "p" and h < 12: h += 12
    elif ap == "a" and h == 12: h = 0
    elif not ap and h < 12:
        if after is not None and h * 60 + mi <= after: h += 12
        elif after is None and pm_guess and 1 <= h <= 6: h += 12
    return h * 60 + mi


def show(m):
    h, mi = divmod(m, 60)
    return f"{(h - 1) % 12 + 1}" + (f":{mi:02d}" if mi else "") + ("am" if h < 12 else "pm")


def read_calendar(text, start):
    days, odd = {}, []
    for line in text.splitlines():
        if not line.strip():
            continue
        m = re.match(r"\s*(?:[a-z]{3,9},?\s+)?(?:(\d{4})-(\d\d)-(\d\d)|([a-z]{3,9})\.?\s+(\d{1,2}))(?:,?\s*\d{4})?\s*(?::|\s-\s)\s*(.*)", line, re.I)
        q = re.match(r"\s*(?:([a-z]{3,9})\.?,?\s+)?(\d{1,2})/(\d{1,2})(?:/\d{2,4})?\s*(?::|-|\s)\s*(.*)", line, re.I)
        if not m and q and 1 <= int(q.group(2)) <= 12 and 1 <= int(q.group(3)) <= 31:      # Tues 12/22 - Amato 10 to noon
            line = f"{(q.group(1) or '')[:3]} {MON[int(q.group(2)) - 1]} {q.group(3)}: {q.group(4)}".strip()
            m = re.match(r"\s*(?:[a-z]{3},?\s+)?(?:(\d{4})-(\d\d)-(\d\d)|([a-z]{3})\s+(\d{1,2})):\s*(.*)", line, re.I)
        if not m:
            odd.append(line.strip()); continue
        if m.group(1):
            d = dt.date(int(m.group(1)), int(m.group(2)), int(m.group(3)))
        else:
            mo = m.group(4).lower()[:3]
            if mo not in MON:
                odd.append(line.strip()); continue
            d = dt.date(start.year, MON.index(mo) + 1, int(m.group(5)))
            if (start - d).days > 180:
                d = d.replace(year=d.year + 1)
        w = re.match(r"\s*([a-z]{3})", line, re.I).group(1).lower() if re.match(r"\s*[a-z]{3,9},?\s+[a-z\d]", line, re.I) else None
        if w in ("mon", "tue", "wed", "thu", "fri", "sat", "sun") and w != d.strftime("%a").lower():
            odd.append(f"{line.strip()}  (that date is a {d:%A})")
        ev = days.setdefault(d, [])
        for part in re.split(r",\s*(?=\d|all day|noon)", m.group(6)):
            if re.match(r"all day", part.strip(), re.I):
                ev.append((0, 1440, part.strip())); continue
            q = re.match(r"\s*(\d{1,2}(?::?\d{2})?\s*(?:am|pm|a|p)?)\s*(?:-|to|–)\s*(\d{1,2}(?::?\d{2})?\s*(?:am|pm|a|p)?)\b\s*(.*)", part, re.I)
            T = r"(?:\d{1,2}(?::?\d{2})?\s*(?:am|pm|a|p)?|noon)"
            if not q:                                                  # name first: "Amato 10 to noon", "kids soccer 9am"
                z = re.match(rf"\s*(.*?)\s*\b({T})\s*(?:-|to|–)\s*({T})\s*$", part, re.I) or re.match(r"\s*(.*?)\s*\b(\d{1,2}(?::\d{2})?\s*(?:am|pm)|noon)()\s*$", part, re.I)
                if z:
                    x = clock(re.sub("noon", "12pm", z.group(2), flags=re.I)); y = clock(re.sub("noon", "12pm", z.group(3), flags=re.I), after=x) if z.group(3) else (x + 60 if x is not None else None)
                    if x is not None and y is not None and y > x:
                        ev.append((x, y, (z.group(1).strip() or "busy") + ("" if z.group(3) else " (no end time, so I blocked 1 hour)"))); continue
            a = clock(q.group(1)) if q else None
            b = clock(q.group(2), after=a) if a is not None else None
            if b is None or b <= a:
                if part.strip() and not re.match(r"(nothing|open|free|clear|-)$", part.strip(), re.I):
                    odd.append(f"{d:%a %b} {d.day}: {part.strip()}")
                continue
            ev.append((a, b, q.group(3).strip() or "busy"))
    return days, odd


def open_blocks(events, lo, hi, travel, home, least=20):
    busy = sorted((max(lo, a - (0 if t.startswith("all day") or any(w in t.lower() for w in home) else travel)), min(hi, b + (0 if t.startswith("all day") or any(w in t.lower() for w in home) else travel))) for a, b, t in events)
    out, at = [], lo
    for a, b in busy:
        if a - at >= least:
            out.append((at, a))
        at = max(at, b)
    if hi - at >= least:
        out.append((at, hi))
    return out


def setup(a, start, n):
    days, odd = read_calendar(open(a.calendar, encoding="utf-8").read(), start)
    lo, hi = a.hours.split("-")
    lo, hi = clock(lo, pm_guess=False), clock(hi, after=clock(lo, pm_guess=False))
    home = [w.strip() for w in a.home.split(",")]
    res = {}
    for i in range(n):
        d = start + dt.timedelta(days=i)
        res[d] = open_blocks(days[d], lo, hi, a.travel, home) if d in days else None
    return res, odd, days


def hm(m):
    return f"{m // 60}h" + (f" {m % 60}m" if m % 60 else "") if m >= 60 else f"{m}m"


def check(p, free):
    bad, used = [], 0
    for d in p["days"]:
        day = dt.date.fromisoformat(d["date"]); n = f"{day:%A}"
        if len(d["top"]) > 3:
            bad.append(f"{n} has {len(d['top'])} things. Three is the limit.")
        taken = []
        for t in d["top"]:
            m = re.match(r"(\d{1,2}(?::\d{2})?(?:am|pm)?)-(\d{1,2}(?::\d{2})?(?:am|pm)?)$", t["when"].replace(" ", ""))
            if not m:
                if free.get(day):
                    bad.append(f'{n}: "{t["do"][:40]}" needs a real time, like 8-8:30.')
                continue
            a = clock(m.group(1)); b = clock(m.group(2), after=a)
            used += b - a
            if free.get(day) is None:
                continue
            if not any(x <= a and b <= y for x, y in free[day]):
                bad.append(f'{n} {t["when"]}: "{t["do"][:40]}" isn\'t in an open hour. Open: ' + (", ".join(f"{show(x)}-{show(y)}" for x, y in free[day]) or "nothing"))
            if any(a < y and x < b for x, y in taken):
                bad.append(f"{n} {t['when']}: two things at once.")
            taken.append((a, b))
    total = sum(y - x for v in free.values() if v for x, y in v)
    if total and used > total * 0.85:
        bad.append(f"You planned {hm(used)} of {hm(total)} open. Leave some empty, things come up.")
    if not any(t.get("goal") for d in p["days"] for t in d["top"]):
        bad.append('Nothing in the week is marked "goal": true. The one thing needs hours.')
    for w in p["waiting"]:
        if not w.get("draft"):
            bad.append(f"No draft for {w['who']}.")
    for k in ("do", "why", "done"):
        if not p["one_thing"].get(k):
            bad.append(f"The one thing is missing: {k}")
    return bad, used, total


CSS = """*{box-sizing:border-box}body{margin:0;background:#fff;color:#1a1a1a;font:17px/1.5 system-ui,-apple-system,"Segoe UI",Roboto,Helvetica,Arial,sans-serif}main{max-width:940px;margin:0 auto;padding:36px 20px 60px}
h1{font-size:clamp(28px,5vw,40px);line-height:1.1;margin:0 0 4px;letter-spacing:-.02em}h2{font-size:22px;margin:36px 0 8px;letter-spacing:-.01em}p{margin:0 0 10px}.sub{color:#5c5c5c}.tag{display:inline-block;border:1px solid #bbb;border-radius:4px;padding:2px 9px;font-size:14px;margin-bottom:14px}
.one{background:#1a1a1a;color:#fff;border-radius:12px;padding:22px 24px 14px;margin:20px 0}.one b{display:block;font-size:26px;line-height:1.2;margin-bottom:8px}.one .sub{color:#cfcfcf}
.bar{height:14px;border-radius:7px;background:#e6e6e6;overflow:hidden;margin:8px 0}.bar i{display:block;height:100%;background:#d4181f}
.days{display:grid;grid-template-columns:repeat(auto-fill,minmax(270px,1fr));gap:14px}.day{border:1px solid #dcdcdc;border-radius:10px;padding:14px 16px}.day h3{margin:0 0 2px;font-size:18px}.day .sub{font-size:14px;margin:0 0 8px}
label{display:flex;gap:10px;padding:8px 0;border-top:1px solid #eee;min-height:44px;cursor:pointer}input{width:22px;height:22px;margin:2px 0 0;flex:none;accent-color:#d4181f}label small{display:block;color:#5c5c5c;font-size:14px}label .g{color:#b3141a;font-weight:700}input:checked+span{color:#777;text-decoration:line-through}
table{border-collapse:collapse;width:100%}td,th{text-align:left;padding:9px 12px 9px 0;border-bottom:1px solid #e3e3e3;vertical-align:top}th{font-size:14px;border-bottom:2px solid #1a1a1a}.wrap{overflow-x:auto}
.msg{border:1px solid #dcdcdc;border-radius:10px;padding:12px 16px;margin:0 0 12px}.msg q{display:block;quotes:none;background:#f4f4f4;border-radius:8px;padding:10px 12px;margin-top:8px;white-space:pre-line}li{margin:0 0 6px}footer{margin-top:44px;border-top:1px solid #e3e3e3;padding-top:14px;color:#666;font-size:14px}
@media print{body{font-size:11.5px}main{padding:0;max-width:none}h1{font-size:23px}h2{font-size:15px;margin:13px 0 4px}.one{background:#fff;color:#1a1a1a;border:2px solid #1a1a1a;padding:10px 14px 4px;margin:8px 0}.one b{font-size:17px}.one .sub{color:#444}.days{grid-template-columns:repeat(3,1fr);gap:7px}.day{padding:7px 9px;break-inside:avoid}.day h3{font-size:13px}label{min-height:0;padding:4px 0;gap:6px}input{width:13px;height:13px}label small,.day .sub{font-size:10.5px}td,th{padding:4px 8px 4px 0}.msg{break-inside:avoid;padding:7px 10px}.msgs{break-before:auto}.pg{break-before:page}}"""


def page(p, free, used, total, out):
    e = lambda t: html.escape(str(t))
    A, B = dt.date.fromisoformat(p["days"][0]["date"]), dt.date.fromisoformat(p["days"][-1]["date"])
    g, o1 = p["goal"], p["one_thing"]
    o = [f'<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>Week of {A:%B} {A.day}</title><style>{CSS}</style></head><body><main>']
    if p.get("label"):
        o.append(f'<div class="tag">{e(p["label"])}</div>')
    o.append(f'<h1>{A:%B} {A.day} to {B:%B} {B.day}</h1><p class="sub">{e(p["business"])}. {hm(total)} open, {hm(used)} planned.</p>')
    o.append(f'<div class="one"><span class="sub">The one thing</span><b>{e(o1["do"])}</b><p>{e(o1["why"])}</p><p class="sub">Done means: {e(o1["done"])}</p></div>')
    known = isinstance(g.get("have"), (int, float)) and isinstance(g.get("need"), (int, float)) and g["need"]
    pct = min(100, 100 * g["have"] / g["need"]) if known else 0
    u = "$" if g.get("money", True) else ""
    if not known:
        o.append(f'<p><b>{e(g.get("text") or "No goal number yet")}</b> Tell me the number and I can show how far off you are.</p>' + "".join(f"<p>{e(x)}</p>" for x in g.get("math", [])))
    else:
        o.append(f'<p><b>{e(g["text"])}</b> {u}{g["have"]:,} of {u}{g["need"]:,}. {u}{g["need"] - g["have"]:,} to go.</p><div class="bar" role="img" aria-label="{pct:.0f}% there"><i style="width:{pct:.0f}%"></i></div>' + "".join(f"<p>{e(x)}</p>" for x in g.get("math", [])))
    o.append("<h2>Top three each day</h2><div class=days>")
    for d in p["days"]:
        day = dt.date.fromisoformat(d["date"]); f = free.get(day)
        o.append(f'<div class="day"><h3>{day:%A} {day.day}</h3><p class="sub">{"Open: " + ", ".join(f"{show(x)}-{show(y)}" for x, y in f) if f else "Fully booked" if f == [] else "Not on the calendar you gave me"}</p>'
                 + "".join(f'<label><input type="checkbox"><span>{e(t["do"])}<small>{e(t["when"])}{" <span class=g>the one thing</span>" if t.get("goal") else ""}</small></span></label>' for t in d["top"]) + (f'<p class="sub">{e(d["note"])}</p>' if d.get("note") else "") + "</div>")
    o.append("</div>")
    if p.get("heads_up"):
        o.append("<h2 class='pg'>These don't match</h2><ul>" + "".join(f"<li>{e(x)}</li>" for x in p["heads_up"]) + "</ul>")
    o.append(f'<h2{"" if p.get("heads_up") else " class=pg"}>What slipped</h2>' + '<div class="wrap"><table><tr><th>What</th><th>How long</th><th>Now what</th></tr>' + "".join(f'<tr><td>{e(x["what"])}</td><td>{e(x["age"])}</td><td>{e(x["now"])}</td></tr>' for x in p["slipped"]) + "</table></div>")
    if p.get("numbers"):
        o.append('<h2>Numbers that moved</h2><div class="wrap"><table><tr><th>Number</th><th>Week before</th><th>This week</th><th>What it means</th></tr>' + "".join(f'<tr><td>{e(x["name"])}</td><td>{e(x["before"])}</td><td><b>{e(x["now"])}</b></td><td>{e(x["means"])}</td></tr>' for x in p["numbers"]) + "</table></div>")
    if p.get("leave"):
        o.append("<h2>Leave these alone this week</h2><ul>" + "".join(f"<li>{e(x)}</li>" for x in p["leave"]) + "</ul>")
    o.append('<h2 class="msgs">Who\'s waiting on you</h2>' + "".join(f'<div class="msg"><b>{e(w["who"])}</b>, answer by {e(w["by"])}<br>{e(w["wants"])}<q>{e(w["draft"])}</q></div>' for w in p["waiting"]))
    if p.get("ask"):
        o.append("<h2>I need you to tell me</h2><ul>" + "".join(f"<li>{e(x)}</li>" for x in p["ask"]) + "</ul>")
    o.append("<footer>Nothing here was sent. You send it. Built with Claude by Clark Bros Media</footer></main></body></html>")
    open(out, "w", encoding="utf-8").write("".join(o))
    md = [f"# Week of {A} to {B}", f"One thing: {o1['do']}", f"Done means: {o1['done']}", f"Goal: {g['text']} {g['have']} of {g['need']}", "", "## Planned"]
    for d in p["days"]:
        md += [f"- [ ] {d['date']} {t['when']}: {t['do']}" for t in d["top"]]
    md += ["", "## Waiting"] + [f"- [ ] {w['who']}, by {w['by']}: {w['wants']}" for w in p["waiting"]] + ["", "## Numbers"] + [f"- {x['name']}: {x['now']}" for x in p["numbers"]] + ["", "## Friday check", "(not done yet)"]
    open(os.path.splitext(out)[0] + ".md", "w", encoding="utf-8").write("\n".join(md) + "\n")


def main():
    r = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    s = r.add_subparsers(dest="cmd", required=True)
    for n in ("open", "page"):
        q = s.add_parser(n)
        if n == "open":
            q.add_argument("calendar"); q.add_argument("--from", dest="start", required=True); q.add_argument("--days", type=int, default=7)
        else:
            q.add_argument("plan"); q.add_argument("out"); q.add_argument("--calendar", required=True)
        q.add_argument("--hours", default="8-17"); q.add_argument("--travel", type=int, default=0); q.add_argument("--home", default="lunch,call,phone,zoom,video,office,admin,online")
    a = r.parse_args()
    if a.cmd == "open":
        free, odd, days = setup(a, dt.date.fromisoformat(a.start), a.days)
        t = 0
        for d, f in free.items():
            if f is None:
                print(f"{d:%a %b} {d.day}: not on this calendar. Ask if it's a day off."); continue
            m = sum(y - x for x, y in f); t += m
            print(f"{d:%a %b} {d.day}: " + (", ".join(f"{show(x)}-{show(y)} ({hm(y - x)})" for x, y in f) or "nothing open") + f"   [{hm(m)}]")
        print("Open this week:", hm(t))
        for x in odd:
            print("COULDN'T READ, check by hand:", x)
        return 0
    with open(a.plan, encoding="utf-8") as f:
        p = json.load(f)
    A, B = dt.date.fromisoformat(p["days"][0]["date"]), dt.date.fromisoformat(p["days"][-1]["date"])
    free, odd, _ = setup(a, A, (B - A).days + 1)
    bad, used, total = check(p, free)
    bad += [f"Calendar line I couldn't read: {x}" for x in odd]
    if bad:
        print("NOT MADE. Fix these first:"); print(*(" - " + b for b in bad), sep="\n"); return 1
    page(p, free, used, total, a.out)
    print(f"Saved {a.out} and the .md next to it. {hm(used)} planned of {hm(total)} open. Every item sits in an open hour.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
