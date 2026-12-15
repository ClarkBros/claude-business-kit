#!/usr/bin/env python3
"""Bank export in, budget workbook out.

First time:   python3 budget.py build statement.csv --out budget.xlsx --goal 500
Each month:   python3 budget.py update budget.xlsx new-month.csv
Just look:    python3 budget.py read statement.csv

Options:
  --goal N          dollars you want left over each month
  --rules FILE      extra "keyword,category" lines that beat the built-in ones
  --flip            the file shows spending as positive numbers (common on credit cards)
  --day-first       dates are day/month/year
  --currency SIGN   default $

Reads CSV, TSV, OFX and QFX. Needs openpyxl for the workbook. Without it, it
writes plain CSV files instead and says so. Uses LibreOffice, if it is
installed, to work out every formula and check for errors.
"""
import argparse, csv, io, os, re, shutil, subprocess, sys, tempfile, zipfile
from collections import Counter, defaultdict
from datetime import date, datetime

HERE = os.path.dirname(os.path.abspath(__file__))

# name, kind, the most it is fair to suggest cutting
CATEGORIES = [
    ("Income", "Money in", 0), ("Housing", "Bill", 0), ("Utilities", "Bill", 0),
    ("Phone and internet", "Bill", 0), ("Insurance", "Bill", 0), ("Loan payments", "Bill", 0),
    ("Subscriptions", "Subscription", 0), ("Groceries", "Need", .10), ("Gas and car", "Need", .10),
    ("Getting around", "Need", .10), ("Health", "Need", 0), ("Kids and school", "Need", 0),
    ("Pets", "Need", 0), ("Home and tools", "Need", 0), ("Eating out", "Want", .40),
    ("Fun", "Want", .40), ("Shopping", "Want", .35), ("Cash taken out", "Want", .30),
    ("Bank fees", "Want", 1.0), ("Not sorted yet", "Sort these", 0), ("Moved money", "Not counted", 0)]
KIND = {c: k for c, k, _ in CATEGORIES}
CAP = {c: p for c, _, p in CATEGORIES}
SPEND = [c for c, k, _ in CATEGORIES if k not in ("Money in", "Not counted")]


def die(msg):
    sys.exit("STOPPED: " + msg)


# ---------- reading ----------

def read_text(path):
    raw = open(path, "rb").read()
    if raw[:2] == b"PK" or raw[:4] == b"%PDF":
        die(f"{path} is a spreadsheet or PDF, not a text export. Download the CSV version from the bank.")
    for enc in ("utf-8-sig", "utf-16" if raw[:2] in (b"\xff\xfe", b"\xfe\xff") else "utf-8", "cp1252"):
        try:
            return raw.decode(enc)
        except UnicodeDecodeError:
            pass
    return raw.decode("latin-1")


def to_amount(s):
    s = (s or "").strip()
    if not s:
        return None
    neg = s.startswith("(") or s.endswith("-") or "-" in s[:2] or s.upper().endswith("DR") or "−" in s
    s = re.sub(r"[^\d.,]", "", s)
    if not re.search(r"\d", s):
        return None
    if re.search(r",\d{2}$", s):            # 1.234,56
        s = s.replace(".", "").replace(",", ".")
    else:
        s = s.replace(",", "")
    try:
        v = float(s)
    except ValueError:
        return None
    return -v if neg else v


def date_parts(s):
    s = (s or "").strip().split(" ")[0] if re.match(r"\s*\d", s or "") else (s or "").strip()
    m = re.match(r"^(\d{4})[-/.](\d{1,2})[-/.](\d{1,2})", s)
    if m:
        return "ymd", tuple(map(int, m.groups()))
    m = re.match(r"^(\d{1,2})[-/.](\d{1,2})[-/.](\d{2,4})$", s)
    if m:
        a, b, y = map(int, m.groups())
        return "amb", (a, b, y + 2000 if y < 100 else y)
    for f in ("%b %d, %Y", "%d %b %Y", "%d-%b-%Y", "%B %d, %Y", "%Y%m%d", "%d-%b-%y"):
        try:
            d = datetime.strptime(s, f)
            return "ymd", (d.year, d.month, d.day)
        except ValueError:
            pass
    return None


def parse_ofx(text):
    rows = []
    for blk in re.findall(r"<STMTTRN>(.*?)(?=</STMTTRN>|<STMTTRN>|</BANKTRANLIST>)", text, re.S | re.I):
        def tag(t):
            m = re.search(rf"<{t}>([^<\r\n]*)", blk, re.I)
            return m.group(1).strip() if m else ""
        d, a = tag("DTPOSTED")[:8], to_amount(tag("TRNAMT"))
        name = " ".join(x for x in (tag("NAME"), tag("MEMO")) if x)
        if len(d) == 8 and a is not None:
            rows.append((date(int(d[:4]), int(d[4:6]), int(d[6:])), name, a))
    return rows


def load(path, flip=False, day_first=False):
    """Returns (rows, notes). A row is (date, description, amount); spending is negative."""
    if not os.path.exists(path):
        die(f"can't find {path}")
    text, notes = read_text(path), []
    if "<STMTTRN>" in text.upper():
        rows = parse_ofx(text)
        if flip:
            rows = [(d, n, -a) for d, n, a in rows]
        return rows, notes
    head = "\n".join(text.splitlines()[:30])
    delim = max([",", ";", "\t", "|"], key=head.count)
    table = [r for r in csv.reader(io.StringIO(text), delimiter=delim) if any(c.strip() for c in r)]
    if not table:
        die("the file is empty")

    hi = None
    for i, r in enumerate(table[:25]):
        low = [c.strip().lower() for c in r]
        if any(re.search(r"date|datum|fecha|data", c) for c in low) and any(re.search(r"amount|debit|credit|withdraw|deposit|paid|money|value|betrag|importe|montant|bedrag|valor", c) for c in low):
            hi = i
            break
    amt = deb = cre = typ = None
    if hi is not None:
        low = [c.strip().lower() for c in table[hi]]

        def find(*pats):
            for p in pats:
                for i, c in enumerate(low):
                    if re.search(p, c):
                        return i
            return None
        dcol = find(r"^transaction date", r"^date$", r"^trans.*date", r"date|datum|fecha|data")
        desc = find(r"^description$", r"desc", r"payee", r"merchant", r"^name$", r"narrat", r"detail", r"memo", r"concepto|verwendung|beschreib|libell|omschrijving", r"reference")
        amt = find(r"^amount$", r"^amount", r"amount(?!.*balance)", r"^value$", r"betrag|importe|montant|bedrag|valor")
        deb = find(r"^debit", r"withdraw", r"paid out", r"money out")
        cre = find(r"^credit(?! card)", r"deposit", r"paid in", r"money in")
        typ = find(r"^type$", r"transaction type", r"debit/credit", r"^cr/dr$", r"credit debit")
        if deb is not None and cre is not None and deb != cre:
            amt = None
        body = table[hi + 1:]
        if desc is None:
            die("no description column found. Headers seen: " + ", ".join(table[hi]))
    else:
        body, width = table, max(map(len, table))
        sample = [r for r in table if len(r) == width][:20]
        dcol = next((i for i in range(width) if all(date_parts(r[i]) for r in sample)), None)
        amt = next((i for i in range(width) if i != dcol and all(re.fullmatch(r"[-+($]*[\d,]*\.\d\d\)?", r[i].strip()) for r in sample)), None)
        if dcol is None or amt is None:
            die("can't tell which columns are the date and the amount. Add a header line: Date,Description,Amount")
        desc = max((i for i in range(width) if i not in (dcol, amt)), key=lambda i: sum(len(r[i]) for r in sample))
        notes.append("The file had no header row, so the columns were worked out from the data.")

    raw, skipped = [], []
    for r in body:
        r = r + [""] * (len(table[hi or 0]) - len(r))
        dp = date_parts(r[dcol])
        if amt is not None:
            v = to_amount(r[amt])
            if v is not None and typ is not None and v > 0 and re.search(r"debit|^dr|withdraw|sale|purchase|fee", r[typ], re.I):
                v = -v
                r.append("typed")
        else:
            d, c = to_amount(r[deb]), to_amount(r[cre])
            v = None if d is None and c is None else (abs(c) if c else 0) - (abs(d) if d else 0)
        if not dp or v is None:
            skipped.append(" | ".join(x for x in r if x)[:80])
            continue
        raw.append((dp, re.sub(r"\s+", " ", r[desc]).strip() or "(no description)", v))
    if not raw:
        die("no rows could be read")
    amb = [p for k, p in (x[0] for x in raw) if k == "amb"]
    if amb and not day_first:
        if any(a > 12 for a, _, _ in amb):
            day_first = True
            notes.append("Dates were read as day/month/year because some first numbers are over 12.")
        elif not any(b > 12 for _, b, _ in amb):
            notes.append("CHECK: the dates could be month/day or day/month. Read as month/day. Use --day-first if that is wrong.")
    rows = []
    for (k, p), n, v in raw:
        try:
            d = date(*p) if k == "ymd" else date(p[2], p[1], p[0]) if day_first else date(p[2], p[0], p[1])
        except ValueError:
            skipped.append(f"{p} {n}")
            continue
        rows.append((d, n, round(-v if flip else v, 2)))
    if skipped:
        notes.append(f"{len(skipped)} line(s) had no usable date or amount and were left out: " + "; ".join(skipped[:5]))
    pos = sum(1 for r in rows if r[2] > 0)
    if pos > .75 * len(rows) and len(rows) > 8 and not flip:
        notes.append("CHECK: most amounts are positive. If this is a credit card file, run again with --flip.")
    return sorted(rows, key=lambda r: r[0]), notes


# ---------- sorting ----------

def merchant(desc):
    s = re.sub(r"[#*].*$", "", desc.upper()) if not re.match(r"^(TST|SQ|PADDLE|PAYPAL|PP)", desc.upper()) else desc.upper()
    s = re.sub(r"\b[\dX-]*\d[\dX-]*\b", " ", s)
    s = re.sub(r"[^A-Z&'.+/ *-]", " ", s)
    return " ".join(s.split()[:4]).strip(" -*") or desc.upper()[:20]


def load_rules(path, strict=False):
    out = []
    with open(path, encoding="utf-8-sig") as f:
        for r in csv.reader(f):
            if len(r) >= 2 and r[0].strip().lower() != "keyword" and r[0].strip():
                c = r[1].strip()
                if c not in KIND:
                    if strict:
                        die(f"'{c}' is not a category. Use one of: " + ", ".join(KIND))
                    continue
                out.append((r[0].strip().upper(), c))
    return sorted(out, key=lambda x: -len(x[0]))


def make_sorter(extra=(), learned=None):
    base = load_rules(os.path.join(HERE, "rules.csv"))
    learned = learned or {}

    def hit(rules, u):
        for k, c in rules:
            pat = r"(?<![A-Z])" + re.escape(k) + (r"(?![A-Z])" if len(k) <= 5 and k[-1].isalpha() else "")
            if re.search(pat, u):
                return c

    def sort(desc, amount):
        u = desc.upper()
        c = hit(extra, u) or learned.get(merchant(desc)) or hit(base, u)
        if c == "Income" and amount < 0:
            c = None
        if not c:
            c = "Not sorted yet"
        return c
    return sort


def month(d):
    return date(d.year, d.month, 1)


def months_between(a, b):
    out = []
    while a <= b:
        out.append(a)
        a = date(a.year + a.month // 12, a.month % 12 + 1, 1)
    return out


def full_months(rows):
    first, last = rows[0][0], rows[-1][0]
    ms = months_between(month(first), month(last))
    full = {m: True for m in ms}
    if first.day > 7:
        full[ms[0]] = False
    if last.day < 24:
        full[ms[-1]] = False
    if not any(full.values()):
        full = {m: True for m in ms}
    return full


def regulars(rows):
    """Charges that come once a month at about the same time for about the same money."""
    g = defaultdict(list)
    for r in rows:
        if r[2] < 0 and r[3] != "Moved money":
            g[merchant(r[1])].append(r)
    last, out = rows[-1][0], []
    for k, v in g.items():
        per = Counter(month(r[0]) for r in v)
        if len(per) < 2 or max(per.values()) > 1:
            continue
        a = [-r[2] for r in v]
        days = [r[0].day for r in v]
        if max(days) - min(days) > 5 and max(days) - min(days) < 25:
            continue
        if min(a) <= 0 or max(a) / min(a) > 1.5 or (len(per) == 2 and max(a) / min(a) > 1.05):
            continue
        gap = (last - v[-1][0]).days
        out.append(dict(name=k.title(), key=k, cat=v[-1][3], first=a[0], now=a[-1], day=v[-1][0].day,
                        times=len(v), stopped=gap > 38, last=v[-1][0]))
    return sorted(out, key=lambda x: -x["now"])


def doubles(rows):
    """Same place, same amount, same day. Small flat-price repeats are left for the owner to judge."""
    c = Counter((r[0], r[1], r[2]) for r in rows if r[2] < 0)
    return [(d, n, a, k) for (d, n, a), k in c.items() if k > 1]


def averages(rows, full):
    fm = [m for m in full if full[m]]
    t = defaultdict(float)
    for d, _, a, c, *_ in rows:
        if month(d) in fm:
            t[c] += a if KIND[c] in ("Money in", "Not counted") else -a
    return {c: t[c] / len(fm) for c in KIND}


def suggest_limits(avg, goal):
    left = avg["Income"] - sum(avg[c] for c in SPEND)
    need = max(0, (goal or 0) - left)
    limits = {c: avg[c] for c in SPEND}
    # wants first, then needs, only as deep as the goal asks for
    for group in ([c for c in SPEND if KIND[c] == "Want"], [c for c in SPEND if KIND[c] == "Need" and CAP[c]]):
        room = sum(max(0, avg[c]) * CAP[c] for c in group)
        if need <= 0.5 or room <= 0:
            continue
        share = min(1, need / room)
        for c in group:
            limits[c] = avg[c] * (1 - CAP[c] * share)
        need -= room * share
    out = {}
    for c, v in limits.items():
        v = max(0, v)
        cut = v < avg[c] - .01
        out[c] = float(int(v // 5 * 5)) if cut else round(v + .499)
    return out


# ---------- workbook ----------

def build_book(rows, out, goal, cur, notes, kept=None):
    from openpyxl import Workbook
    from openpyxl.chart import BarChart, Reference
    from openpyxl.formatting.rule import FormulaRule
    from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
    from openpyxl.utils import get_column_letter as L
    from openpyxl.worksheet.datavalidation import DataValidation

    kept = kept or {}
    full = full_months(rows)
    for m, v in kept.get("full", {}).items():
        if m in full and m != max(full) and m != kept.get("last_month"):
            full[m] = v
    ms = list(full)
    avg = averages(rows, full)
    limits = suggest_limits(avg, goal)
    # "before" is the average of the months in the first build, worked out again each
    # time so that moving a charge to another category moves it here too
    base_to = kept.get("base_to") or max((m for m in full if full[m]))
    base = averages([x for x in rows if month(x[0]) <= base_to], {m: v for m, v in full.items() if m <= base_to})
    before = {c: round(base[c], 2) for c in KIND}
    if kept:
        for c in SPEND:
            limits[c] = round((before[c] or avg[c]) + .499)
        for c, v in list(kept["limits"].items()):
            was = kept["before"].get(c)
            if (was is None and v == 0) or (was is not None and abs(v - round(was + .499)) <= 1 and abs(was - before[c]) > 1):
                del kept["limits"][c]      # the old limit was only the old average, so let it move
    reg = regulars(rows)
    subs = [r for r in reg if r["cat"] == "Subscriptions" and not r["stopped"]]
    dup = doubles(rows)
    if subs:
        limits["Subscriptions"] = round(sum(x["now"] for x in subs) + .499)
    limits.update(kept.get("limits", {}))

    INK, RED, GREY, LINE = "1B1F27", "D4181F", "6B7280", "E3E5E9"
    F = "Calibri"
    f = lambda **k: Font(name=F, **{"size": 11, "color": INK, **k})
    fill = lambda c: PatternFill("solid", fgColor=c)
    thin = Border(bottom=Side(style="thin", color=LINE))
    money = f'"{cur}"#,##0;[Red]-"{cur}"#,##0;"-"'
    cents = f'"{cur}"#,##0.00;[Red]-"{cur}"#,##0.00;"-"'
    wb = Workbook()
    S = wb.active
    S.title = "Start here"
    B, P, G, T = (wb.create_sheet(n) for n in ("Budget", "Plan", "Regular charges", "Transactions"))
    for ws in wb:
        ws.sheet_view.showGridLines = False
        ws.sheet_properties.tabColor = RED if ws is S else INK

    def title(ws, t, sub):
        ws["A1"], ws["A2"] = t, sub
        ws["A1"].font, ws["A2"].font = f(size=20, bold=True), f(color=GREY)
        ws.row_dimensions[1].height = 30

    def header(ws, row, names, start=1):
        for i, n in enumerate(names):
            c = ws.cell(row, start + i, n)
            c.font, c.fill = f(bold=True, color="FFFFFF", size=10), fill(INK)
            c.alignment = Alignment(horizontal="left" if i == 0 or n in ("Kind", "Category") else "right", vertical="center", wrap_text=True)
        ws.row_dimensions[row].height = 30

    def inp(c):
        c.fill, c.font = fill("FFF8DB"), f(color="0B4FB3", bold=True)

    # Transactions
    title(T, "Every transaction", "Change a category in the yellow column and every other sheet updates.")
    header(T, 4, ["Date", "What the bank called it", "Amount", "Category", "Note"])
    T["B4"].alignment = T["D4"].alignment = T["E4"].alignment = Alignment(horizontal="left", vertical="center")
    for i, r in enumerate(rows, 5):
        d, n, a, c = r[:4]
        note = r[4] if len(r) > 4 else ""
        for j, v in enumerate((d, n, a, c, note), 1):
            x = T.cell(i, j, v)
            if j == 2 and isinstance(v, str):
                x.data_type = "s"
            x.font, x.border = f(size=10), thin
        T.cell(i, 1).number_format = "mmm d, yyyy"
        T.cell(i, 1).alignment = Alignment(horizontal="left")
        T.cell(i, 3).number_format = cents
        inp(T.cell(i, 4))
        T.cell(i, 4).font = f(size=10, color="0B4FB3")
    for c, w in zip("ABCDE", (14, 44, 14, 22, 34)):
        T.column_dimensions[c].width = w
    T.freeze_panes, T.auto_filter.ref = "A5", f"A4:E{4 + len(rows)}"
    cs = wb.create_sheet("Categories")
    for i, (c, k, _) in enumerate(CATEGORIES, 1):
        cs.cell(i, 1, c), cs.cell(i, 2, k)
    cs.sheet_state = "hidden"
    dv = DataValidation(type="list", formula1=f"Categories!$A$1:$A${len(CATEGORIES)}", allow_blank=False)
    T.add_data_validation(dv)
    dv.add(f"D5:D{len(rows) + 1000}")

    # Budget
    n = len(ms)
    cA, cL, cR, cN = n + 3, n + 4, n + 5, n + 6   # average, limit, latest, room
    title(B, "Budget", "Yellow cells are yours to change. Everything else works itself out.")
    header(B, 4, ["Category", "Kind"] + ms + ["Average month", "Your limit", "Latest month", "Room left"])
    for i in range(n):
        B.cell(4, 3 + i).number_format = "mmm yyyy"
    B.cell(5, 1, "Whole month in the file?").font = f(color=GREY, size=10)
    for i, m in enumerate(ms):
        x = B.cell(5, 3 + i, "yes" if full[m] else "no")
        inp(x)
        x.alignment = Alignment(horizontal="right")
    B.cell(5, cA, "uses the yes months").font = f(color=GREY, size=9)
    B.cell(5, cA).alignment = Alignment(horizontal="right")
    yn = DataValidation(type="list", formula1='"yes,no"')
    B.add_data_validation(yn)
    yn.add(f"C5:{L(2 + n)}5")
    flag = f"$C$5:${L(2 + n)}$5"

    def sumifs(cat, col, sign):
        return (f"={sign}SUMIFS(Transactions!$C$5:$C$20000,Transactions!$D$5:$D$20000,{cat},"
                f'Transactions!$A$5:$A$20000,">="&{col}$4,Transactions!$A$5:$A$20000,"<"&EDATE({col}$4,1))')

    def avgf(r):
        return f'=IFERROR(SUMIFS($C{r}:${L(2 + n)}{r},{flag},"yes")/COUNTIF({flag},"yes"),0)'

    used = sorted([c for c in SPEND if any(r[3] == c for r in rows)], key=lambda c: -avg[c])
    order = used + [c for c in SPEND if c not in used]
    where, r = {}, 6

    def line(r, name, kind, sign=None, total=None):
        B.cell(r, 1, name), B.cell(r, 2, kind)
        for i in range(n):
            c = L(3 + i)
            B.cell(r, 3 + i, sumifs(f"$A{r}", c, sign) if total is None else total.replace("#", c))
        B.cell(r, cA, avgf(r))
        for j in range(1, cN + 1):
            x = B.cell(r, j)
            x.font, x.border = f(bold=total is not None, color=INK if name in used or total or kind == "Money in" else "9AA0AA"), thin
            if j > 2:
                x.number_format = money
        B.cell(r, 2).font = f(color=GREY, size=10)
        where[name] = r

    line(6, "Income", "Money in", "")
    r0 = 7
    for k, c in enumerate(order):
        line(r0 + k, c, KIND[c], "-")
    r1 = r0 + len(order) - 1
    line(r1 + 1, "Total spent", "", total=f"=SUM(#{r0}:#{r1})")
    line(r1 + 2, "Left over", "", total=f"=#6-#{r1 + 1}")
    line(r1 + 4, "Moved money", "Not counted", "")
    B.cell(r1 + 4, 1).font = f(color=GREY)
    tot, left = r1 + 1, r1 + 2
    chk = r1 + 5
    B.cell(chk, 1, "Check (should be 0)").font = f(color=GREY, size=10)
    for i in range(n):
        c = L(3 + i)
        B.cell(chk, 3 + i, f'=ROUND(SUMIFS(Transactions!$C$5:$C$20000,Transactions!$A$5:$A$20000,">="&{c}$4,'
               f'Transactions!$A$5:$A$20000,"<"&EDATE({c}$4,1))-{c}{left}-{c}{r1 + 4},2)').number_format = "0.00"
        B.cell(chk, 3 + i).font = f(color=GREY, size=10)
    lat = L(2 + n)
    for k in range(r0, r1 + 1):
        c = B.cell(k, 1).value
        x = B.cell(k, cL, limits.get(c, 0))
        inp(x)
        x.number_format = money
        B.cell(k, cR, f"={lat}{k}")
        B.cell(k, cN, f"={L(cL)}{k}-{L(cR)}{k}")
    for j in (cL, cR, cN):
        B.cell(tot, j, f"=SUM({L(j)}{r0}:{L(j)}{r1})")
    B.cell(6, cR, f"={lat}6")
    B.cell(left, cR, f"={lat}{left}")
    for rr in (tot, left):
        for j in range(1, cN + 1):
            B.cell(rr, j).fill = fill("F3F4F6")
    rng = f"{L(cN)}{r0}:{L(cN)}{r1}"
    B.conditional_formatting.add(rng, FormulaRule(formula=[f"{L(cN)}{r0}<-0.5"], fill=fill("FDE3E4"), font=Font(color=RED, bold=True)))
    B.column_dimensions["A"].width, B.column_dimensions["B"].width = 25, 13
    for j in range(3, cN + 1):
        B.column_dimensions[L(j)].width = 13 if j < cA else 15
    B.freeze_panes = "C6"
    avgcol, limcol = L(cA), L(cL)

    # Regular charges
    title(G, "Charges that come every month", "Type yes next to anything you'll cancel. The Plan sheet adds it up. You do the canceling.")
    header(G, 4, ["Who", "Category", "Day", "When first seen", "Now", "A year at this price", "Price went up", "Cancel it?"])
    g0 = 5
    live = [x for x in reg if not x["stopped"]]
    live.sort(key=lambda x: (x["cat"] != "Subscriptions", -x["now"]))
    for i, x in enumerate(live, g0):
        for j, v in enumerate((x["name"], x["cat"], x["day"], x["first"], x["now"], f"=E{i}*12", f"=MAX(0,E{i}-D{i})",
                               kept.get("cancel", {}).get(x["name"], "no") if x["cat"] == "Subscriptions" else "bill"), 1):
            y = G.cell(i, j, v)
            y.font, y.border = f(), thin
            if j in (4, 5, 6, 7):
                y.number_format = cents
            if j > 2:
                y.alignment = Alignment(horizontal="right")
        if x["cat"] == "Subscriptions":
            inp(G.cell(i, 8))
        else:
            G.cell(i, 8).font = f(color=GREY)
    g1 = g0 + max(len(live), 1) - 1
    yn2 = DataValidation(type="list", formula1='"yes,no"')
    G.add_data_validation(yn2)
    if subs:
        yn2.add(f"H{g0}:H{g0 + len(subs) - 1}")
    G.conditional_formatting.add(f"G{g0}:G{g1}", FormulaRule(formula=[f"G{g0}>0"], fill=fill("FDE3E4"), font=Font(color=RED, bold=True)))
    for j, v in ((1, "Subscriptions only"), (5, f'=SUMIF(B{g0}:B{g1},"Subscriptions",E{g0}:E{g1})'),
                 (6, f'=SUMIF(B{g0}:B{g1},"Subscriptions",F{g0}:F{g1})')):
        x = G.cell(g1 + 2, j, v)
        x.font, x.number_format = f(bold=True), cents
    if not live:
        G.cell(5, 1, "Nothing repeated monthly yet. This needs at least two months of data.").font = f(color=GREY)
    for c, w in zip("ABCDEFGH", (30, 20, 8, 15, 12, 18, 14, 12)):
        G.column_dimensions[c].width = w
    G.freeze_panes = "A5"

    # Plan
    title(P, "The plan", "What to spend less on so the goal works.")
    cuttable = [c for c in order if KIND[c] in ("Want", "Need") and before.get(c, 0) > 0]
    rowsP = [("I want this left over every month", goal or 0, True),
             ("Left over before the plan, average month", round(before["Income"] - sum(before[c] for c in SPEND), 2), False),
             ("So I need to find", "=MAX(0,B4-B5)", False),
             ("The limits below would save", None, False), ("The cancels would save", f'=SUMIF(\'Regular charges\'!H{g0}:H{g1},"yes",\'Regular charges\'!E{g0}:E{g1})', False),
             ("Left over if I stick to it", "=B5+B7+B8", False),
             ("", '=IF(B4<=0,"Type a goal in the yellow cell.",IF(B9>=B4,"This gets you there.","Still short by "&TEXT(B4-B9,"#,##0")&" a month."))', False)]
    for i, (a, v, e) in enumerate(rowsP, 4):
        P.cell(i, 1, a).font = f(bold=i in (4, 9))
        x = P.cell(i, 2, v)
        x.number_format, x.font = money, f(bold=True)
        P.cell(i, 1).border = x.border = thin
        if e:
            inp(x)
    P["B10"].font = f(bold=True, color=RED)
    P["B10"].alignment = Alignment(horizontal="left")
    header(P, 12, ["Where", "Before (average)", "Limit", "Saves a month", "Latest month", "How it's going"])
    for i, c in enumerate(cuttable, 13):
        k = where[c]
        for j, v in enumerate((c, before[c], f"=Budget!{limcol}{k}", f"=MAX(0,B{i}-C{i})", f"=Budget!{lat}{k}",
                               f'=IF(E{i}<=C{i}+0.5,"under the limit","over by "&TEXT(E{i}-C{i},"#,##0"))'), 1):
            x = P.cell(i, j, v)
            x.font, x.border, x.number_format = f(), thin, money
            if j == 6:
                x.alignment = Alignment(horizontal="right")
    p1 = 12 + max(1, len(cuttable))
    P["B7"] = f"=SUM(D13:D{p1})"
    P["D4"], P["E4"] = "Before means up to", base_to
    P["D4"].font = P["E4"].font = f(color=GREY, size=10)
    P["E4"].number_format = "mmm yyyy"
    P.conditional_formatting.add(f"F13:F{p1}", FormulaRule(formula=['LEFT(F13,4)="over"'], font=Font(color=RED, bold=True)))
    if not kept.get("limits"):
        P.cell(p1 + 2, 1, "First build: the latest month was before you set limits, so \"over\" here is just where you start from.").font = f(color=GREY, size=10)
    P.cell(p1 + 3, 1, "To change a limit, type it in the yellow column on the Budget sheet.").font = f(color=GREY, size=10)
    for c, w in zip("ABCDEF", (38, 18, 14, 16, 16, 20)):
        P.column_dimensions[c].width = w

    # Start here
    title(S, "Where your money goes", f"{rows[0][0]:%b} {rows[0][0].day}, {rows[0][0].year} to {rows[-1][0]:%b} {rows[-1][0].day}, {rows[-1][0].year}. {len(rows)} transactions.")
    tiles = [("A", "Comes in, average month", f"=Budget!{avgcol}6"), ("B", "Goes out, average month", f"=Budget!{avgcol}{tot}"),
             ("C", "Left over, average month", f"=Budget!{avgcol}{left}"), ("D", "Subscriptions, per month", f"='Regular charges'!E{g1 + 2}")]
    for c, a, v in tiles:
        S[f"{c}4"], S[f"{c}5"] = a, v
        S[f"{c}4"].font, S[f"{c}5"].font = f(color=GREY, size=10), f(size=22, bold=True)
        S[f"{c}5"].number_format, S[f"{c}5"].alignment = money, Alignment(horizontal="left")
        S[f"{c}4"].fill = S[f"{c}5"].fill = fill("F3F4F6")
        S.column_dimensions[c].width = 26 if c in "AB" else 33
    S.row_dimensions[5].height = 34
    S["A7"], S["C7"] = "Biggest spending", "Look at these first"
    S["A7"].font = S["C7"].font = f(size=14, bold=True)
    for i, c in enumerate(used[:7], 8):
        k = where[c]
        S.cell(i, 1, c).font = f()
        x = S.cell(i, 2, f"=Budget!{avgcol}{k}")
        x.number_format, x.font, x.alignment = money, f(bold=True), Alignment(horizontal="left")
        S.cell(i, 1).border = x.border = thin
    look = [f"Charged {k} times? {n_}, {cur}{-a:,.2f}, {d:%b} {d.day}. Check it." for d, n_, a, k in dup]
    look += [f"{x['name']} went from {cur}{x['first']:,.2f} to {cur}{x['now']:,.2f}." for x in live if x["now"] > x["first"] + .01]
    look += [f"{x['name']} stopped. Last charge {x['last']:%b} {x['last'].day}." for x in reg if x["stopped"]]
    ns = [x for x in rows if x[3] == "Not sorted yet"]
    if ns:
        look.append(f"{len(ns)} transactions still need a category. Filter for Not sorted yet.")
    look += [m for m in notes if m.startswith("CHECK")]
    if not all(full.values()):
        look.append("Partial months are left out of averages: " + ", ".join(f"{m:%b %Y}" for m in ms if not full[m]) + ".")
    for i, t in enumerate(look[:7] or ["Nothing odd found."], 8):
        S.cell(i, 3, t).font = f()
        S.merge_cells(start_row=i, start_column=3, end_row=i, end_column=4)
        S.cell(i, 3).alignment = Alignment(wrap_text=True, vertical="center")
        S.row_dimensions[i].height = 32 if len(t) > 66 else 18
    ch = BarChart()
    ch.type, ch.grouping, ch.overlap, ch.gapWidth = "col", "clustered", -5, 60
    ch.title, ch.height, ch.width, ch.legend.position = "In and out, month by month", 8.2, 22, "b"
    from openpyxl.chart import Series
    from openpyxl.chart.shapes import GraphicalProperties
    from openpyxl.drawing.line import LineProperties
    for row_, colr, nm in ((6, INK, "Came in"), (tot, RED, "Went out")):
        s = Series(Reference(B, min_col=3, max_col=2 + n, min_row=row_), title=nm)
        s.graphicalProperties.solidFill = colr
        s.graphicalProperties.line.solidFill = colr
        ch.series.append(s)
    ch.set_categories(Reference(B, min_col=3, max_col=2 + n, min_row=4))
    ch.x_axis.number_format, ch.y_axis.number_format = "mmm yyyy", f'"{cur}"#,##0'
    ch.x_axis.delete = ch.y_axis.delete = False
    ch.y_axis.majorGridlines.spPr = GraphicalProperties(ln=LineProperties(solidFill=LINE))
    S.add_chart(ch, "A16")
    S["A34"] = "Next month: download the new file from your bank, give it to Claude with this workbook, and say: update my budget."
    S["A34"].font = f(color=GREY)
    for ws in wb:
        ws.page_setup.orientation, ws.page_setup.fitToWidth, ws.page_setup.fitToHeight = "landscape", 1, 0
        ws.sheet_properties.pageSetUpPr.fitToPage = True
    S.page_setup.fitToHeight = 1
    wb.calculation.fullCalcOnLoad = True
    wb.save(out)
    return dict(avg=avg, limits=limits, reg=reg, dup=dup, full=full, ms=ms)


def fill_values(path):
    """Work out formulas with LibreOffice and store the answers, so phone previews show numbers.
    Returns (checked, errors)."""
    import openpyxl
    exe = shutil.which("soffice") or shutil.which("libreoffice") or next(
        (p for p in ("/Applications/LibreOffice.app/Contents/MacOS/soffice",) if os.path.exists(p)), None)
    if not exe:
        return False, []
    tmp = tempfile.mkdtemp()
    try:
        subprocess.run([exe, f"-env:UserInstallation=file://{tmp}/p", "--headless", "--convert-to", "xlsx", "--outdir", tmp + "/o", path],
                       capture_output=True, timeout=150)
        done = os.path.join(tmp, "o", os.path.basename(path))
        if not os.path.exists(done):
            return False, []
        vals = openpyxl.load_workbook(done, data_only=True)
        src = openpyxl.load_workbook(path)
        errs, files = [], {}
        for i, ws in enumerate(src.worksheets, 1):
            files[f"xl/worksheets/sheet{i}.xml"] = vals[ws.title]
            for row in vals[ws.title].iter_rows():
                errs += [f"{ws.title}!{c.coordinate} {c.value}" for c in row if isinstance(c.value, str) and c.value.startswith("#")]
        new = path + ".tmp"
        with zipfile.ZipFile(path) as a, zipfile.ZipFile(new, "w", zipfile.ZIP_DEFLATED) as b:
            for it in a.infolist():
                data = a.read(it)
                if it.filename in files:
                    ws = files[it.filename]

                    def sub(m):
                        v = ws[m.group(1)].value
                        if v is None:
                            return m.group(0)
                        attrs = re.sub(r'\s+t="\w+"', "", m.group(2))
                        if isinstance(v, str):
                            v = v.replace("&", "&amp;").replace("<", "&lt;")
                            attrs += ' t="str"'
                        elif isinstance(v, bool):
                            v = int(v)
                        return f'<c r="{m.group(1)}"{attrs}>{m.group(3)}<v>{v}</v></c>'
                    data = re.sub(r'<c r="([A-Z]+\d+)"([^>]*)>(<f>.*?</f>)<v\s*/?>(?:</v>)?</c>', sub, data.decode("utf-8"), flags=re.S).encode("utf-8")
                b.writestr(it, data)
        os.replace(new, path)
        return True, errs
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


def read_book(path):
    """Pull back everything the owner may have changed."""
    import openpyxl
    wb = openpyxl.load_workbook(path)
    for s in ("Budget", "Plan", "Regular charges", "Transactions"):
        if s not in wb.sheetnames:
            die(f"{path} isn't a workbook this skill made (no {s} sheet)")
    T, B, P, G = wb["Transactions"], wb["Budget"], wb["Plan"], wb["Regular charges"]
    rows = []
    for d, n, a, c, note in T.iter_rows(min_row=5, max_col=5, values_only=True):
        if d is None or a is None:
            continue
        if not isinstance(d, (date, datetime)) or not isinstance(a, (int, float)):
            die(f"Transactions has a row I can't read: {d} {n} {a}. Fix the date or amount first.")
        c = c if c in KIND else "Not sorted yet"
        rows.append((d.date() if isinstance(d, datetime) else d, str(n), round(float(a), 2), c, note or ""))
    h = {B.cell(4, j).value: j for j in range(1, B.max_column + 1)}
    k = dict(limits={}, full={}, before={}, cancel={})
    for j in range(3, h["Average month"]):
        m = B.cell(4, j).value
        k["full"][m.date() if isinstance(m, datetime) else m] = str(B.cell(5, j).value).lower() == "yes"
    k["last_month"] = max(k["full"])
    for r in range(6, B.max_row + 1):
        if B.cell(r, 1).value in SPEND and isinstance(B.cell(r, h["Your limit"]).value, (int, float)):
            k["limits"][B.cell(r, 1).value] = B.cell(r, h["Your limit"]).value
    goal, b = P["B4"].value, P["E4"].value
    k["base_to"] = b.date() if isinstance(b, datetime) else b if isinstance(b, date) else None
    for r in range(13, P.max_row + 1):
        if P.cell(r, 1).value in SPEND and isinstance(P.cell(r, 2).value, (int, float)):
            k["before"][P.cell(r, 1).value] = P.cell(r, 2).value
    for r in range(5, G.max_row + 1):
        if G.cell(r, 8).value in ("yes", "no"):
            k["cancel"][G.cell(r, 1).value] = G.cell(r, 8).value
    cur = re.search(r'"([^"]+)"', B.cell(6, 3).number_format)
    return rows, k, goal if isinstance(goal, (int, float)) else 0, cur.group(1) if cur else "$"


def plain_csv(rows, out, goal, cur):
    full = full_months(rows)
    avg = averages(rows, full)
    lim = suggest_limits(avg, goal)
    base = os.path.splitext(out)[0]
    with open(base + "-transactions.csv", "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["Date", "Description", "Amount", "Category"])
        w.writerows(r[:4] for r in rows)
    with open(base + "-summary.csv", "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["Category", "Average month", "Suggested limit"])
        w.writerow(["Income", round(avg["Income"], 2), ""])
        w.writerows([c, round(avg[c], 2), lim[c]] for c in SPEND if avg[c])
    print(f"openpyxl isn't installed, so this is plain CSV with no live formulas: {base}-summary.csv and {base}-transactions.csv")
    print("For the real workbook: pip install openpyxl, then run this again.")


def report(rows, info, cur, goal, notes):
    avg = info["avg"]
    out = sum(avg[c] for c in SPEND)
    tin = sum(r[2] for r in rows if KIND[r[3]] == "Money in")
    tout = -sum(r[2] for r in rows if r[3] in SPEND)
    print(f"Rows: {len(rows)}   {rows[0][0]} to {rows[-1][0]}")
    print(f"Total in {cur}{tin:,.2f}   total out {cur}{tout:,.2f}   difference {cur}{tin - tout:,.2f}")
    print(f"Average month: in {cur}{avg['Income']:,.2f}  out {cur}{out:,.2f}  left {cur}{avg['Income'] - out:,.2f}")
    for c in sorted(SPEND, key=lambda c: -avg[c]):
        if avg[c]:
            lim = info.get("limits", {}).get(c)
            print(f"  {c:<20}{avg[c]:>10,.2f}" + (f"   limit {lim:,.0f}" if lim is not None else ""))
    subs = [x for x in info["reg"] if x["cat"] == "Subscriptions" and not x["stopped"]]
    print(f"Subscriptions: {len(subs)}, {cur}{sum(x['now'] for x in subs):,.2f} a month, {cur}{12 * sum(x['now'] for x in subs):,.2f} a year")
    for x in subs:
        print(f"  {x['name']}: {x['now']:,.2f}" + (f"  (was {x['first']:,.2f})" if x["now"] != x["first"] else ""))
    for d, n, a, k in info["dup"]:
        print(f"Possible double charge: {n} {d} {cur}{-a:,.2f} x {k}")
    un = Counter(merchant(r[1]) for r in rows if r[3] == "Not sorted yet")
    if un:
        print("NOT SORTED. Make a rules file for these (keyword,category), then run again:")
        for k, c in un.most_common(40):
            eg = next(r for r in rows if merchant(r[1]) == k)
            print(f"  {k}  ({c}x, e.g. {eg[1]} {eg[2]:,.2f})")
    for m in notes:
        print("NOTE:", m)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("mode", choices=["build", "update", "read"])
    ap.add_argument("files", nargs="+")
    ap.add_argument("--out")
    ap.add_argument("--goal", type=float)
    ap.add_argument("--rules")
    ap.add_argument("--flip", action="store_true")
    ap.add_argument("--day-first", action="store_true")
    ap.add_argument("--currency", default="$")
    a = ap.parse_args()
    extra = load_rules(a.rules, strict=True) if a.rules else []
    have = True
    try:
        import openpyxl  # noqa
    except ImportError:
        have = False
    cur, kept, old = a.currency, None, []
    files = a.files
    if a.mode == "update":
        if not have:
            die("update needs openpyxl. Run: pip install openpyxl")
        if len(files) < 2:
            die("update needs the workbook first, then the new bank file")
        old, kept, g, cur = read_book(files[0])
        a.out = a.out or files[0]
        if a.goal is None:
            a.goal = g
        files = files[1:]
        # what the owner chose for a merchant last time wins
        by = defaultdict(Counter)
        for r in old:
            if r[3] != "Not sorted yet":
                by[merchant(r[1])][r[3]] += 1
        learned = {m: c.most_common(1)[0][0] for m, c in by.items()}
        if extra:
            s = make_sorter(extra)
            old = [(r[0], r[1], r[2], s(r[1], r[2]) if r[3] == "Not sorted yet" else r[3], r[4]) for r in old]
    else:
        learned = None
    sorter, notes, rows = make_sorter(extra, learned), [], list(old)
    for p in files:
        got, nt = load(p, a.flip, a.day_first)
        notes += nt
        # overlap between files is dropped, real repeats inside one file are kept
        seen, count, added = Counter((r[0], r[1], r[2]) for r in rows), Counter(), 0
        for d, n, v in got:
            count[(d, n, v)] += 1
            if count[(d, n, v)] > seen[(d, n, v)]:
                rows.append((d, n, v, sorter(n, v), ""))
                added += 1
        print(f"{os.path.basename(p)}: {len(got)} rows read, {added} new, {len(got) - added} already there")
    rows.sort(key=lambda r: r[0])
    if a.mode == "read" or not have:
        full = full_months(rows)
        avg = averages(rows, full)
        report(rows, dict(avg=avg, reg=regulars(rows), dup=doubles(rows), limits=suggest_limits(avg, a.goal) if a.goal else {}), cur, a.goal, notes)
        if a.mode != "read":
            plain_csv(rows, a.out or "budget.xlsx", a.goal, cur)
        return
    out = a.out or "budget.xlsx"
    if a.mode == "update" and os.path.abspath(out) == os.path.abspath(a.files[0]):
        shutil.copy(out, os.path.splitext(out)[0] + "-before-update.xlsx")
    info = build_book(rows, out, a.goal or 0, cur, notes, kept)
    report(rows, info, cur, a.goal, notes)
    ok, errs = fill_values(out)
    if errs:
        die("formula errors: " + "; ".join(errs[:10]))
    if ok:
        import openpyxl
        w = openpyxl.load_workbook(out, data_only=True)
        B = w["Budget"]
        row = next(r for r in range(6, B.max_row + 1) if str(B.cell(r, 1).value).startswith("Check"))
        bad = [B.cell(row, j).value for j in range(3, 3 + len(info["ms"])) if B.cell(row, j).value]
        print("Checked: every formula worked, totals match the bank file." if not bad else f"PROBLEM: the check row isn't zero: {bad}")
        print("Plan:", w["Plan"]["B10"].value, f"Left over before {w['Plan']['B5'].value:,.0f}, with the plan {w['Plan']['B9'].value:,.0f}")
    else:
        print("LibreOffice isn't here, so the formulas weren't checked. They fill in when the file opens in Excel or Google Sheets.")
    print("Saved", out)


if __name__ == "__main__":
    main()
