#!/usr/bin/env python3
"""Check a trip plan and make the one printable page. Standard library only.

  python3 trip.py trip.json --out trip.html     check, then write the page
  python3 trip.py trip.json --check             check only

Stops on: a place visited on a day it's closed or outside its hours, stops that overlap,
links to ticket resellers, and bad dates. See example/made-up-trip.json for the shape."""
import argparse, html, json, math, re, sys
from datetime import date, datetime, timedelta
from urllib.parse import quote_plus, urlparse

RESELL = ("getyourguide", "viator", "tiqets", "klook", "headout", "musement", "civitatis", "ticketbar", "tripadvisor", "booking.com", "expedia", "-tickets", "tickets-", "tickets.com", "skip-the-line", "skiptheline")
MODES = {"walk": 75, "bus": 220, "tram": 220, "metro": 400, "train": 700, "car": 450, "taxi": 400, "ferry": 250}   # metres a minute, door to door


def e(s):
    return html.escape(str(s if s is not None else ""))


def mins(t):
    m = re.fullmatch(r"(\d{1,2}):(\d\d)", t or "")
    return int(m[1]) * 60 + int(m[2]) if m and int(m[1]) < 25 and int(m[2]) < 60 else None


def clock(t, h24):
    m = mins(t)
    if m is None or h24:
        return t
    return f"{(m // 60 - 1) % 12 + 1}:{m % 60:02d} {'am' if m // 60 % 24 < 12 else 'pm'}"


def far(a, b):
    if not all(k in a and k in b for k in ("lat", "lon")):
        return None
    p, q = math.radians(a["lat"]), math.radians(b["lat"])
    h = math.sin((q - p) / 2) ** 2 + math.cos(p) * math.cos(q) * math.sin(math.radians(b["lon"] - a["lon"]) / 2) ** 2
    return 12742000 * math.asin(math.sqrt(h)) * 1.3      # streets aren't straight lines


def check(d):
    stop, look, walk = [], [], {}
    try:
        start = date.fromisoformat(d["start"])
    except (KeyError, ValueError):
        return ["start has to be a date like 2027-04-16"], [], {}
    if d.get("checked") and (start - date.fromisoformat(d["checked"])).days > 60:
        look.append(f"The trip is {(start - date.fromisoformat(d['checked'])).days} days after the places were checked. Check opening days again two weeks before.")
    for n, day in enumerate(d["days"]):
        when = start + timedelta(days=n)
        day["_date"] = when
        wd, prev, metres = when.strftime("%A"), None, 0
        label = f"Day {n + 1} ({wd})"
        tick = 0
        for s in day["stops"]:
            t = mins(s.get("time"))
            if t is None:
                stop.append(f'{label}: {s["name"]} needs a time like 09:30')
                continue
            end = t + s.get("mins", 60)
            if wd in s.get("closed", []):
                stop.append(f'{label}: {s["name"]} is closed on {wd}s. Swap the day.')
            if when.isoformat() in s.get("closed_dates", []):
                stop.append(f'{label}: {s["name"]} is closed on {when}.')
            if s.get("hours"):
                o, c = (mins(x) for x in s["hours"].split("-"))
                if t < o:
                    stop.append(f'{label}: {s["name"]} opens at {s["hours"].split("-")[0]}, the plan says {s["time"]}.')
                if end > c:
                    stop.append(f'{label}: {s["name"]} closes at {s["hours"].split("-")[1]}, too early for {s.get("mins", 60)} minutes from {s["time"]}.')
                last = mins(s.get("last_entry"))
                if last and t > last:
                    stop.append(f'{label}: last entry to {s["name"]} is {s["last_entry"]}.')
            if prev:
                m, how = far(prev, s), s.get("how", "walk")
                need = s.get("travel")
                if m is not None:
                    need = need or math.ceil(m / MODES.get(how, 75) + (0 if how == "walk" else 8))
                    if how == "walk":
                        metres += m
                        if m > 2300:
                            look.append(f'{label}: {prev["name"]} to {s["name"]} is about {m / 1000:.1f} km on foot. Ride, or reorder.')
                s["_travel"] = need
                gap = t - (mins(prev["time"]) + prev.get("mins", 60))
                if gap < 0:
                    stop.append(f'{label}: {s["name"]} starts before {prev["name"]} ends.')
                elif need and gap < need:
                    stop.append(f'{label}: {need} minutes are needed to get to {s["name"]}, the plan leaves {gap}.')
            if s.get("link"):
                host = urlparse(s["link"]).netloc.lower()
                if not s["link"].startswith("https://") and not s["link"].startswith("http://"):
                    stop.append(f'{label}: {s["name"]} has a bad link')
                if any(r in host for r in RESELL):
                    stop.append(f'{label}: the link for {s["name"]} ({host}) is a reseller, not the place itself.')
            elif s.get("ticket"):
                stop.append(f'{label}: {s["name"]} needs a ticket, so it needs the official link.')
            tick += bool(s.get("ticket"))
            prev = s
        walk[n] = metres
        areas = list(dict.fromkeys(s["area"] for s in day["stops"] if s.get("area")))
        if len(areas) > 2:
            look.append(f"{label}: {len(areas)} different areas ({', '.join(areas)}). Two is plenty.")
        if tick > 2:
            look.append(f"{label}: {tick} ticketed sights. Most people are done after two.")
        if metres > 9000:
            look.append(f"{label}: about {metres / 1000:.0f} km of walking between stops.")
        if not any(s.get("kind") == "eat" for s in day["stops"]):
            look.append(f"{label}: no meal planned.")
        if not day.get("rain"):
            look.append(f"{label}: no rain plan.")
    for b in d.get("book", []):
        host = urlparse(b.get("link", "")).netloc.lower()
        if any(r in host for r in RESELL):
            stop.append(f'Book ahead: {b["what"]} links to a reseller ({host}).')
    return stop, look, walk


CSS = """*{box-sizing:border-box;margin:0}body{font:17px/1.5 "Avenir Next",Avenir,"Segoe UI",Roboto,Helvetica,Arial,sans-serif;color:#14202b;background:#fff;-webkit-print-color-adjust:exact;print-color-adjust:exact}
main{max-width:940px;margin:0 auto;padding:30px 22px 60px}a{color:#0a4f86}h1{font-size:46px;line-height:1.02;letter-spacing:-.03em}h2{font-size:27px;letter-spacing:-.02em;line-height:1.15}h3{font-size:20px;letter-spacing:-.01em;margin-bottom:8px}
.sub{font-size:19px;color:#4a5763;margin:10px 0 24px;max-width:62ch}
nav{display:flex;gap:8px;margin:0 0 26px}nav a{flex:1;border-top:5px solid #0a4f86;padding:8px 4px 10px 0;text-decoration:none;color:#14202b;font-size:15px;line-height:1.3;min-height:60px}nav b{display:block;font-size:17px}
.two{display:grid;grid-template-columns:1fr 1fr;gap:26px 36px;margin-bottom:30px}.two>div{min-width:0}
.bk label{display:flex;gap:12px;padding:10px 0;border-bottom:1px solid #d5dce2;min-height:44px;cursor:pointer}.bk input{width:20px;height:20px;margin-top:3px;flex:none;accent-color:#0a4f86}.bk small,.st small{color:#4a5763;font-size:15px;display:block}
.chk{background:#fff3d6;padding:16px 18px}.chk ul{padding-left:18px}.chk li{margin-bottom:6px;font-size:16px}
table{border-collapse:collapse;width:100%}td{padding:7px 0;border-bottom:1px solid #d5dce2;vertical-align:top}td:last-child{text-align:right;font-variant-numeric:tabular-nums;white-space:nowrap;padding-left:14px}tr.t td{font-weight:700;border-bottom:0;border-top:3px solid #14202b}
.day{margin-top:40px;border-top:5px solid #0a4f86;padding-top:16px}.day .dt{color:#0a4f86;font-weight:700}.day .ar{color:#4a5763;margin:4px 0 14px}
.st{display:grid;grid-template-columns:92px 1fr;gap:0 20px}.st .tm{font-weight:700;padding-top:13px;font-variant-numeric:tabular-nums;white-space:nowrap}.st .bx{padding:13px 0 13px 22px;border-left:3px solid #c3d4e2;position:relative}.st .bx:before{content:"";position:absolute;left:-9px;top:19px;width:15px;height:15px;border-radius:50%;background:#0a4f86;border:3px solid #fff}
.st.eat .bx:before{background:#c8452d}.st b{font-size:19px;line-height:1.25}.st .tr{color:#4a5763;font-size:15px}.st .f{font-size:15px;margin-top:3px}.q{background:#fff3d6;padding:1px 6px}
.rain{background:#e6eef5;padding:12px 16px;margin-top:12px}.made{color:#4a5763;font-size:14px;margin-top:34px}
@media(max-width:640px){main{padding:20px 16px 50px}h1{font-size:34px}.two{grid-template-columns:1fr}nav{flex-direction:column;gap:0}nav a{border-top:0;border-left:5px solid #0a4f86;padding:9px 12px;border-bottom:1px solid #d5dce2;min-height:44px}.st{grid-template-columns:70px 1fr;gap:0 10px}.st .bx{padding-left:18px}}
@page{size:letter;margin:.5in}@media print{body{font-size:12px;line-height:1.4}main{max-width:none;padding:0}h1{font-size:34px}h2{font-size:20px}h3{font-size:15px;margin-bottom:4px}.sub{font-size:13.5px;margin:6px 0 14px}nav{margin-bottom:16px}nav a,nav b{font-size:12px;min-height:0}nav b{font-size:13.5px}.bk label{min-height:0;padding:5px 0}.bk input{width:13px;height:13px;margin-top:2px}.bk small,.st small,.st .tr,.st .f,.chk li{font-size:11px}.two{gap:16px 28px;margin-bottom:16px}.chk,.rain{padding:9px 13px}td{padding:4px 0}.day{break-before:page;margin-top:0;padding-top:10px}.day.half{break-before:auto;margin-top:18px}.day,.st{break-inside:avoid}.st b{font-size:14px}.st .bx{padding:7px 0 7px 18px}.st .tm{padding-top:7px}.st .bx:before{top:10px}.made{font-size:10.5px;margin-top:12px}a{color:inherit}}"""


def page(d, look, walk):
    cur, h24 = d.get("currency", "$"), d.get("clock", 24) == 24
    start = date.fromisoformat(d["start"])
    fmt = lambda x: f"{x:%a} {x:%b} {x.day}"
    o = [f'<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>{e(d["title"])}</title><style>{CSS}</style></head><body><main>']
    end = start + timedelta(days=len(d["days"]) - 1)
    o.append(f'<h1>{e(d["title"])}</h1><p class="sub">{fmt(start)} to {fmt(end)}, {end.year}. {e(d.get("note"))}</p><nav>')
    for n, day in enumerate(d["days"], 1):
        o.append(f'<a href="#d{n}"><b>{fmt(day["_date"])}</b>{e(day["title"])}</a>')
    o.append("</nav><div class='two'>")
    o.append('<div class="bk"><h3>Book ahead</h3>' + "".join(
        f'<label><input type="checkbox" data-k="{i}"><span><b>{e(b["what"])}</b><small>{e(b["when"])}. {e(b.get("why"))}' + (f' <a href="{e(b["link"])}">{e(urlparse(b["link"]).netloc.replace("www.", ""))}</a>' if b.get("link") else "") + "</small></span></label>" for i, b in enumerate(d.get("book", []))) + "</div>")
    un = [(day["_date"], s) for day in d["days"] for s in day["stops"] if not s.get("confirmed") and (s.get("ticket") or s.get("check"))]
    seen, li = set(), []
    for dt, s in un:
        if s["name"] not in seen:
            seen.add(s["name"])
            li.append(f'<li><b>{e(s["name"])}</b>: {e(s.get("check") or "hours and price")}' + (f'. <a href="{e(s["link"])}">{e(urlparse(s["link"]).netloc.replace("www.", ""))}</a>' if s.get("link") else "") + "</li>")
    o.append("<div>" + (f'<div class="chk"><h3>Not confirmed yet</h3><p>I couldn\'t read these on the official page. Look before you go.</p><ul>{"".join(li)}</ul></div>' if li else '<h3>Opening days</h3><p>Every ticketed place was checked on its official site on ' + e(d.get("checked")) + ". Look again two weeks before you go.</p>"))
    o.append("</div><div><h3>Budget</h3><table>")
    tot, blanks = 0, False
    for b in d.get("budget", []):
        if b.get("total") is None:
            blanks = True
        tot += b.get("total") or 0
        o.append(f'<tr><td>{e(b["what"])}<small style="display:block;color:#4a5763">{e(b.get("how"))}</small></td><td>{cur + format(b["total"], ",.0f") if b.get("total") is not None else "look up"}</td></tr>')
    o.append(f'<tr class="t"><td>{"Total so far" if blanks else "Total"} for {e(d["people"])}</td><td>{cur}{tot:,.0f}</td></tr></table></div>')
    o.append('<div><h3>Good to know</h3><table>' + "".join(f'<tr><td style="text-align:left;white-space:normal;padding-left:0"><b>{e(t["t"])}</b><br>{e(t["d"])}</td></tr>' for t in d.get("tips", [])) + "</table></div></div>")
    for n, day in enumerate(d["days"], 1):
        half = " half" if n % 2 == 0 and len(day["stops"]) + len(d["days"][n - 2]["stops"]) <= 11 else ""
        areas = ", ".join(dict.fromkeys(s["area"] for s in day["stops"] if s.get("area")))
        o.append(f'<section class="day{half}" id="d{n}"><div class="dt">Day {n}, {day["_date"]:%A} {day["_date"]:%B} {day["_date"].day}</div><h2>{e(day["title"])}</h2><p class="ar">{e(areas)}' + (f". About {walk[n - 1] / 1000:.1f} km of walking between stops." if walk.get(n - 1) else "") + "</p>")
        for s in day["stops"]:
            tr = f'<div class="tr">{s["_travel"]} min by {e(s["how"])} first</div>' if s.get("_travel") and s.get("how", "walk") != "walk" else f'<div class="tr">{s["_travel"]} min walk first</div>' if s.get("_travel", 0) and s["_travel"] > 3 else ""
            f = []
            if s.get("cost") is not None:
                f.append("free" if s["cost"] == 0 else f'{cur}{s["cost"]:g} each')
            elif s.get("ticket"):
                f.append("price not checked")
            if s.get("hours"):
                f.append("open " + " to ".join(clock(x, h24) for x in s["hours"].split("-")))
            if s.get("closed"):
                f.append("closed " + ", ".join(x + "s" for x in s["closed"]))
            un = ' <span class="q">confirm hours</span>' if not s.get("confirmed") and (s.get("ticket") or s.get("check")) else ""
            lk = [f'<a href="{e(s["link"])}">official site</a>'] if s.get("link") else []
            if s.get("map", True) and s.get("kind") != "rest":
                lk.append(f'<a href="https://www.google.com/maps/search/?api=1&query={quote_plus(s.get("map_name", s["name"]) + ", " + d["place"])}">map</a>')
            o.append(f'<div class="st {e(s.get("kind", "see"))}"><div class="tm">{e(clock(s["time"], h24))}</div><div class="bx">{tr}<b>{e(s["name"])}</b><small>{e(s.get("why"))}</small><div class="f">{", ".join(map(e, f))}{". " if f else ""}{", ".join(lk)}{un}</div></div></div>')
        if day.get("rain"):
            o.append(f'<div class="rain"><b>If it rains:</b> {e(day["rain"])}</div>')
        o.append("</section>")
    o.append(f'<p class="made">{e(d.get("footer", "Made with Claude."))} Places last checked {e(d.get("checked", "[date]"))}. Travel times are estimates from distance.</p></main>')
    o.append("""<script>(function(){var k='trip:'+document.title,s={};try{s=JSON.parse(localStorage.getItem(k))||{}}catch(e){}document.querySelectorAll('input[data-k]').forEach(function(i){i.checked=!!s[i.dataset.k];i.onchange=function(){s[i.dataset.k]=i.checked;try{localStorage.setItem(k,JSON.stringify(s))}catch(e){}}})})()</script></body></html>""")
    return "".join(o)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("trip")
    ap.add_argument("--out", default="trip.html")
    ap.add_argument("--check", action="store_true")
    a = ap.parse_args()
    d = json.load(open(a.trip, encoding="utf-8"))
    stop, look, walk = check(d)
    for x in stop:
        print("FIX:", x)
    for x in look:
        print("LOOK:", x)
    un = {s["name"] for day in d["days"] for s in day["stops"] if not s.get("confirmed") and (s.get("ticket") or s.get("check"))}
    print(f"{len(d['days'])} days, {sum(len(x['stops']) for x in d['days'])} stops, {len(un)} not confirmed on an official page" + (": " + ", ".join(sorted(un)) if un else ""))
    if stop:
        sys.exit("STOPPED: no page was written.")
    if not a.check:
        open(a.out, "w", encoding="utf-8").write(page(d, look, walk))
        print("Saved", a.out)


if __name__ == "__main__":
    main()
