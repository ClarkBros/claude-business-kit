#!/usr/bin/env python3
"""Turn bank or card exports (CSV) into a sorted Excel workbook whose totals tie out.

  python3 books.py statement.csv --out books.xlsx --name "My Business"

Options
  --rules my-rules.csv   the owner's own vendor rules (keyword,category,sure,question). These win.
  --sales sales.csv      a job or sales list with date and price columns, compared with deposits
  --start 1000.00 --end 1500.00   opening and closing balance from the statement (single account)
  --flip                 card exports that show purchases as plus numbers
  --dayfirst             dates are day/month/year

Python 3 standard library only. Nothing leaves the computer.
"""
import argparse
import collections
import csv
import datetime as dt
import io
import os
import re
import statistics
import sys
from decimal import Decimal, InvalidOperation

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from xlsxlite import Book, col  # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))
INCOME = ["Sales", "Other income"]
COSTS = ["Job materials and supplies", "Contract labor", "Payroll", "Equipment rental", "Tools and equipment",
         "Gas and vehicle", "Advertising", "Software and subscriptions", "Insurance", "Rent", "Phone and internet",
         "Utilities", "Office supplies", "Shipping and postage", "Bank and card fees", "Licenses and permits",
         "Accountant and legal", "Repairs", "Travel", "Meals", "Other business cost"]
OUTSIDE = ["Personal (owner draw)", "Owner money in", "Transfer", "Loan payment (not a cost)", "Loan money in",
           "Sales tax paid", "Taxes (not a business cost)", "ASK ME"]
ALL = INCOME + COSTS + OUTSIDE
MONTHS = ["", "Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]


def die(msg):
    sys.exit("STOP: " + msg)


def usd(cents):
    return ("-" if cents < 0 else "") + "${:,.2f}".format(abs(cents) / 100)


def cents(text):
    """'$1,234.50', '(45.00)', '45.00-', '-45' -> whole cents. Blank -> None."""
    t = str(text or "").replace("−", "-").strip()
    if not t or t in "-":
        return None
    neg = t.startswith("(") and t.endswith(")") or t.endswith("-") or t.upper().endswith("DR")
    t = re.sub(r"[^0-9.\-]", "", t)
    neg = neg or t.startswith("-")
    t = t.replace("-", "")
    try:
        v = Decimal(t) * 100
    except InvalidOperation:
        return None
    if v != v.to_integral_value():
        die("the amount %r has a fraction of a cent. Fix that row." % text)
    return -int(v) if neg else int(v)


def date(text, dayfirst):
    t = str(text or "").strip().split("T")[0].split(" 00:")[0]
    slash = ["%d/%m/%Y", "%d/%m/%y"] if dayfirst else ["%m/%d/%Y", "%m/%d/%y"]
    for f in ["%Y-%m-%d", "%Y/%m/%d", "%Y%m%d", "%b %d, %Y", "%B %d, %Y", "%d %b %Y", "%d-%b-%Y", "%d-%b-%y",
              "%m-%d-%Y"] + slash:
        try:
            return dt.datetime.strptime(t, f).date()
        except ValueError:
            pass
    return None


def table(path):
    raw = open(path, "rb").read()
    if raw[:4] == b"%PDF" or raw[:2] == b"PK":
        die("%s is not a CSV. Copy its rows into a CSV with Date, Description, Amount first." % path)
    for enc in ("utf-8-sig", "cp1252"):
        try:
            text = raw.decode(enc)
            break
        except UnicodeDecodeError:
            pass
    first = "\n".join(text.splitlines()[:20])
    sep = max(",;\t|", key=first.count)
    return [r for r in csv.reader(io.StringIO(text), delimiter=sep)]


def find(header, *wants):
    low = [re.sub(r"[^a-z ]", " ", h.lower()).strip() for h in header]
    for w in wants:
        for i, h in enumerate(low):
            if h == w:
                return i
    for w in wants:
        for i, h in enumerate(low):
            if re.search(r"\b%s\b" % w, h):
                return i
    return None


def read_statement(path, flip, dayfirst):
    rows = table(path)
    head = None
    for n, r in enumerate(rows[:40]):
        d = find(r, "date", "transaction date", "posted date", "posting date")
        amt = find(r, "amount", "amount usd")
        out, inn = find(r, "debit", "withdrawals", "withdrawal", "money out", "paid out", "charges"), \
            find(r, "credit", "deposits", "deposit", "money in", "paid in", "credits")
        if d is not None and (amt is not None or out is not None or inn is not None):
            head = n
            break
    if head is None:
        die("%s has no header row with a date and an amount column." % path)
    h = rows[head]
    desc = find(h, "description", "payee", "merchant", "memo", "details", "name", "narrative", "transaction")
    if desc is None or desc == d:
        die("%s has no description column. Headers found: %s" % (path, ", ".join(h)))
    bal = find(h, "balance", "running balance", "running bal")
    if bal == amt:
        bal = None
    got, skipped = [], []
    for n, r in enumerate(rows[head + 1:], head + 2):
        if not any(c.strip() for c in r):
            continue
        r = r + [""] * (len(h) - len(r))
        when = date(r[d], dayfirst)
        if amt is not None:
            a = cents(r[amt])
        else:
            o = cents(r[out]) if out is not None else None
            i = cents(r[inn]) if inn is not None else None
            a = None if o is None and i is None else abs(i or 0) - abs(o or 0)
        if when is None or a is None:
            skipped.append((os.path.basename(path), n, " | ".join(c for c in r if c.strip())))
            continue
        got.append({"date": when, "desc": " ".join(r[desc].split()), "amt": -a if flip else a,
                    "bal": cents(r[bal]) if bal is not None else None, "file": os.path.basename(path), "line": n})
    if not got:
        die("no transactions could be read from %s. If dates are day first, add --dayfirst." % path)
    return got, skipped


def balance_check(rows):
    """Walk the bank's own running balance. Returns (usable, number of breaks)."""
    b = [r for r in rows if r["bal"] is not None]
    if len(b) < 3 or len(b) != len(rows):
        return False, 0
    up = sum(y["bal"] - x["bal"] != y["amt"] for x, y in zip(b, b[1:]))
    down = sum(x["bal"] - y["bal"] != x["amt"] for x, y in zip(b, b[1:]))
    return True, min(up, down)


def load_rules(path):
    out = []
    with open(path, newline="", encoding="utf-8-sig") as f:
        for r in csv.DictReader(f):
            k = (r.get("keyword") or "").strip().upper()
            c = (r.get("category") or "").strip()
            if not k:
                continue
            if c not in ALL:
                die("%s: %r is not a category. Use one of: %s" % (path, c, "; ".join(ALL)))
            out.append((re.compile(r"(?<![A-Z0-9])%s(?![A-Z])" % re.escape(k)) if k[-1].isalnum() else
                        re.compile(re.escape(k)), k, c, (r.get("sure") or "yes").strip().lower(),
                        (r.get("question") or "").strip()))
    return out


def sort_rows(rows, rules):
    for r in rows:
        r.update(cat="ASK ME", sure="check", key=r["desc"].upper(), q="What was this for?")
        for rx, k, c, sure, q in rules:
            if rx.search(r["desc"].upper()):
                r.update(cat=c, sure="yes" if sure.startswith("y") else "check", key=k, q=q)
                break
        # money back from a vendor lowers that cost, it is not a sale
        if r["amt"] > 0 and r["cat"] in COSTS:
            r.update(sure="check", key=r["key"] + " REFUND",
                     q="Money came back from a vendor. Counted as a refund that lowers the cost. Right?")
        if r["amt"] < 0 and r["cat"] in INCOME:
            r.update(cat="ASK ME", sure="check", key=r["key"] + " MONEY OUT",
                     q="Money went out to a place that normally pays you. Refund to a customer? Dispute? Something you bought?")
        # one question per person when money moves between people
        if re.match(r"(ZELLE|VENMO|CASH APP)", r["key"]):
            r["key"] = re.sub(r"[\s#*]*\d[\w]*$", "", r["desc"].upper())


def span(items):
    if len(items) <= 6:
        return "; ".join("%s %s %s" % (MONTHS[r["date"].month], r["date"].day, usd(r["amt"])) for r in items)
    return "%d charges or deposits, %s to %s" % (len(items), items[0]["date"], items[-1]["date"])


def build_checks(rows):
    """Each check: (dollars, title, detail, question, what changes)"""
    out = []
    # 1. the same thing twice
    seen = collections.defaultdict(list)
    for r in rows:
        seen[(r["desc"].upper(), r["amt"])].append(r)
    twins = set()
    for items in seen.values():
        for a, b in zip(items, items[1:]):
            gap = (b["date"] - a["date"]).days
            if abs(a["amt"]) >= (1000 if gap == 0 else 10000) and gap <= 3:
                twins.add(id(b))
                other = a["file"] != b["file"]
                out.append((abs(b["amt"]), "Possible double charge: " + b["desc"] if b["amt"] < 0 else
                            "Possible double deposit: " + b["desc"],
                            "%s and %s, %s each%s" % (a["date"], b["date"], usd(b["amt"]),
                                                      " (in two different files)" if other else ""),
                            "Do you have two receipts? If you only bought once, ask the store or the bank for one back."
                            if b["amt"] < 0 else "Were these two separate payments?",
                            "Both are counted for now. If one is a mistake, profit goes %s %s."
                            % ("up" if b["amt"] < 0 else "down", usd(abs(b["amt"])))))
    # 2. things only the owner knows, one question per vendor
    groups = collections.defaultdict(list)
    for r in rows:
        if r["sure"] != "yes":
            groups[(r["key"], r["cat"], r["q"])].append(r)
    for (key, cat, q), items in groups.items():
        t = sum(r["amt"] for r in items)
        if cat in INCOME:
            eff = "Counted as %s. If it is not customer money, profit goes down %s." % (cat.lower(), usd(t))
        elif cat in COSTS and t < 0:
            eff = "Counted as a business cost (%s). If it is personal, profit goes up %s." % (cat, usd(-t))
        elif cat in COSTS:
            eff = "Counted as money back on %s." % cat
        elif cat.startswith("Personal"):
            eff = "Left out of profit. Any part that was for the business lowers profit, up to %s." % usd(-t)
        elif cat == "ASK ME":
            eff = "Not in profit at all yet. It is %s waiting for an answer." % usd(abs(t))
        else:
            eff = "Left out of profit as: %s. If it is really a cost or a sale, profit moves by up to %s." % (
                cat, usd(abs(t)))
        names = sorted({r["desc"] for r in items})
        out.append((abs(t), names[0] if len(names) == 1 else key.title() + " (%d lines)" % len(items),
                    span(items), q, eff))
    # 3. prices that went up, 4. odd sized charges
    repeats = []
    by = collections.defaultdict(list)
    for r in rows:
        if r["amt"] < 0 and id(r) not in twins:
            by[r["desc"].upper()].append(r)
    for items in by.values():
        months = [(r["date"].year, r["date"].month) for r in items]
        days = [r["date"].day for r in items]
        steady = len(items) >= 3 and len(set(months)) == len(items) and max(days) - min(days) <= 4
        a = [-r["amt"] for r in items]
        if steady and max(a) <= 2 * min(a):
            repeats.append((items[-1]["desc"], items[-1]["cat"], a[0], a[-1], len(a)))
            if a[-1] > a[0]:
                up = next(r for r in items if -r["amt"] > a[0])
                out.append(((a[-1] - a[0]) * 12, "Price went up: " + items[-1]["desc"],
                            "%s a month, then %s from %s" % (usd(a[0]), usd(a[-1]), up["date"]),
                            "Did you know? Is it still worth it?",
                            "That is %s more a year. Profit is already counting the new price." % usd(
                                (a[-1] - a[0]) * 12)))
        elif len(a) >= 5:
            mid = statistics.median(a)
            for r in items:
                if -r["amt"] > 3 * mid and -r["amt"] >= 20000:
                    out.append((-r["amt"], "Bigger than normal: " + r["desc"],
                                "%s %s, and the usual is about %s" % (r["date"], usd(r["amt"]), usd(int(mid))),
                                "What was this one for?", "Already counted under %s." % r["cat"]))
    # 5. rules a beginner misses
    gas = -sum(r["amt"] for r in rows if r["cat"] == "Gas and vehicle")
    if gas > 0:
        out.append((gas, "Gas, all of it", "%s over the whole file" % usd(gas),
                    "Does your accountant use the mileage rate for your truck?",
                    "If yes, gas cannot also be counted at tax time. It is one or the other. Keep the mileage log either way."))
    if any(re.search(r"STRIPE|SQUARE|SQ \*|PAYPAL|SHOPIFY", r["desc"].upper()) and r["cat"] == "Sales" for r in rows):
        t = sum(r["amt"] for r in rows if r["cat"] == "Sales" and re.search(r"STRIPE|SQUARE|SQ \*|PAYPAL|SHOPIFY",
                                                                            r["desc"].upper()))
        out.append((0, "Card deposits land after the fee comes out", "%s in card deposits" % usd(t),
                    "Can you download the fee report from the card company?",
                    "Real sales are higher than the deposits and the fee is a cost you can count. Profit stays the same, "
                    "but a 1099-K will show the bigger number."))
    for r in rows:
        if r["amt"] <= -250000 and r["cat"] in COSTS and r["cat"] not in ("Rent", "Payroll", "Insurance"):
            out.append((-r["amt"], "Big purchase: " + r["desc"], "%s %s" % (r["date"], usd(r["amt"])),
                        "Is this a tool or machine that lasts for years?",
                        "Over $2,500 it may have to be written off a special way. Ask your accountant."))
    out.sort(key=lambda x: -x[0])
    repeats.sort(key=lambda x: -x[3])
    return out, repeats


def read_sales(path, dayfirst):
    rows = table(path)
    h = rows[0]
    d, p = find(h, "date", "job date", "invoice date"), find(h, "price", "total", "amount", "sale")
    if d is None or p is None:
        die("%s needs a date column and a price column. Headers found: %s" % (path, ", ".join(h)))
    out, bad = collections.Counter(), 0
    for r in rows[1:]:
        when, a = (date(r[d], dayfirst), cents(r[p])) if len(r) > max(d, p) else (None, None)
        if when and a is not None:
            out[when.strftime("%Y-%m")] += a
        elif any(c.strip() for c in r):
            bad += 1
    return out, bad


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("files", nargs="+")
    ap.add_argument("--out", default="books.xlsx")
    ap.add_argument("--name", default="My business")
    ap.add_argument("--rules")
    ap.add_argument("--sales")
    ap.add_argument("--start")
    ap.add_argument("--end")
    ap.add_argument("--flip", action="store_true")
    ap.add_argument("--dayfirst", action="store_true")
    a = ap.parse_args()

    rows, skipped, ties = [], [], []
    for f in a.files:
        got, skip = read_statement(f, a.flip, a.dayfirst)
        ok, breaks = balance_check(got)
        if ok:
            ties.append(("Bank's running balance in " + os.path.basename(f),
                         "matches on every line" if not breaks else "breaks in %d place(s). A row is missing or changed." % breaks,
                         not breaks))
        rows += got
        skipped += skip
    rows.sort(key=lambda r: (r["date"], r["file"], r["line"]))
    if sum(r["amt"] > 0 for r in rows) > 4 * sum(r["amt"] < 0 for r in rows) and not a.flip:
        print("WARNING: almost everything is a plus number. If this is a card export, run again with --flip.")
    rules = (load_rules(a.rules) if a.rules else []) + load_rules(
        os.path.join(HERE, "..", "references", "vendor-rules.csv"))
    sort_rows(rows, rules)
    checks, repeats = build_checks(rows)

    months = []
    y, m = rows[0]["date"].year, rows[0]["date"].month
    while (y, m) <= (rows[-1]["date"].year, rows[-1]["date"].month):
        months.append("%d-%02d" % (y, m))
        y, m = (y + 1, 1) if m == 12 else (y, m + 1)
    total = collections.Counter()
    for r in rows:
        total[(r["cat"], r["date"].strftime("%Y-%m"))] += r["amt"]
    last = 4 + len(rows)
    A, C, M = ("Transactions!$%s$5:$%s$%d" % (x, x, last) for x in "DEB")

    # --- Profit page. Every number is a live formula on the Transactions page.
    nm = len(months)
    P = [[{"v": a.name, "s": "title"}],
         [{"v": "Profit by month, from the bank file. %s to %s. Change a category on the Transactions page and this "
                "page updates itself." % (rows[0]["date"], rows[-1]["date"]), "s": "note"}], [],
         [{"v": "", "s": "head"}] + [{"v": x, "s": "headr"} for x in months] + [{"v": "Total", "s": "headr"}]]

    def line(cat, sign):
        n = len(P) + 1
        vals = [sign * total[(cat, mo)] / 100 + 0.0 for mo in months]
        P.append([cat] + [{"v": v, "s": "money", "f": "%sSUMIFS(%s,%s,$A%d,%s,%s$4)" % (
            "-" if sign < 0 else "", A, C, n, M, col(i + 2))} for i, v in enumerate(vals)]
                 + [{"v": round(sum(vals), 2), "s": "bold", "f": "SUM(B%d:%s%d)" % (n, col(nm + 1), n)}])
        return vals

    def summed(label, first, end, got, style="total"):
        sums = [round(sum(v[i] for v in got), 2) for i in range(nm)]
        P.append([{"v": label, "s": "totallabel"}] + [{"v": s, "s": style, "f": "SUM(%s%d:%s%d)" % (
            col(i + 2), first, col(i + 2), end)} for i, s in enumerate(sums + [round(sum(sums), 2)])])
        return sums, len(P)

    P.append([{"v": "Money in from the business", "s": "group"}] + [{"v": "", "s": "group"}] * (nm + 1))
    f0 = len(P) + 1
    inc, ri = summed("Total money in", f0, f0 + len(INCOME) - 1, [line(c, 1) for c in INCOME])
    P.append([])
    P.append([{"v": "What it cost to run", "s": "group"}] + [{"v": "", "s": "group"}] * (nm + 1))
    f1 = len(P) + 1
    cost, rc = summed("Total costs", f1, f1 + len(COSTS) - 1, [line(c, -1) for c in COSTS])
    P.append([])
    prof = [round(i - c, 2) for i, c in zip(inc, cost)]
    P.append([{"v": "PROFIT", "s": "biglabel"}] + [{"v": v, "s": "big", "f": "%s%d-%s%d" % (
        col(i + 2), ri, col(i + 2), rc)} for i, v in enumerate(prof + [round(sum(prof), 2)])])
    rp = len(P)
    P.append([{"v": "What you keep from each dollar", "s": "note"}] + [
        {"v": (p / i if i else 0), "s": "pct", "f": "IF(%s%d=0,0,%s%d/%s%d)" % (col(n), ri, col(n), rp, col(n), ri)}
        for n, (p, i) in enumerate(zip(prof + [sum(prof)], inc + [sum(inc)]), 2)])
    P.append([{"v": "Before income tax and before paying yourself. A best guess until the Check these page is answered.",
               "s": "note"}])
    P.append([])
    P.append([{"v": "Not part of profit", "s": "group"}] + [{"v": "", "s": "group"}] * (nm + 1))
    f2 = len(P) + 1
    outside, ro = summed("Total not part of profit", f2, f2 + len(OUTSIDE) - 1, [line(c, 1) for c in OUTSIDE])
    P.append([{"v": "Change in the bank (profit plus the line above)", "s": "totallabel"}] + [
        {"v": round(v, 2), "s": "total", "f": "%s%d+%s%d" % (col(i + 2), rp, col(i + 2), ro)}
        for i, v in enumerate([x + z for x, z in zip(prof + [sum(prof)], outside + [sum(outside)])])])
    rb = len(P)

    # --- Sales vs bank
    S, gaps = None, []
    if a.sales:
        sold, bad = read_sales(a.sales, a.dayfirst)
        S = [[{"v": "Your job list against the bank", "s": "title"}],
             [{"v": "Jobs can be paid in a different month, so small gaps are normal. Big ones are not.", "s": "note"}],
             [], [{"v": x, "s": "head"} for x in ("Month", "Jobs on your list", "Sales in the bank", "Gap",
                                                  "What to look for")]]
        for i, mo in enumerate(months):
            b, j = round(inc[i] * 100) - total[("Other income", mo)], sold[mo]
            gap = b - j
            big = abs(gap) > max(50000, 0.15 * max(b, j))
            why = "" if not big else ("More came in than the job list shows. Jobs missing from the list, deposits for "
                                      "later jobs, or money that is not sales." if gap > 0 else
                                      "Less came in than the job list shows. Unpaid jobs, cash not deposited, or money "
                                      "going to another account.")
            if big:
                gaps.append((mo, j, b, gap))
            n = len(S) + 1
            S.append([mo, {"v": j / 100, "s": "money"}, {"v": b / 100, "s": "money", "f": "Profit!%s%d" % (
                col(i + 2), f0)}, {"v": gap / 100, "s": "total", "f": "C%d-B%d" % (n, n)}, {"v": why, "s": "wrap"}])
        if bad:
            S.append([{"v": "%d rows on the job list could not be read." % bad, "s": "flag"}])
        short = sum(j for _, j, b, g in gaps if g > 0), sum(b for _, j, b, g in gaps if g > 0)
        if short[1]:
            names = ", ".join("%s (%s)" % (mo, usd(g)) for mo, j, b, g in gaps if g > 0)
            checks.append((short[1] - short[0], "The bank shows more sales than your job list",
                           "%s. Biggest gaps: %s" % ("Jobs vs bank page", names),
                           "Are jobs missing from the list? Or is some of this money not from customers?",
                           "If %s of those deposits is not sales, profit is too high by that much."
                           % usd(short[1] - short[0])))
        under = [(mo, -g) for mo, j, b, g in gaps if g < 0]
        if under:
            checks.append((sum(g for _, g in under), "Your job list shows more than the bank got",
                           ", ".join("%s (%s)" % (mo, usd(g)) for mo, g in under),
                           "Who has not paid? Was any of it cash?", "Profit is not counting this money."))
        checks.sort(key=lambda x: -x[0])

    # --- Check these
    K = [[{"v": "Check these", "s": "title"}],
         [{"v": "Biggest dollars first. Type your answer in the yellow column. Then fix the category on the "
                "Transactions page, or send this back and Claude does it.", "s": "note"}], [],
         [{"v": x, "s": "head"} for x in ("#", "What", "Where it is", "Dollars", "Question for you",
                                           "What it changes", "Your answer")]]
    for i, (d, t, w, q, e) in enumerate(checks, 1):
        K.append([{"v": i, "s": "int"}, {"v": t, "s": "wrap"}, {"v": w, "s": "wrap"}, {"v": d / 100, "s": "money"},
                  {"v": q, "s": "wrap"}, {"v": e, "s": "wrap"}, {"v": "", "s": "input"}])
    # --- Every month
    R = [[{"v": "What you pay every month", "s": "title"}],
         [{"v": "Found by looking for the same name once a month for 3 months or more.", "s": "note"}], [],
         [{"v": x, "s": "head"} for x in ("Who", "Category", "Was", "Now", "A year at this price", "Times seen")]]
    for d, c, was, now, n in repeats:
        r = len(R) + 1
        R.append([d, c, {"v": was / 100, "s": "money"}, {"v": now / 100, "s": "money" if now <= was else "flag"},
                  {"v": now * 12 / 100, "s": "money", "f": "D%d*12" % r}, {"v": n, "s": "int"}])
        if now > was:
            R[-1][3] = {"v": now / 100, "s": "total"}
    # --- Transactions
    T = [[{"v": "Transactions", "s": "title"}],
         [{"v": "Every line from the bank, nothing left out. Column E is yours to change.", "s": "note"}], [],
         [{"v": x, "s": "head"} for x in ("Date", "Month", "Description", "Amount", "Category", "Sure?", "Note",
                                           "File and row")]]
    for r in rows:
        T.append([r["date"], r["date"].strftime("%Y-%m"), r["desc"], {"v": r["amt"] / 100, "s": "money"}, r["cat"],
                  {"v": r["sure"], "s": "flag" if r["sure"] != "yes" else "plain"},
                  r["q"] if r["sure"] != "yes" else "", "%s row %d" % (r["file"], r["line"])])
    # --- Totals tie
    tin, tout = sum(r["amt"] for r in rows if r["amt"] > 0), sum(r["amt"] for r in rows if r["amt"] < 0)
    booked = round((sum(prof) + sum(outside)) * 100)
    X = [[{"v": "Do the totals tie?", "s": "title"}], [],
         [{"v": "Check", "s": "head"}, {"v": "Amount", "s": "head"}],
         ["Lines read from the file", {"v": len(rows), "s": "int", "f": "COUNTA(Transactions!$C$5:$C$%d)" % last}],
         ["Money in", {"v": tin / 100, "s": "money", "f": 'SUMIF(%s,">0")' % A}],
         ["Money out", {"v": tout / 100, "s": "money", "f": 'SUMIF(%s,"<0")' % A}],
         ["Net from the bank file (fixed number from the file itself)", {"v": (tin + tout) / 100, "s": "money"}],
         ["Net from the Profit page (profit plus everything not in profit)",
          {"v": booked / 100, "s": "money", "f": "Profit!%s%d" % (col(nm + 2), rb)}],
         [{"v": "Difference (has to be zero)", "s": "biglabel"},
          {"v": (tin + tout - booked) / 100, "s": "big", "f": "ROUND(B7-B8,2)"}],
         [{"v": "Answer", "s": "totallabel"}, {"v": "Ties" if tin + tout == booked else "DOES NOT TIE", "s": "good",
                                               "f": 'IF(B9=0,"Ties","DOES NOT TIE")'}], []]
    good = tin + tout == booked
    if a.start and a.end:
        s, e = cents(a.start), cents(a.end)
        diff = s + tin + tout - e
        ties.append(("Opening %s plus everything equals closing %s" % (usd(s), usd(e)),
                     "matches" if not diff else "off by %s. Rows are missing or extra." % usd(diff), not diff))
    if not ties:
        X.append(["Opening and closing balance", {"v": "Not checked. The file has no balances. Compare with the "
                                                       "statement's own totals.", "s": "wrap"}])
    for t, msg, ok in ties:
        good = good and ok
        X.append([t, {"v": msg, "s": "good" if ok else "flag"}])
    if skipped:
        good = False
        X += [[], [{"v": "Rows that could not be read. They are NOT in the totals.", "s": "flag"}]]
        X += [["%s row %d" % (f, n), {"v": t, "s": "wrap"}] for f, n, t in skipped]
    book = Book()
    book.sheet("Profit", P, [46] + [13] * nm + [14], freeze=4, onepage=True)
    book.sheet("Check these", K, [5, 34, 34, 13, 44, 44, 30], freeze=4, landscape=True)
    book.sheet("Every month", R, [34, 28, 12, 12, 20, 11], freeze=4)
    if S:
        book.sheet("Jobs vs bank", S, [12, 18, 18, 14, 60], freeze=4)
    book.sheet("Transactions", T, [12, 10, 36, 13, 28, 8, 60, 22], freeze=4, filter_row=4, landscape=True,
               dropdown=("E5:E%d" % last, "Categories!$A$3:$A$%d" % (2 + len(ALL))))
    book.sheet("Totals tie", X, [64, 44])
    book.sheet("Categories", [[{"v": "Categories", "s": "title"}], []] + [
        [c, "Money in" if c in INCOME else "Business cost" if c in COSTS else "Not part of profit"] for c in ALL],
               [34, 24])
    book.save(a.out)

    print("Saved", a.out)
    print("%d lines, %s to %s" % (len(rows), rows[0]["date"], rows[-1]["date"]))
    print("Money in %s, money out %s, net %s" % (usd(tin), usd(tout), usd(tin + tout)))
    print("TOTALS:", "TIE" if good else "DO NOT TIE. Read the 'Totals tie' page before showing this to anyone.")
    for t, msg, ok in ties:
        print("  %s: %s" % (t, msg))
    for s in skipped:
        print("  could not read %s row %d: %s" % s)
    print("Month     in          costs       profit")
    for i, mo in enumerate(months):
        print("%s %11s %11s %11s" % (mo, usd(round(inc[i] * 100)), usd(round(cost[i] * 100)), usd(round(prof[i] * 100))))
    print("Total   %11s %11s %11s" % tuple(usd(round(sum(x) * 100)) for x in (inc, cost, prof)))
    unknown = collections.Counter()
    for r in rows:
        if r["cat"] == "ASK ME":
            unknown[r["desc"]] += r["amt"]
    if unknown:
        print("Not sorted. Add a rule for the ones you can tell, leave the rest for the owner:")
        for k, v in unknown.items():
            print("  %s  %s" % (k, usd(v)))
    print("Check these, biggest first:")
    for i, (d, t, w, q, e) in enumerate(checks, 1):
        print("  %d. %s | %s | %s" % (i, t, w, e))
    for mo, j, b, g in gaps:
        print("Jobs vs bank %s: job list %s, bank %s, gap %s" % (mo, usd(j), usd(b), usd(g)))


if __name__ == "__main__":
    main()
