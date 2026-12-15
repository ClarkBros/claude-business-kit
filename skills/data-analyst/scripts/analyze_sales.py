#!/usr/bin/env python3
"""Finds what really makes money in a sales file. Plain Python, no installs.

python3 analyze_sales.py sales.csv report.html --name "My Business" [--wage 22] [--label "Made-up sample"]

Needs columns for: what was sold, the price, and the hours. Uses materials cost, date and customer if they're there.
It finds the columns by name. To set them yourself: --service "Job" --price "Total" --cost "Supplies" --hours "Time" --date "Day" --customer "Client"
--wage is what an hour of labor costs you. Without it, money per hour is before paying anyone.
Excel files: save as CSV first (or have openpyxl installed).
"""
import argparse, collections, csv, datetime as dt, html, json, math, re, statistics as stats, sys

GUESS = {"service": ["service", "job type", "product", "item", "what", "description", "category", "type", "job"],
         "price": ["price", "total", "amount", "revenue", "paid", "charge", "sale"],
         "cost": ["materials cost", "material", "cost", "supplies", "cogs", "expense"],
         "hours": ["labor hours", "hours", "hrs", "time", "duration"],
         "date": ["date", "day", "when"], "customer": ["customer", "client", "buyer", "name"]}
DATES = ["%Y-%m-%d", "%m/%d/%Y", "%m/%d/%y", "%d-%b-%Y", "%b %d, %Y", "%B %d, %Y", "%Y/%m/%d", "%m-%d-%Y"]
RED, INK, GREY, LINE = "#d4181f", "#1a1a1a", "#8a8a8a", "#e3e3e3"


def money(v, d=0):
    return ("-" if v < 0 and round(v, d) else "") + f"${abs(v):,.{d}f}"


def number(t):
    t = str(t or "").strip()
    neg = t.startswith("(") and t.endswith(")")
    m = re.fullmatch(r"\(?-?\s*\$?\s*(-?[\d,]*\.?\d+)\s*(?:hrs?|hours?|h)?\)?", t, re.I)
    if not m:
        return None
    v = float(m.group(1).replace(",", ""))
    return -abs(v) if neg or t.startswith("-") else v


def date(t):
    for f in DATES:
        try:
            return dt.datetime.strptime(str(t).strip()[:20].split(" 00:")[0], f).date()
        except ValueError:
            pass


def load(path):
    if path.lower().endswith((".xlsx", ".xlsm")):
        try:
            import openpyxl
        except ImportError:
            sys.exit("This is an Excel file. Open it, choose Save As, pick CSV, and run this again on the CSV.")
        rows = [["" if c is None else str(c) for c in r] for r in openpyxl.load_workbook(path, data_only=True).active.iter_rows(values_only=True)]
    else:
        with open(path, "rb") as fh:
            raw = fh.read()
        for enc in ("utf-8-sig", "cp1252"):
            try:
                text = raw.decode(enc); break
            except UnicodeDecodeError:
                continue
        try:
            dia = csv.Sniffer().sniff(text[:4000], ",;\t|")
        except csv.Error:
            dia = csv.excel
        rows = list(csv.reader(text.splitlines(), dia))
    rows = [r for r in rows if any(str(c).strip() for c in r)]
    if len(rows) < 2:
        sys.exit("I couldn't find any sales in that file.")
    return [h.strip() for h in rows[0]], rows[1:]


def columns(head, given):
    out, used = {}, set()
    low = [h.lower() for h in head]
    for k in GUESS:
        if given.get(k):
            if given[k].lower() not in low:
                sys.exit(f'No column called "{given[k]}". The file has: {", ".join(head)}')
            out[k] = low.index(given[k].lower()); used.add(out[k])
    for k, words in GUESS.items():
        if k in out:
            continue
        for test in (lambda h, w: h == w, lambda h, w: w in h):
            hit = next((i for w in words for i, h in enumerate(low) if i not in used and test(h, w)), None)
            if hit is not None:
                out[k] = hit; used.add(hit); break
    miss = [k for k in ("service", "price", "hours") if k not in out]
    if miss:
        sys.exit(f"I need a column for: {', '.join(miss)}. The file has: {', '.join(head)}. Set it like this: --{miss[0]} \"column name\"")
    return out


def analyze(path, given=None, wage=0.0):
    head, raw = load(path)
    c = columns(head, given or {})
    rows, skipped = [], []
    seen = collections.Counter()
    for n, r in enumerate(raw, 2):
        get = lambda k: r[c[k]].strip() if k in c and c[k] < len(r) else ""
        p, h = number(get("price")), number(get("hours"))
        m = number(get("cost")) if "cost" in c else 0.0
        s = re.sub(r"\s+", " ", get("service"))
        if not s or re.match(r"(grand )?total|subtotal", s, re.I):
            skipped.append((n, "no service name, or a total line")); continue
        if p is None or h is None or h <= 0 or ("cost" in c and m is None):
            skipped.append((n, "missing or odd price, cost or hours")); continue
        if p < 0:
            skipped.append((n, "negative price, looks like a refund")); continue
        seen[tuple(x.strip() for x in r)] += 1
        rows.append(dict(service=s, key=s.lower(), price=p, cost=abs(m or 0), hours=h, date=date(get("date")), customer=get("customer")))
    if not rows:
        sys.exit("No usable rows. Check the price and hours columns.")
    names = {}
    for r in rows:
        names.setdefault(r["key"], collections.Counter())[r["service"]] += 1
    by = collections.defaultdict(list)
    for r in rows:
        r["left"] = r["price"] - r["cost"] - wage * r["hours"]
        by[r["key"]].append(r)
    S = []
    T = dict(jobs=len(rows), sales=sum(r["price"] for r in rows), left=sum(r["left"] for r in rows), hours=sum(r["hours"] for r in rows))
    T["rate"] = T["left"] / T["hours"]
    for k, rs in by.items():
        g = dict(name=names[k].most_common(1)[0][0], jobs=len(rs), sales=sum(r["price"] for r in rs), cost=sum(r["cost"] for r in rs), left=sum(r["left"] for r in rs), hours=sum(r["hours"] for r in rs))
        g.update(per_job=g["left"] / g["jobs"], rate=g["left"] / g["hours"], price=g["sales"] / g["jobs"], avg_hours=g["hours"] / g["jobs"], avg_cost=g["cost"] / g["jobs"],
                 job_share=g["jobs"] / T["jobs"], hour_share=g["hours"] / T["hours"], left_share=g["left"] / T["left"] if T["left"] else 0)
        g["flat"] = len(rs) > 4 and len({r["hours"] for r in rs}) == 1
        S.append(g)
    S.sort(key=lambda g: -g["rate"])
    months = collections.OrderedDict()
    dated = [r for r in rows if r["date"]]
    for r in sorted(dated, key=lambda r: r["date"]):
        k = r["date"].strftime("%Y-%m")
        m = months.setdefault(k, dict(left=0, hours=0, jobs=0)); m["left"] += r["left"]; m["hours"] += r["hours"]; m["jobs"] += 1
    C = []
    if "customer" in c:
        cu = collections.defaultdict(list)
        for r in rows:
            if r["customer"]:
                cu[r["customer"].lower()].append(r)
        for k, rs in cu.items():
            ds = sorted(r["date"] for r in rs if r["date"])
            C.append(dict(name=rs[0]["customer"], jobs=len(rs), sales=sum(r["price"] for r in rs), left=sum(r["left"] for r in rs), hours=sum(r["hours"] for r in rs), last=ds[-1] if ds else None,
                          buys=", ".join(x for x, _ in collections.Counter(r["service"] for r in rs).most_common(2))))
        C.sort(key=lambda x: -x["left"])
        for x in C:
            x["rate"] = x["left"] / x["hours"]
    dup = sum(v - 1 for v in seen.values() if v > 1)
    return dict(S=S, T=T, months=months, C=C, skipped=skipped, has_cost="cost" in c, has_customer="customer" in c, has_date=bool(dated), dup=dup, wage=wage,
                first=min((r["date"] for r in dated), default=None), last=max((r["date"] for r in dated), default=None), cols={k: head[i] for k, i in c.items()},
                flat=[g["name"] for g in S if g["flat"]])


def change(A):
    """The one change: the busy job with the worst pay per hour. What a raise does, and how many jobs you can lose and still be ahead."""
    S, T = A["S"], A["T"]
    if len(S) < 2:
        return None
    busy = [g for g in S if g["hour_share"] >= 0.15 and g["rate"] < T["rate"]]
    if not busy:
        return None
    g = max(busy, key=lambda g: (T["rate"] - g["rate"]) * g["hours"])
    up = [round(g["price"] * (1 + x) / 5) * 5 for x in (0.10, 0.25, 0.40)]
    opts = []
    for p in up:
        now, new = g["per_job"], g["per_job"] + p - g["price"]
        if new <= 0 or p <= g["price"]:
            continue
        keep = max(0, math.ceil(g["jobs"] * now / new - 1e-9)) if now > 0 else 0
        opts.append(dict(price=p, add=p - g["price"], year=(p - g["price"]) * g["jobs"], rate=new / g["avg_hours"], lose=g["jobs"] - keep, keep=keep))
    best = S[0]
    swap = min(S, key=lambda x: x["rate"])
    return dict(g=g, opts=opts, pick=opts[min(1, len(opts) - 1)] if opts else None, best=best, hours_back=None, worst=swap)


# ---------- report ----------
def esc(t):
    return html.escape(str(t))


def bars(items, fmt, hot=None, width=720):
    """items: (label, value, note)"""
    top, lab, rowh = max(max(v for _, v, _ in items), 0.01), 190, 44
    h = rowh * len(items) + 6
    o = [f'<svg viewBox="0 0 {width} {h}" role="img" aria-label="{esc("; ".join(f"{a}: {fmt(b)}" for a, b, _ in items))}">']
    room = width - lab - 130
    for i, (a, v, note) in enumerate(items):
        y = i * rowh + 6
        w = max(2, room * max(v, 0) / top)
        col = RED if a == hot else "#4a4a4a"
        o.append(f'<g><title>{esc(a)}: {fmt(v)}. {esc(note)}</title><rect x="0" y="{y - 4}" width="{width}" height="{rowh - 4}" fill="transparent"/>'
                 f'<text x="{lab - 12}" y="{y + 21}" text-anchor="end" class="lab{" long" if len(a) > 16 else ""}">{esc(a if len(a) < 24 else a[:22] + "..")}</text>'
                 f'<path d="M{lab} {y + 4}h{max(w - 4, 0):.1f}q4 0 4 4v16q0 4 -4 4h-{max(w - 4, 0):.1f}z" fill="{col}"/>'
                 f'<text x="{lab + w + 9:.1f}" y="{y + 21}" class="val">{fmt(v)}</text></g>')
    return "".join(o) + "</svg>"


def share_text(g):
    return "%s: %.0f%% of hours, %.0f%% of money" % (g["name"], 100 * g["hour_share"], 100 * g["left_share"])


def pairs(S, hot, width=720):
    """share of hours vs share of money, two thin bars per service"""
    lab, rowh = 190, 58
    room = width - lab - 80
    top = max(max(g["hour_share"], g["left_share"]) for g in S) or 1
    o = [f'<svg viewBox="0 0 {width} {rowh * len(S) + 4}" role="img" aria-label="{esc("; ".join(share_text(g) for g in S))}">']
    for i, g in enumerate(S):
        y = i * rowh + 4
        o.append(f'<g><title>{esc(g["name"])}: {g["hour_share"]:.0%} of your hours, {g["left_share"]:.0%} of the money left</title><text x="{lab - 12}" y="{y + 27}" text-anchor="end" class="lab{" long" if len(g["name"]) > 16 else ""}">{esc(g["name"][:22])}</text>')
        for j, (v, col) in enumerate(((g["hour_share"], "#b5b5b5"), (g["left_share"], RED if g["name"] == hot else "#4a4a4a"))):
            w = max(2, room * max(v, 0) / top)
            o.append(f'<rect x="{lab}" y="{y + j * 21}" width="{w:.1f}" height="19" rx="3" fill="{col}"/><text x="{lab + w + 8:.1f}" y="{y + j * 21 + 15}" class="val small">{v:.0%}</text>')
        o.append("</g>")
    return "".join(o) + "</svg>"


def cols(months, width=720, h=230):
    ks = list(months)
    top = max(max(m["left"] for m in months.values()), 1)
    step = width / len(ks)
    bw = min(46, step - 8)
    o = [f'<svg viewBox="0 0 {width} {h}" role="img" aria-label="{esc("; ".join(k + ": " + money(months[k]["left"]) for k in ks))}">']
    best = max(ks, key=lambda k: months[k]["left"])
    for i, k in enumerate(ks):
        m = months[k]
        bh = max(2, (h - 62) * max(m["left"], 0) / top)
        x = i * step + (step - bw) / 2
        y = h - 32 - bh
        name = dt.datetime.strptime(k, "%Y-%m").strftime("%b")
        o.append(f'<g><title>{name} {k[:4]}: {money(m["left"])} left from {m["jobs"]} jobs, {m["hours"]:g} hours</title><rect x="{i * step:.1f}" y="0" width="{step:.1f}" height="{h}" fill="transparent"/>'
                 f'<path d="M{x:.1f} {h - 32}v-{bh - 4 if bh > 4 else 0:.1f}q0 -4 4 -4h{bw - 8:.1f}q4 0 4 4v{bh - 4 if bh > 4 else 0:.1f}z" fill="#4a4a4a"/><text x="{x + bw / 2:.1f}" y="{h - 10}" text-anchor="middle" class="lab">{name}</text>'
                 + (f'<text x="{x + bw / 2:.1f}" y="{y - 8:.1f}" text-anchor="middle" class="val small">${m["left"] / 1000:.1f}k</text>' if len(ks) <= 13 else "") + "</g>")
    o.append(f'<line x1="0" x2="{width}" y1="{h - 32}" y2="{h - 32}" stroke="{LINE}"/>')
    return "".join(o) + "</svg>"


CSS = """*{box-sizing:border-box}body{margin:0;background:#fff;color:#1a1a1a;font:18px/1.55 system-ui,-apple-system,"Segoe UI",Roboto,Helvetica,Arial,sans-serif}
main{max-width:860px;margin:0 auto;padding:44px 22px 60px}h1{font-size:clamp(30px,6vw,46px);line-height:1.1;letter-spacing:-.02em;margin:0 0 14px}h2{font-size:26px;line-height:1.2;margin:56px 0 6px;letter-spacing:-.01em}
p{margin:0 0 14px;max-width:66ch}.sub{color:#5c5c5c}.tag{display:inline-block;border:1px solid #bbb;border-radius:4px;padding:2px 9px;font-size:14px;margin-bottom:18px}
.do{background:#1a1a1a;color:#fff;border-radius:12px;padding:26px 26px 14px;margin:28px 0}.do h2{margin:0 0 8px;font-size:28px}.do .big{font-size:20px}.do .sub{color:#c9c9c9}
.facts{display:grid;grid-template-columns:repeat(auto-fit,minmax(150px,1fr));gap:20px;margin:26px 0 8px}.facts b{display:block;font-size:32px;letter-spacing:-.02em;line-height:1.15}.facts span{color:#5c5c5c;font-size:15px}
.wrap{overflow-x:auto;margin:14px 0}svg{width:100%;height:auto;display:block;margin:14px 0}.lab{font-size:15px;fill:#333}.val{font-size:16px;font-weight:700;fill:#1a1a1a}.small{font-size:14px}
table{border-collapse:collapse;width:100%;font-size:16px;min-width:560px}th{text-align:left;border-bottom:2px solid #1a1a1a;padding:8px 10px 8px 0;font-size:14px}td{border-bottom:1px solid #e3e3e3;padding:10px 12px 10px 0}td.r+td:not(.r),th.r+th:not(.r){padding-left:14px}.r{text-align:right}tr.hot td{font-weight:700;color:#b3141a}
.key{display:flex;gap:20px;font-size:15px;color:#444}.key i{display:inline-block;width:14px;height:14px;border-radius:3px;margin-right:7px;vertical-align:-2px}li{margin:0 0 8px}@media(max-width:620px){.lab{font-size:20px}.lab.long{font-size:15px}.val{font-size:24px}.small{font-size:20px}}footer{margin-top:60px;border-top:1px solid #e3e3e3;padding-top:16px;color:#666;font-size:15px}
@media print{main{padding:0}.do{background:#fff;color:#1a1a1a;border:2px solid #1a1a1a}.do .sub{color:#444}h2{break-after:avoid}svg,table{break-inside:avoid}}"""


def report(A, name, label=""):
    S, T, ch = A["S"], A["T"], change(A)
    hot = ch["g"]["name"] if ch else None
    before = "" if A["wage"] else ", before paying anyone"
    when = f'{A["first"]:%b} {A["first"].day} to {A["last"]:%b} {A["last"].day}, {A["last"].year}' if A["has_date"] else "the whole file"
    best, worst = S[0], S[-1]
    o = [f'<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>What really makes money: {esc(name)}</title><style>{CSS}</style></head><body><main>']
    if label:
        o.append(f'<div class="tag">{esc(label)}</div>')
    if hot:
        o.append(f'<h1>{esc(hot)} takes {ch["g"]["hour_share"]:.0%} of your hours and brings in {ch["g"]["left_share"]:.0%} of the money</h1>')
    else:
        o.append(f'<h1>{esc(best["name"])} pays you best: {money(best["rate"])} an hour</h1>')
    o.append(f'<p class="sub">{esc(name)}. {T["jobs"]} jobs, {when}.</p>')
    if ch and ch["pick"]:
        g, p = ch["g"], ch["pick"]
        o.append(f'<section class="do"><h2>Do this first: charge {money(p["price"])} for {esc(g["name"].lower())}</h2><p class="big">You charge {money(g["price"])} now. On the same {g["jobs"]} jobs, that\'s <b>{money(p["year"])} more</b>.</p>'
                 + (f'<p>You could lose {p["lose"]} of those {g["jobs"]} jobs and still make what you make today, with {p["lose"] * g["avg_hours"]:,.0f} hours back.</p>' if p["lose"] > 0 else "")
                 + f'<p class="sub">Try it on the next 10 new quotes. As long as you still book {max(1, math.ceil(10 * p["keep"] / g["jobs"]))} for every 10 you would have booked at the old price, you\'re ahead. Leave prices you already promised alone.</p></section>')
    elif not ch:
        o.append('<section class="do"><h2>No busy job is dragging you down</h2><p>Nothing that takes 15% or more of your hours pays below your average. Sell more of the top one on the chart below.</p></section>')
    o.append(f'<div class="facts"><div><b>{money(T["sales"])}</b><span>taken in</span></div><div><b>{money(T["left"])}</b><span>left after {"materials" if A["has_cost"] else "nothing taken out, no cost column"}{" and labor" if A["wage"] else ""}</span></div>'
             f'<div><b>{T["hours"]:,.0f}</b><span>hours worked</span></div><div><b>{money(T["rate"])}</b><span>an hour, on average{before}</span></div></div>')
    o.append(f'<h2>What an hour of each job pays you</h2><p>Price minus {"materials" if A["has_cost"] else "nothing (no cost column)"}{" and " + money(A["wage"]) + " an hour for labor" if A["wage"] else ""}, divided by hours{before}. This is the number to run the business on.</p>'
             f'<div class="wrap">{bars([(g["name"], g["rate"], f"""{g["jobs"]} jobs""") for g in S], lambda v: money(v), hot)}</div>')
    o.append('<h2>What one job pays you</h2><p>Left over from each one. A big number here can hide a long day.</p>'
             f'<div class="wrap">{bars([(g["name"], g["per_job"], f"""{g["avg_hours"]:.1f} hours each""") for g in sorted(S, key=lambda g: -g["per_job"])], lambda v: money(v), hot)}</div>')
    o.append(f'<h2>Where your hours go, and where the money comes from</h2><div class="key"><span><i style="background:#b5b5b5"></i>share of your hours</span><span><i style="background:#4a4a4a"></i>share of the money</span></div><div class="wrap">{pairs(sorted(S, key=lambda g: -g["hour_share"]), hot)}</div>')
    busy = max(S, key=lambda g: g["jobs"])
    if busy["rate"] < T["rate"]:
        o.append(f'<p><b>Sells a lot, pays badly:</b> {esc(busy["name"])} is your most booked job ({busy["jobs"]} of {T["jobs"]}), and it pays {money(busy["rate"])} an hour. Your average is {money(T["rate"])}.</p>')
    if best["job_share"] < 0.2 and len(S) > 2:
        o.append(f'<p><b>Pays well, hardly sold:</b> {esc(best["name"])} pays {money(best["rate"])} an hour and is only {best["jobs"]} of {T["jobs"]} jobs. '
                 + (f'One {esc(best["name"].lower())} leaves {money(best["per_job"])} in {best["avg_hours"]:g} hours. To make that from {esc(hot.lower())} takes {best["per_job"] / ch["g"]["rate"]:.1f} hours.' if hot and hot != best["name"] and ch["g"]["rate"] > 0 else "") + "</p>")
    big = max(S, key=lambda g: g["price"])
    if big["name"] != best["name"] and big["rate"] < T["rate"]:
        o.append(f'<p><b>Looks great, isn\'t:</b> {esc(big["name"])} has your biggest price, {money(big["price"])}. After {money(big["avg_cost"])} of materials and {big["avg_hours"]:g} hours it pays {money(big["rate"])} an hour.</p>')
    o.append('<h2>The numbers</h2><div class="wrap"><table><thead><tr><th>Job</th><th class="r">Sold</th><th class="r">Avg price</th><th class="r">Avg materials</th><th class="r">Avg hours</th><th class="r">Left per job</th><th class="r">Left per hour</th><th class="r">Total left</th></tr></thead><tbody>'
             + "".join(f'<tr{" class=hot" if g["name"] == hot else ""}><td>{esc(g["name"])}</td><td class="r">{g["jobs"]}</td><td class="r">{money(g["price"])}</td><td class="r">{money(g["avg_cost"])}</td><td class="r">{g["avg_hours"]:.1f}</td><td class="r">{money(g["per_job"])}</td><td class="r">{money(g["rate"], 2)}</td><td class="r">{money(g["left"])}</td></tr>' for g in S) + "</tbody></table></div>")
    if ch and ch["opts"]:
        g = ch["g"]
        o.append(f'<h2>What if you charge more for {esc(g["name"].lower())}?</h2><p>The last column is your safety net: how many jobs you could lose before the raise leaves you with less.</p><div class="wrap"><table><thead><tr><th>New price</th><th class="r">More per job</th><th class="r">If you keep all {g["jobs"]}</th><th class="r">Pays per hour</th><th class="r">Jobs you can lose</th></tr></thead><tbody>'
                 + "".join(f'<tr{" class=hot" if p is ch["pick"] else ""}><td>{money(p["price"])}</td><td class="r">+{money(p["add"])}</td><td class="r">+{money(p["year"])}</td><td class="r">{money(p["rate"], 2)}</td><td class="r">{p["lose"]} of {g["jobs"]}</td></tr>' for p in ch["opts"]) + "</tbody></table></div>")
    if len(A["months"]) > 2:
        o.append(f'<h2>Money left, month by month</h2><div class="wrap">{cols(A["months"])}</div>' + (f'<p class="sub">{A["last"]:%B} stops at the {A["last"].day}{"st" if A["last"].day in (1, 21, 31) else "nd" if A["last"].day in (2, 22) else "rd" if A["last"].day in (3, 23) else "th"}, so it may not be a full month.</p>' if (A["last"] + dt.timedelta(days=1)).month == A["last"].month else ""))
    o.append("<h2>Customers worth the most</h2>")
    if A["C"]:
        C, top = A["C"], A["C"][:10]
        n5 = max(1, round(len(C) * 0.2))
        rep = [x for x in C if x["jobs"] > 1]
        o.append(f'<p>Your top {n5} of {len(C)} customers bring in {sum(x["left"] for x in C[:n5]) / T["left"]:.0%} of the money left. {len(rep)} of {len(C)} came back at least once.</p>')
        o.append('<div class="wrap"><table><thead><tr><th>Customer</th><th class="r">Jobs</th><th class="r">Paid you</th><th class="r">Left for you</th><th class="r">Per hour</th><th>Buys</th><th>Last job</th></tr></thead><tbody>'
                 + "".join(f'<tr><td>{esc(x["name"])}</td><td class="r">{x["jobs"]}</td><td class="r">{money(x["sales"])}</td><td class="r">{money(x["left"])}</td><td class="r">{money(x["rate"])}</td><td>{esc(x["buys"])}</td><td>{f"""{x["last"]:%b} {x["last"].day}""" if x["last"] else ""}</td></tr>' for x in top) + "</tbody></table></div>")
        if A["has_date"]:
            quiet = [x for x in C if x["jobs"] > 1 and x["last"] and (A["last"] - x["last"]).days > 120][:5]
            if quiet:
                o.append("<p><b>Call these first.</b> They came back before and have gone quiet for four months or more: " + ", ".join(f'{esc(x["name"])} (last job {x["last"]:%b} {x["last"].day}, {money(x["left"])} left for you so far)' for x in quiet) + ".</p>")
    else:
        o.append('<p>I can\'t tell you this one. The file has no customer names. Add a Customer column and run it again. It\'ll show who brings in the most, who comes back, and who went quiet.</p>')
    o.append("<h2>How much to trust this</h2><ul>")
    if A["flat"]:
        o.append(f'<li><b>Time a few real jobs.</b> {"Within each kind of job, every row" if len(A["flat"]) == len(S) else "Every " + esc(", ".join(n.lower() for n in A["flat"])) + " row"} has exactly the same hours. Those look like standard numbers, not times someone wrote down. Time five real {esc((hot or A["flat"][0]).lower())} jobs before you change the price.</li>')
    small = [g["name"] for g in S if g["jobs"] < 5]
    if small:
        o.append(f'<li>Fewer than 5 jobs, so don\'t lean on these: {esc(", ".join(small))}.</li>')
    if not A["wage"]:
        o.append("<li>Nothing is taken out for labor, gas, insurance or tax. Whatever you pay a helper per hour comes off every number above.</li>")
    if not A["has_cost"]:
        o.append("<li>No materials column, so jobs that use a lot of supplies look better than they are.</li>")
    if A["skipped"]:
        o.append(f'<li>Skipped {len(A["skipped"])} rows I couldn\'t use: ' + ", ".join(f"row {n} ({esc(w)})" for n, w in A["skipped"][:8]) + ("..." if len(A["skipped"]) > 8 else "") + ".</li>")
    if A["dup"]:
        o.append(f'<li>{A["dup"]} rows match another row exactly. I kept them, since two of the same job in a day is normal. Check they aren\'t typed in twice.</li>')
    o.append(f'<li>Columns used: {esc(", ".join(f"{k} = {v}" for k, v in A["cols"].items()))}.</li></ul><footer>Built with Claude by Clark Bros Media</footer></main></body></html>')
    return "".join(o)


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("file"); p.add_argument("out"); p.add_argument("--name", default="Your business"); p.add_argument("--label", default=""); p.add_argument("--wage", type=float, default=0)
    for k in GUESS:
        p.add_argument("--" + k)
    a = p.parse_args()
    A = analyze(a.file, {k: getattr(a, k) for k in GUESS}, a.wage)
    open(a.out, "w", encoding="utf-8").write(report(A, a.name, a.label))
    T, ch = A["T"], change(A)
    print(f'{T["jobs"]} jobs, {money(T["sales"])} in, {money(T["left"])} left, {T["hours"]:,.1f} hours, {money(T["rate"], 2)} an hour. Skipped {len(A["skipped"])}.')
    for g in A["S"]:
        print(f'  {g["name"]:<24}{g["jobs"]:>4} jobs  {money(g["per_job"]):>7} a job  {money(g["rate"], 2):>8} an hour  {g["hour_share"]:>4.0%} of hours  {g["left_share"]:>4.0%} of money')
    if ch and ch["pick"]:
        q = ch["pick"]; print(f'First change: {ch["g"]["name"]} {money(ch["g"]["price"])} -> {money(q["price"])}. +{money(q["year"])} on the same jobs. Can lose {q["lose"]} of {ch["g"]["jobs"]}.')
    if not A["has_customer"]:
        print("No customer column, so no customer ranking.")
    print("Saved", a.out)


if __name__ == "__main__":
    main()
