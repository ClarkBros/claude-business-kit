#!/usr/bin/env python3
"""Which ads are burning money?

  python3 audit_ads.py export.csv --price 650 --materials 140 --pay 100 --closes 30 --name "Business" --out ad-report
  python3 audit_ads.py export.xlsx --breakeven 400 --closes 30      you already know what a customer is worth
  python3 audit_ads.py shop.csv --margin 40                         online store with sales in the export

Reads Meta Ads Manager and Google Ads exports (CSV, TSV or XLSX), one file or several from the same account.

The money
  --price --materials --pay   one normal job. What's left is the most a customer can cost before you lose money
  --jobs 1                    how many times a normal customer buys
  --breakeven                 that number, if you know it
  --closes                    out of 100 results (leads, messages, calls), how many become customers. 100 for sales
  --margin                    percent left from each sale after product and shipping. Uses the sales in the export
  --goal                      which result counts, if the export mixes them: lead, message, purchase, call ...
  --decimal comma             only if the numbers look like 1.234,50 and the script can't tell

Writes ad-report.md (the report, ready for the new ads to be added) and ad-report.xlsx (every ad, with the numbers).
Python 3 standard library only. It reads a file. It can't touch the ad account.
"""
import argparse, csv, io, math, os, re, sys, zipfile
import xml.etree.ElementTree as ET
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from xlsxlite import Book  # noqa: E402

# Column names seen in exports. First match wins, so the exact ones come first.
COLS = {
    "ad": ["ad name", "ad", "ad title"],
    "adset": ["ad set name", "ad group", "ad group name", "adset name", "ad set", "asset group"],
    "campaign": ["campaign name", "campaign"],
    "keyword": ["search keyword", "keyword", "search term"],
    "headline": ["headline 1", "headline", "long headline"],
    "status": ["ad delivery", "delivery status", "delivery", "ad status", "ad state", "ad set delivery", "campaign delivery", "status", "campaign status", "ad group status"],
    "spend": ["amount spent", "spend", "cost", "total spent", "total cost"],
    "results": ["results", "conversions", "all conv.", "conversion"],
    "type": ["result type", "result indicator", "results type", "conversion action", "results (type)", "optimization goal", "objective"],
    "impr": ["impressions", "impr."],
    "reach": ["reach"],
    "clicks": ["link clicks", "clicks", "clicks (all)", "outbound clicks", "interactions"],
    "ctr": ["ctr (link click-through rate)", "ctr", "ctr (all)"],
    "freq": ["frequency", "avg. impr. freq. / user"],
    "value": ["purchases conversion value", "conversion value", "conv. value", "website purchases conversion value", "results value", "total conversion value", "revenue", "all conv. value"],
    "roas": ["purchase roas (return on ad spend)", "purchase roas", "results roas", "website purchase roas (return on advertising spend)", "conv. value / cost", "roas"],
    "start": ["reporting starts", "starts"], "end": ["reporting ends"], "day": ["day", "date"], "cur": ["currency code", "currency"],
}
COUNTED = [  # a plain result column to fall back on when there's no "Results"
    ("purchase", ["purchases", "website purchases"]), ("lead", ["leads", "website leads", "meta leads", "leads (form)"]),
    ("message", ["messaging conversations started", "messaging conversations started (7-day)", "new messaging contacts"]),
    ("call", ["phone calls", "calls"]), ("booking", ["appointments scheduled", "bookings"])]
KIND = [("purchase", r"purchas|sale(?!s rep)|order|checkout complete"), ("message", r"messag|conversation"), ("lead", r"lead|form|contact|submit|registration|quote"),
        ("call", r"call"), ("booking", r"appoint|book|schedul"),
        ("view or click", r"click|landing|view|reach|impression|engage|thruplay|play|like|follow|traffic|awareness|comment|share")]
MARK = r"[$£€¥₹₦₱]"


def stop(m):
    sys.exit("STOP: " + m)


# ---------- reading the file ----------
def xlsx_rows(path):
    ns = "{http://schemas.openxmlformats.org/spreadsheetml/2006/main}"
    best = []
    with zipfile.ZipFile(path) as z:
        shared = []
        if "xl/sharedStrings.xml" in z.namelist():
            shared = ["".join(t.text or "" for t in si.iter(ns + "t")) for si in ET.fromstring(z.read("xl/sharedStrings.xml")).iter(ns + "si")]
        for n in sorted(x for x in z.namelist() if re.fullmatch(r"xl/worksheets/[^/]+\.xml", x)):
            rows = []
            for r in ET.fromstring(z.read(n)).iter(ns + "row"):
                row = []
                for c in r.iter(ns + "c"):
                    col = 0
                    for ch in re.match(r"[A-Z]*", c.get("r", "")).group(0):
                        col = col * 26 + ord(ch) - 64
                    while col and len(row) < col - 1:
                        row.append("")
                    v, kind = c.find(ns + "v"), c.get("t")
                    if kind == "inlineStr":
                        row.append("".join(t.text or "" for t in c.iter(ns + "t")))
                    elif v is None or v.text is None:
                        row.append("")
                    else:
                        row.append(shared[int(v.text)] if kind == "s" else v.text)
                rows.append(row)
            if len(rows) > len(best):
                best = rows
    return best


def text_rows(path):
    raw = open(path, "rb").read()
    if raw[:2] in (b"\xff\xfe", b"\xfe\xff"):
        t = raw.decode("utf-16")
    else:
        try:
            t = raw.decode("utf-8-sig")
        except UnicodeDecodeError:
            t = raw.decode("cp1252", "replace")
    best = []
    for sep in ",\t;":          # the right separator makes the widest rows
        rows = list(csv.reader(io.StringIO(t), delimiter=sep))
        if sum(len(r) for r in rows) > sum(len(r) for r in best):
            best = rows
    return best


def norm(h):
    return " ".join(str(h).lower().replace("\n", " ").replace("﻿", "").split())


def bare(h):           # "Amount spent (USD)" -> "amount spent"
    return re.sub(r"\s*\((?:[a-z]{3}|%s)\)$" % MARK, "", norm(h))


def find_head(rows):
    for i, r in enumerate(rows[:40]):
        h = {bare(c) for c in r} | {norm(c) for c in r}
        if h & set(COLS["spend"]) and len([c for c in r if str(c).strip()]) >= 3:
            return i
    return None


def columns(head):
    full, short, ix = [norm(h) for h in head], [bare(h) for h in head], {}
    for k, names in COLS.items():
        for n in names:
            for lst in (full, short):
                if n in lst and k not in ix:
                    ix[k] = lst.index(n)
    ix["counted"] = [(kind, i) for kind, names in COUNTED for i, h in enumerate(short) if h in names]
    return ix


def make_num(comma):
    def num(s):
        s = str(s or "").strip().replace(" ", "").replace(" ", "").replace(" ", "")
        if not re.search(r"\d", s):
            return None
        neg = s.startswith(("(", "-", "−")) and not s.startswith("--")
        sci = re.fullmatch(r"-?\d+(?:\.\d+)?[eE][-+]?\d+", s)
        if sci:
            return float(s)
        s = re.sub(r"[^\d.,]", "", s).strip(".,")
        s = s.replace(".", "").replace(",", ".") if comma else s.replace(",", "")
        try:
            v = float(s)
        except ValueError:
            return None
        return -v if neg else v
    return num


def uses_comma(cells):
    yes = no = 0
    for c in cells:
        c = re.sub(r"[^\d.,]", "", str(c or ""))
        if re.search(r"\.\d{3},\d{1,2}$|^\d+,\d{1,2}$", c):
            yes += 1
        elif re.search(r",\d{3}\.\d{1,2}$|^\d+\.\d{1,2}$", c):
            no += 1
    return yes > no


def kind_of(s):
    for k, p in KIND:
        if re.search(p, str(s or "").lower()):
            return k
    return ""


# ---------- the odds ----------
def at_most(k, mean):
    """Chance of k or fewer results if the ad really broke even (Poisson)."""
    if mean <= 0:
        return 1.0
    t, total = math.exp(-mean), 0.0
    for i in range(int(k) + 1):
        total += t
        t *= mean / (i + 1)
    return min(1.0, total)


def line(k):
    """How many break-evens of spend before k results is too few to be bad luck."""
    m = 1.0
    while at_most(k, m) >= .05:
        m += .05
    return round(m, 1)


def money(v, sign):
    return ("-" if v < -.5 else "") + sign + "{:,.0f}".format(abs(v))


def load(path, a):
    raw = open(path, "rb").read(4)
    if raw == b"%PDF":
        stop("%s is a PDF. Export the table as CSV or Excel." % path)
    rows = xlsx_rows(path) if raw[:2] == b"PK" else text_rows(path)
    rows = [[str(c) for c in r] for r in rows]
    i = find_head(rows)
    if i is None:
        stop("no spend column found in %s. The export needs 'Amount spent' or 'Cost'." % path)
    head, ix = rows[i], columns(rows[i])
    body = [r + [""] * (len(head) - len(r)) for r in rows[i + 1:]]
    level = next((k for k in ("ad", "keyword", "adset", "campaign", "headline") if k in ix and (k != "ad" or any(
        r[ix[k]].strip() and not r[ix[k]].lower().startswith("total") for r in body))), None)
    if level is None:
        stop("no ad, ad set or campaign name column found in %s." % path)
    cells = [r[ix["spend"]] for r in body]
    comma = a.decimal == "comma" if a.decimal else uses_comma(cells)
    num = make_num(comma)
    sign = "$"
    m = re.search(r"\(([A-Z]{3})\)", head[ix["spend"]])
    found = {m.group(1)} if m else set()
    if "cur" in ix:
        found |= {r[ix["cur"]].strip() for r in body if re.fullmatch(r"[A-Z]{3}", r[ix["cur"]].strip())}
    marks = {x for c in cells for x in re.findall(MARK, c)}
    if len(found) > 1 or len(marks) > 1:
        stop("more than one currency in %s (%s). Run each one by itself." % (path, ", ".join(sorted(found | marks))))
    if marks:
        sign = marks.pop()
    elif found:
        c = found.pop()
        sign = {"USD": "$", "GBP": "£", "EUR": "€", "CAD": "CA$", "AUD": "A$", "NZD": "NZ$"}.get(c, c + " ")
    got, totals, count = [], [], {"rows": len(body), "blank": 0, "total": 0, "used": 0}
    days = set()
    for r in body:
        if not any(c.strip() for c in r):
            count["blank"] += 1
            continue
        g = lambda k: r[ix[k]].strip() if k in ix else ""
        names = [g(k) for k in ("campaign", "adset", "ad", "keyword", "headline") if k in ix]
        first = next((c.strip() for c in r if c.strip()), "").lower()
        own = g(level)
        if level == "ad" and own.lower() in ("", "--") and g("headline"):
            own = g("headline")
        spend = num(g("spend"))
        is_total = re.match(r"(?:grand )?totals?\b|results from \d+|\d+ (?:ads|campaigns|ad sets)\b", first) or any(
            re.match(r"(?:grand )?totals?(?::|$)", n.lower()) for n in names) or (not own and spend is not None)
        if is_total:
            count["total"] += 1
            if spend is not None:
                totals.append((first, spend))
            continue
        if not own:
            count["blank"] += 1
            continue
        count["used"] += 1
        res, kind = num(g("results")), kind_of(g("type"))
        if "results" in ix and not kind and "type" in ix and g("type"):
            kind = g("type").lower()[:30]
        if "results" not in ix and ix["counted"]:
            for k, j in ix["counted"]:
                v = num(r[j])
                if v:
                    res, kind = v, k
                    break
        if g("day"):
            days.add(g("day"))
        got.append({"name": own, "campaign": g("campaign"), "adset": g("adset") if level != "adset" else "", "status": g("status"), "spend": spend or 0,
                    "res": res or 0, "kind": kind, "impr": num(g("impr")) or 0, "reach": num(g("reach")) or 0, "clicks": num(g("clicks")),
                    "ctr": num(g("ctr")), "freq": num(g("freq")), "value": num(g("value")), "roas": num(g("roas")), "start": g("start"), "end": g("end")})
    return got, totals, count, sign, level, ix, head, days, comma


def combine(rows):
    """One line per ad. Exports split by day, age or placement list the same ad many times."""
    ads = {}
    for r in rows:
        k = (r["campaign"], r["adset"], r["name"])
        d = ads.setdefault(k, {"name": r["name"], "campaign": r["campaign"], "adset": r["adset"], "status": "", "spend": 0, "res": {}, "impr": 0, "clicks": 0,
                               "noclicks": True, "freq": [], "value": 0, "hasvalue": False, "rows": 0, "ctr": None})
        d["rows"] += 1
        d["status"] = r["status"] or d["status"]
        d["spend"] += r["spend"]
        d["impr"] += r["impr"]
        if r["clicks"] is not None:
            d["clicks"] += r["clicks"]
            d["noclicks"] = False
        if r["res"] or r["kind"]:
            d["res"][r["kind"]] = d["res"].get(r["kind"], 0) + r["res"]
        f = r["freq"] or (r["impr"] / r["reach"] if r["reach"] else None)
        if f:
            d["freq"].append(f)
        v = r["value"] if r["value"] is not None else r["roas"] * r["spend"] if r["roas"] is not None else None
        if v is not None:
            d["value"] += v
            d["hasvalue"] = True
        d["ctr"] = r["ctr"]
    for d in ads.values():
        if d["impr"] and not d["noclicks"]:
            d["ctr"] = d["clicks"] / d["impr"] * 100
        d["freq"] = d["freq"][0] if d["rows"] == 1 and d["freq"] else None     # reach can't be added up across days
    return list(ads.values())


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("files", nargs="+")
    for x in ("price", "materials", "pay", "breakeven", "closes", "margin"):
        ap.add_argument("--" + x, type=float)
    ap.add_argument("--jobs", type=float, default=1)
    ap.add_argument("--goal")
    ap.add_argument("--decimal", choices=["comma", "point"])
    ap.add_argument("--name", default="My business")
    ap.add_argument("--out", default="ad-report")
    a = ap.parse_args()
    seen_cols = set()
    rows, notes, sign, level, counts, days, tot_ok = [], [], None, None, {"rows": 0, "blank": 0, "total": 0, "used": 0}, set(), []
    for f in a.files:
        got, totals, c, s, lv, ix, head, dd, comma = load(f, a)
        seen_cols |= set(ix)
        if sign and s != sign:
            stop("these files use different currencies. Run each one by itself.")
        sign, level = s, lv
        rows += got
        days |= dd
        for k in c:
            counts[k] += c[k]
        mine = sum(r["spend"] for r in got)
        if totals:
            near = min(totals, key=lambda t: abs(t[1] - mine))
            ok = abs(near[1] - mine) <= max(1, mine * .005)
            tot_ok.append(ok)
            notes.append(("The ads add up to the total row in the file, %s." if ok else "CHECK: the ads add up to %s, but the total row says " + money(near[1], sign) + ". The export may be missing ads, or have filters on.") % money(mine, sign))
        miss = [k for k, w in (("impr", "impressions"), ("clicks", "link clicks")) if k not in ix]
        if miss:
            notes.append("The export has no %s column, so I can't say where people drop off." % " or ".join({"impr": "impressions", "clicks": "link clicks"}[k] for k in miss))
        if "results" not in ix and not ix["counted"]:
            stop("no results column in %s. In Ads Manager add 'Results', in Google Ads add 'Conversions', and export again. Found: %s" % (f, ", ".join(h for h in head if h)))
        if comma:
            notes.append("Numbers read as 1.234,50.")
        h = norm(head[ix["clicks"]]) if "clicks" in ix else ""
        if h == "clicks (all)":
            notes.append("This export only has 'Clicks (all)', which counts likes and 'see more' taps too. The click rates look better than they are. Add 'Link clicks' next time.")
    if not rows:
        stop("no ads found under the heading row.")
    ads = combine(rows)
    ran, idle = [d for d in ads if d["spend"] > 0], [d for d in ads if d["spend"] <= 0]

    # which result are we counting?
    by = {}
    for d in ran:
        for k, v in d["res"].items():
            by.setdefault(k, [0, 0.0])
            by[k][0] += v
            by[k][1] += d["spend"]
    real = {k: v for k, v in by.items() if k != "view or click"}
    goal = kind_of(a.goal) if a.goal else ""
    if a.goal and goal not in by:
        stop("no '%s' results in this export. It has: %s" % (a.goal, ", ".join(k or "a result with no label" for k in by)))
    if not goal and real:
        named = {k: v for k, v in real.items() if k}
        if len(named) > 1:
            print("MIXED: this export counts different things: " + "; ".join("%s (%g from ads that spent %s)" % (k, v[0], money(v[1], sign)) for k, v in sorted(named.items(), key=lambda x: -x[1][1])))
            print("  Judging only the one with the most spend. Run it again with --goal for each of the others.")
        goal = max(real, key=lambda k: (k != "", real[k][1]))
    if not goal and "view or click" in by:
        stop("every result in this export is a view or a click, not a customer. Nothing here says if the ads make money. Ask the owner for leads or sales by ad.")
    word = {"purchase": "sale", "lead": "lead", "message": "message", "call": "call", "booking": "booking"}.get(goal, "result")
    if not goal:
        notes.append("The export doesn't say what a result is. CHECK that it's a lead or a sale, and not a click or a view.")
    for d in ran:
        d["n"] = d["res"].get(goal, 0)
        if goal and "" in d["res"] and goal not in d["res"]:
            d["n"] = 0
        others = [k for k in d["res"] if k != goal and k != ""]
        d["wrong"] = others[0] if goal not in d["res"] and others else ""

    # what can one result cost?
    value, n_all = sum(d["value"] for d in ran), sum(d["n"] for d in ran)
    maths, closes = [], a.closes
    if a.margin:
        if not value or not n_all:
            stop("--margin needs sales dollars in the export ('Purchases conversion value' or 'Conv. value'). Use --price and --materials instead.")
        left = value / n_all * a.margin / 100
        maths.append("Average sale in this export: %s. You keep %g%% of it, so %s." % (money(value / n_all, sign), a.margin, money(left, sign)))
        closes = 100
    elif a.breakeven:
        left = a.breakeven
        maths.append("You told me one customer is worth %s after costs." % money(left, sign))
    elif a.price is not None and a.materials is not None:
        one = a.price - a.materials - (a.pay or 0)
        left = one * a.jobs
        maths.append("One job: %s price, minus %s materials%s = %s left." % (money(a.price, sign), money(a.materials, sign), ", minus %s pay" % money(a.pay, sign) if a.pay else "", money(one, sign)))
        if not a.pay:
            notes.append("No pay was taken out of the job, so the break-even is on the high side.")
        if a.jobs != 1:
            maths.append("A normal customer buys %g times, so %s." % (a.jobs, money(left, sign)))
    else:
        stop("I need what a customer is worth. Ask the owner for the price, the materials and the pay on one normal job.")
    if left <= 0:
        stop("there's nothing left on a job after costs. Every ad loses money. Fix the price first.")
    if closes is None:
        if goal == "purchase":
            closes = 100
        else:
            stop("a %s isn't a customer yet. Ask the owner: out of 10 %ss, how many end up paying? Then add --closes 30 for 3 in 10." % (word, word))
    be = left * closes / 100
    maths.append("**Break-even for one customer: %s.** Pay more than that to get one and you lose money." % money(left, sign))
    if closes != 100:
        maths.append("%g in 100 %ss turn into customers. %s x %g%% = **%s is the most one %s can cost.**" % (closes, word, money(left, sign), closes, money(be, sign), word))

    rates = sorted(d["ctr"] for d in ran if d["ctr"] is not None and d["impr"] >= 1000)
    mid = rates[len(rates) // 2] if len(rates) >= 3 else None
    for d in ran:
        n, sp = d["n"], d["spend"]
        d["cpr"] = sp / n if n else None
        d["expect"] = sp / be
        worth = d["value"] * a.margin / 100 if a.margin else n * be
        d["worth"], d["over"] = worth, sp - worth
        odds_bad, odds_good = at_most(n, d["expect"]), 1 - at_most(math.ceil(n) - 1, d["expect"]) if n else 1
        need = "One that breaks even would have brought about %s %ss by now. This brought %g." % ("{:.1f}".format(d["expect"]) if d["expect"] < 10 else round(d["expect"]), word, n)
        if not d["res"] and "type" in seen_cols and len(by) > 1:
            need += " The export doesn't say what this one was set up to get, so check that first."
        d["off"] = bool(re.search(r"inactive|off\b|paused|completed|removed|ended|archived|deleted|not delivering|disabled", d["status"].lower()))
        tired = d["freq"] and d["freq"] >= 3.5
        if d["wrong"]:
            d["group"], d["why"] = "Watch", "Can't judge. This one is set up to get %s, not %ss. Nothing in the export says it brought a customer." % ("views or clicks" if d["wrong"] == "view or click" else d["wrong"] + "s", word)
            d["over"], d["unknown"] = 0, True
        elif odds_bad < .05 and worth < sp:
            d["group"], d["why"] = "Turn off", need
        elif odds_bad < .05:
            d["group"], d["why"] = "Watch", "Few sales but bigger ones, so it still comes out ahead. Look at the orders by hand."
        elif n >= 5 and odds_good < .05 and d["cpr"] <= .7 * be and worth > sp and not tired:
            d["group"], d["why"] = "Put more in", "%s a %s, and it can cost up to %s. Enough %ss that it's not luck." % (money(d["cpr"], sign), word, money(be, sign), word)
        elif n >= 5 and worth >= sp:
            d["group"], d["why"] = "Keep", "%s a %s, under your %s limit.%s" % (money(d["cpr"], sign), word, money(be, sign),
                                    " But the same people have seen it %.1f times. Make a fresh one before it fades." % d["freq"] if tired else "")
        else:
            d["group"] = "Watch"
            d["early"] = d["expect"] < 3 and n < 5
            if d["early"]:
                d["why"] = "Too early to tell. %s spent, %g %s%s. If it%s by %s, turn it off." % (money(sp, sign), n, word, "" if n == 1 else "s", " still has none" if n < 1 else "'s still at %g" % n, money(line(n) * be, sign))
            else:
                d["why"] = need + (" Losing a little, but it could still be bad luck." if worth < sp else " Looks fine, not proven yet.")
        hint = ""
        if d["ctr"] is not None and d["impr"] >= 1000 and mid:
            if d["ctr"] < .6 * mid:
                hint = "People scroll past it. Change the picture and the first line."
            elif d["n"] == 0 and d["group"] == "Turn off":
                hint = "People click and then don't ask. Look at the offer and the page, not the picture."
            elif d["over"] > 0 and n and d["group"] == "Turn off":
                hint = "It gets clicks and a few %ss, but they cost too much. Change the offer or who sees it." % word
        if tired and d["group"] in ("Turn off", "Watch"):
            hint = (hint + " The same people have seen it %.1f times." % d["freq"]).strip()
        d["hint"] = hint
    groups = ["Turn off", "Watch", "Keep", "Put more in"]
    for d in ran:
        d["burn"] = max(0, d["over"]) if d["group"] == "Turn off" else 0
    ran.sort(key=lambda d: (groups.index(d["group"]), -d["burn"], -d["spend"]))
    spent, burned = sum(d["spend"] for d in ran), sum(d["burn"] for d in ran)
    off_now = [d for d in ran if d["group"] == "Turn off"]
    blind = sum(d["spend"] for d in ran if d.get("unknown"))
    cover = sorted({(d["start"], d["end"]) for d in rows if d["start"] and d["end"]})
    when = "%s to %s" % (min(c[0] for c in cover), max(c[1] for c in cover)) if cover else "%d days" % len(days) if days else ""

    M = lambda v: money(v, sign)
    esc = lambda s: str(s).replace("|", "/").replace("[", "(").replace("]", ")")
    R = ["# You burned %s of the %s you spent" % (M(burned), M(spent)) if burned >= 1 else "# No ad has clearly lost money yet", "",
         "%s. %d ads%s. Counting %s." % (a.name, len(ran), ", " + when if when else "", word + "s" if goal else "results"), ""]
    if off_now:
        R.append("**Turn off %d of them today: %s.**%s" % (len(off_now), ", ".join(esc(d["name"]) for d in off_now),
                 " (%s already off.)" % ("It's" if len(off_now) == 1 else "Some are") if any(d["off"] for d in off_now) else ""))
    if blind:
        R.append("\n%s went to ads that only count views or clicks. I can't tell you if that money did anything, so it isn't in the number above." % M(blind))
    R += ["", "## The number everything is judged on"] + ["- " + m for m in maths]
    R += ["", "## Your ads, sorted"]
    says = {"Turn off": "Less than a 1 in 20 chance of doing this badly if the ad really broke even. That's the rule.",
            "Watch": "Not enough to say yet, or close to even. Leave these alone and look again in a week.",
            "Keep": "Making money so far. Don't touch them.", "Put more in": "Clearly making money. Raise the daily budget about 20%, wait 3 or 4 days, look again."}
    for g in groups:
        t = [d for d in ran if d["group"] == g]
        R += ["", "### %s (%d)" % (g, len(t)), says[g], ""]
        if not t:
            R.append("None.")
            continue
        last = "Burned" if g == "Turn off" else "So far"
        R += ["| Ad | %s | Spent | %ss | Each | Click rate | Times seen |" % (last, word.capitalize()), "|---|---|---|---|---|---|---|"]
        for d in t:
            R.append("| **%s**%s | %s | %s | %g | %s | %s | %s |" % (esc(d["name"]), "<br>already off" if d["off"] else "",
                     "?" if d.get("unknown") else M(d["burn"]) if g == "Turn off" else ("+" if d["over"] < -.5 else "") + M(-d["over"]), M(d["spend"]), d["n"], M(d["cpr"]) if d["cpr"] else "none",
                     "%.1f%%" % d["ctr"] if d["ctr"] is not None else "?", "%.1f" % d["freq"] if d["freq"] else "?"))
        R.append("")
        for d in t:
            R.append("- **%s:** %s%s" % (esc(d["name"]), d["why"], " " + d["hint"] if d["hint"] else ""))
    R += ["", "## What to know about these numbers",
          "- \"Burned\" is what an ad spent minus what its %ss are worth to you. An ad with no %ss burned all of it." % (word, word)]
    R += ["- " + x for x in notes]
    R += ["- Rows in the file: %d. Ads: %d. Totals: %d. Blank: %d.%s%s" % (counts["rows"], counts["used"], counts["total"], counts["blank"],
          " Rows for the same ad were added together." if len(ads) < counts["used"] else "", " Spent nothing, so not judged: %d." % len(idle) if idle else ""),
          "- These %ss are the ones the ad company says it got. Count your own for the same dates. If yours are lower, the real picture is worse than this page." % word,
          "- The last few days always look bad, because some people take days to act."]
    with open(a.out + ".md", "w", encoding="utf-8") as f:
        f.write("\n".join(R) + "\n")

    H = lambda *x: [{"v": v, "s": "head"} for v in x]
    S = [[{"v": "%s: every ad" % a.name, "s": "title"}], [{"v": "Break-even is %s for one customer, %s for one %s." % (M(left), M(be), word), "s": "note"}], [],
         H("Do this", "Ad", "Campaign", "Ad set or group", "Now", "Spent", word.capitalize() + "s", "Cost each", "Click rate %", "Times seen", "Sales", "Worth to you", "Made or lost", "Burned", "Why")]
    P = lambda v: {"v": round(v, 2), "s": "money"}
    for d in ran:
        S.append([{"v": d["group"], "s": "flag" if d["group"] == "Turn off" else "good" if d["group"] in ("Keep", "Put more in") else "strong"}, {"v": d["name"], "s": "wrap"}, {"v": d["campaign"], "s": "wrap"},
                  {"v": d["adset"], "s": "wrap"}, d["status"], P(d["spend"]), round(d["n"], 2), P(d["cpr"]) if d["cpr"] else "", round(d["ctr"], 2) if d["ctr"] is not None else "",
                  round(d["freq"], 1) if d["freq"] else "", P(d["value"]) if d["hasvalue"] else "", "" if d.get("unknown") else P(d["worth"]), "" if d.get("unknown") else P(-d["over"]), P(d["burn"]), {"v": (d["why"] + " " + d["hint"]).strip(), "s": "wrap"}])
    end = 4 + len(ran)
    tot = lambda c, v: {"v": round(v, 2), "s": "total", "f": "SUM(%s5:%s%d)" % (c, c, end)}
    S.append([{"v": "Total", "s": "totallabel"}] + [{"v": "", "s": "totallabel"}] * 4 + [tot("F", spent)] + [{"v": "", "s": "totallabel"}] * 7 + [tot("N", burned), {"v": "", "s": "totallabel"}])
    for d in idle:
        S.append(["Never spent", {"v": d["name"], "s": "wrap"}, {"v": d["campaign"], "s": "wrap"}, {"v": d["adset"], "s": "wrap"}, d["status"]])
    b = Book()
    b.sheet("Every ad", S, [14, 34, 24, 24, 13, 12, 10, 12, 11, 11, 12, 13, 13, 12, 70], freeze=4, landscape=True)
    if sign != "$":
        import xlsxlite
        q = '"%s"' % sign
        fmt = '%s#,##0.00;[Red]\\-%s#,##0.00;"-"' % (q, q)
        for k, v in list(xlsxlite.STYLES.items()):
            if v[4] == xlsxlite.MONEY:
                xlsxlite.STYLES[k] = v[:4] + (fmt,) + v[5:]
    b.save(a.out + ".xlsx")
    print("Saved %s.md and %s.xlsx" % (a.out, a.out))
    print("Break-even: %s a customer, %s a %s" % (M(left), M(be), word))
    print("Spent %s, burned %s" % (M(spent), M(burned)))
    for d in ran:
        print("  %-12s %-34s %9s %6g %s  each %-7s burned %-8s %s" % (d["group"], d["name"][:34], M(d["spend"]), d["n"], word, M(d["cpr"]) if d["cpr"] else "none", M(d["burn"]), d["hint"]))
    for x in notes:
        print("NOTE", x)
    if tot_ok and not all(tot_ok):
        print("CHECK the total before you show this.")


if __name__ == "__main__":
    main()
