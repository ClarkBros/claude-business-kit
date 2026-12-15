"""Reads messy bank and card exports (CSV, TSV, PDF, pasted text) into clean rows with account numbers removed."""
import csv, io, os, re, shutil, subprocess
from collections import Counter
from datetime import date

MONTHS = {m: i + 1 for i, m in enumerate("jan feb mar apr may jun jul aug sep oct nov dec".split())}
HEAD = {
    "date": ["transaction date", "trans date", "trans. date", "date", "posting date", "posted date", "post date", "booking date", "value date", "completed date", "started date", "date posted", "effective date"],
    "desc": ["description", "original description", "transaction description", "details", "payee", "merchant", "merchant name", "name", "narrative", "transaction", "memo", "particulars", "counter party", "reference text", "statement description"],
    "amount": ["amount", "transaction amount", "amount (usd)", "amount usd", "amt", "value", "amount (gbp)", "amount (eur)", "net amount", "net", "gross"],
    "out": ["debit", "debits", "withdrawal", "withdrawals", "money out", "paid out", "debit amount", "charges", "withdrawal amount", "withdrawals (-)", "amount debit", "out", "spent"],
    "in": ["credit", "credits", "deposit", "deposits", "money in", "paid in", "credit amount", "payments", "deposit amount", "deposits (+)", "amount credit", "in", "received"],
    "balance": ["balance", "running balance", "running bal.", "running bal", "account balance", "ending balance", "balance amount", "available balance"],
    "type": ["type", "transaction type", "credit debit indicator", "credit/debit", "dr/cr", "debit/credit", "cr/dr", "indicator", "details type"],
    "check": ["check or slip #", "check number", "check #", "check no", "cheque number"],
    "memo": ["memo", "notes", "note", "extended details", "extended description"],
}

def strip_private(s):
    """Takes out card numbers, account numbers, SSNs, emails and long reference codes. Keeps merchant phone numbers."""
    s = re.sub(r"[\w.+-]+@[\w-]+\.[\w.]+", lambda m: "" if not re.search(r"google|apple|microsoft", m.group(), re.I) else m.group(), s)
    s = re.sub(r"\b\d{3}-\d{2}-\d{4}\b", "", s)
    s = re.sub(r"\b[A-Z]{2}\d{2}(?:[ ]?[A-Z0-9]{4}){3,7}(?:[ ]?[A-Z0-9]{1,3})?\b", "", s)
    s = re.sub(r"\b(?:\d{13,19}|\d{4}([ -])\d{4}\1\d{4}\1\d{1,7}|\d{4}[ -]\d{6}[ -]\d{5})\b", " ", s)
    s = re.sub(r"(?i)\b(?:acct|account|a/c|card|ending(?: in)?|ends in|chk|sav|checking|savings)\s*(?:no\.?|number|#)?\s*[:#]?\s*(?:[x*.]+\s*)?\d{3,}\b", lambda m: re.sub(r"[x*.#:\s]*\d+$", "", m.group(), flags=re.I), s)
    s = re.sub(r"(?i)(?:[x*]{2,}|\.{2,})\s*-?\d{2,}\b", "", s)
    s = re.sub(r"\b\d{8,}\b", lambda m: m.group() if re.match(r"1?8(00|33|44|55|66|77|88)\d{7}$", m.group()) else "", s)
    s = re.sub(r"\b(?=[A-Z0-9-]*\d[A-Z0-9-]*\d[A-Z0-9-]*\d)(?=[A-Z0-9-]*[A-Z])[A-Z0-9-]{10,}\b", "", s)
    s = re.sub(r"(?i)\b(transaction|trace|conf(irmation)?|ref(erence)?|id)\s*(no|num|number)?\s*[#:]+\s*(?=$|\s)", "", s)
    return re.sub(r"\s+", " ", s).strip(" -:#")

def money(s):
    if s is None: return None
    t = str(s).strip().replace("−", "-").replace(" ", "").replace(" ", "")
    if not re.search(r"\d", t): return None
    neg = t.startswith("(") and ")" in t or "-" in t or bool(re.search(r"\bDR\b", t, re.I))
    t = re.sub(r"[^\d.,]", "", t)
    if "," in t and "." in t: t = t.replace(".", "").replace(",", ".") if t.rfind(",") > t.rfind(".") else t.replace(",", "")
    elif re.search(r",\d{1,2}$", t): t = t.replace(",", ".")
    else: t = t.replace(",", "")
    try: v = float(t)
    except ValueError: return None
    return -v if neg else v

def date_parts(s):
    s = str(s or "").strip().strip('"')
    m = re.match(r"(\d{4})[-/.](\d{1,2})[-/.](\d{1,2})", s)
    if m: return ("ymd", int(m[1]), int(m[2]), int(m[3]))
    m = re.match(r"(\d{4})(\d{2})(\d{2})$", s)
    if m: return ("ymd", int(m[1]), int(m[2]), int(m[3]))
    m = re.match(r"(\d{1,2})[-/.](\d{1,2})[-/.](\d{2,4})\b", s)
    if m: y = int(m[3]); return ("num", int(m[1]), int(m[2]), y + 2000 if y < 100 else y)
    m = re.match(r"(?:[A-Za-z]{3,9},?\s+)?(\d{1,2})[- ]([A-Za-z]{3})[a-z]*[-, ]+(\d{2,4})", s)
    if m and m[2].lower() in MONTHS: y = int(m[3]); return ("ymd", y + 2000 if y < 100 else y, MONTHS[m[2].lower()], int(m[1]))
    m = re.match(r"([A-Za-z]{3})[a-z]*\.?[- ](\d{1,2}),?[- ]+(\d{4})", s)
    if m and m[1].lower() in MONTHS: return ("ymd", int(m[3]), MONTHS[m[1].lower()], int(m[2]))
    return None

def resolve_dates(parts, notes, order=None):
    nums = [p for p in parts if p and p[0] == "num"]; dayfirst = False
    if nums:
        a, b = any(p[1] > 12 for p in nums), any(p[2] > 12 for p in nums)
        if order: dayfirst = order == "dmy"
        elif a and not b: dayfirst = True
        elif not a and not b: notes.append("CHECK: the dates could be month first or day first. Read as month first. If that is wrong, run again with --dates dmy.")
    out = []
    for p in parts:
        try: out.append(None if not p else date(p[1], p[2], p[3]) if p[0] == "ymd" else date(p[3], p[2], p[1]) if dayfirst else date(p[3], p[1], p[2]))
        except ValueError: out.append(None)
    return out

def load_text(path):
    raw = open(path, "rb").read()
    for enc in (("utf-16",) if raw[:2] in (b"\xff\xfe", b"\xfe\xff") else ("utf-8-sig", "cp1252", "latin-1")):
        try: return raw.decode(enc)
        except UnicodeDecodeError: pass
    return raw.decode("latin-1")

def norm(h): return re.sub(r"\s+", " ", str(h).strip().strip('"').lower().replace("_", " "))

def match_header(row):
    got = {}; cells = [norm(c) for c in row]
    for field, names in HEAD.items():
        for n in names:
            if n in cells:
                i = cells.index(n)
                if i in got.values() and field in ("memo", "type"): continue
                got[field] = i; break
    if "details" in cells and "description" in cells: got.setdefault("type", cells.index("details"))
    if "desc" not in got or ("amount" not in got and "out" not in got and "in" not in got) or "date" not in got: return None
    return got

def read_csv(text, notes, flip, order):
    best = None
    for delim in (",", ";", "\t", "|"):
        rows = list(csv.reader(io.StringIO(text), delimiter=delim))
        for i, r in enumerate(rows[:40]):
            h = match_header(r)
            if h: best = (rows, i, h); break
        if best: break
    if best: rows, i, h = best; body = rows[i + 1:]
    else:                                                        # no header: find the columns by what is in them
        rows = list(csv.reader(io.StringIO(text), delimiter=max(",;\t", key=text.count))); body = [r for r in rows if len(r) >= 3]
        if not body: return []
        n = Counter(len(r) for r in body).most_common(1)[0][0]; body = [r for r in body if len(r) == n]; col = list(zip(*body))
        share = lambda c, f: sum(1 for x in c if f(x)) / len(c)
        ds = [k for k in range(n) if share(col[k], date_parts) > .8]
        ms = [k for k in range(n) if k not in ds and share(col[k], lambda x: re.fullmatch(r"\s*[-+($]*[\d,]+\.\d{2}\)?\s*", x or "")) > .8]
        tx = [k for k in range(n) if k not in ds + ms and share(col[k], lambda x: re.search(r"[A-Za-z]{3}", x or "")) > .6]
        if not (ds and ms and tx): return []
        h = {"date": ds[0], "amount": ms[0], "desc": max(tx, key=lambda k: sum(len(x) for x in col[k]))}
        if len(ms) > 1: h["balance"] = ms[-1]
        notes.append("The file had no column names, so the columns were worked out from what was in them.")
    cell = lambda r, f: r[h[f]].strip() if f in h and h[f] < len(r) else ""
    body = [r for r in body if date_parts(cell(r, "date"))]
    dates = resolve_dates([date_parts(cell(r, "date")) for r in body], notes, order); out = []
    for r, d in zip(body, dates):
        if not d: notes.append("CHECK: one row had a date that could not be read and was skipped."); continue
        typ = cell(r, "type")
        if "amount" in h and money(cell(r, "amount")) is not None: a = money(cell(r, "amount"))
        else:
            o, n_ = money(cell(r, "out")), money(cell(r, "in"))
            if o is None and n_ is None: notes.append("CHECK: one row had no amount that could be read and was skipped."); continue
            a = (abs(n_) if n_ else 0) - (abs(o) if o else 0)
        desc = cell(r, "desc") or cell(r, "memo") or typ or "No description"
        out.append({"date": d, "raw": desc, "amount": round(a, 2), "type": typ, "check": cell(r, "check"), "balance": money(cell(r, "balance"))})
    if "amount" in h and out:                                    # unsigned amounts with a debit / credit word
        t = [x["type"].lower() for x in out]; word = lambda s: -1 if re.match(r"(dr\b|debit|d$|withdraw|sale|purchase|fee|payment out|out\b)", s) else 1 if re.match(r"(cr\b|credit|c$|deposit|refund|payment in|in\b)", s) else 0
        if all(x["amount"] >= 0 for x in out) and sum(1 for s in t if word(s)) > .7 * len(t):
            for x, s in zip(out, t): x["amount"] *= word(s) or -1
            notes.append("Amounts had no minus signs, so the debit or credit column was used.")
            flip = "no"
        fix_sign(out, notes, flip)
    return out

OUTWORD = re.compile(r"NETFLIX|SPOTIFY|SHELL|STARBUCKS|WALMART|TARGET|AMAZON|AMZN|KROGER|USPS|UBER|ADOBE|CANVA|GOOGLE \*|APPLE\.COM|HOME DEPOT|LOWES|INTEREST CHARGE|LATE (PAYMENT )?FEE|MCDONALD|CHICK-FIL|COFFEE|INSURANCE|RENT\b|SUBSCR", re.I)
INWORD = re.compile(r"PAYMENT.*THANK|AUTOPAY PAYMENT|PAYMENT RECEIVED|DIRECT DEP|PAYROLL DEP|STRIPE|DEPOSIT$|REFUND|RETURN|ZELLE.*FROM", re.I)

def fix_sign(out, notes, flip="auto"):
    """Most card exports show charges as positive numbers. Work out which way round this one is."""
    if flip == "no": return
    bal = [x for x in out if x["balance"] is not None]; vote = 0
    if flip == "auto":
        if len(bal) > 5:                                         # the running balance settles it when there is one
            for seq in (bal, bal[::-1]):
                for p, q in zip(seq, seq[1:]):
                    diff = round(q["balance"] - p["balance"], 2)
                    if abs(diff) == abs(q["amount"]) and diff: vote += 1 if diff * q["amount"] > 0 else -1
                if abs(vote) > len(bal) * .5: break
                vote = 0
        if not vote:
            for x in out:
                if OUTWORD.search(x["raw"]) and not INWORD.search(x["raw"]): vote += 1 if x["amount"] < 0 else -1 if x["amount"] > 0 else 0
                elif INWORD.search(x["raw"]): vote += 1 if x["amount"] > 0 else -1 if x["amount"] < 0 else 0
            if not vote and sum(1 for x in out if x["amount"] > 0) > .8 * len(out):
                vote = -1; notes.append("CHECK: almost every amount was positive, so they were read as money going out. Run again with --flip no if that is wrong.")
    if flip == "yes" or vote < 0:
        for x in out: x["amount"] = -x["amount"]
        notes.append("This file shows charges as positive numbers, the way most card exports do. They were flipped so money out is negative.")

DATE_AT = re.compile(r"^\s*((?:\d{1,2}[/-]\d{1,2}(?:[/-]\d{2,4})?)|(?:\d{4}-\d{2}-\d{2})|(?:[A-Z][a-z]{2}\.? \d{1,2}(?:, \d{4})?)|(?:\d{1,2} [A-Z][a-z]{2}(?: \d{4})?))\s+(?:(?:\d{1,2}[/-]\d{1,2}(?:[/-]\d{2,4})?|[A-Z][a-z]{2} \d{1,2})\s+)?(.*)$")
CASH = re.compile(r"(?<![\w.])([-+]?\s?\(?[$£€]?\s?-?\d{1,3}(?:,?\d{3})*\.\d{2}\)?-?(?:\s?(?:CR|DR))?)(?!\d)")

def read_text(text, notes, flip, order):
    """PDF text: one transaction a line, money at the end, headings that say whether it is money in or out."""
    years = [int(y) for y in re.findall(r"\b(20\d{2})\b", "\n".join(text.splitlines()[:80]))] or [int(y) for y in re.findall(r"\b(20\d{2})\b", text)]
    period = re.search(r"([A-Za-z]{3,9} \d{1,2},? \d{4}|\d{1,2}/\d{1,2}/\d{2,4})\s*(?:-|to|through|thru|\u2013)\s*([A-Za-z]{3,9} \d{1,2},? \d{4}|\d{1,2}/\d{1,2}/\d{2,4})", text)
    end = None
    if period:
        p = date_parts(period[2])
        if p: end = resolve_dates([p], [], order)[0]
    year = end.year if end else max(years) if years else None
    sign, out, parts, last = 0, [], [], None
    for line in text.splitlines():
        low = line.lower().strip(); m = DATE_AT.match(line)
        if not m:
            if re.search(r"deposits|additions|credits|money in|payments received", low) and not CASH.search(line) or re.match(r"(deposits|payments and (other )?credits)", low): sign = 1
            if re.search(r"withdrawals|purchases|debits|subtractions|charges|checks paid|^fees|interest charged|money out", low) and not re.search(r"deposits|credits", low): sign = -1
            if last is not None and re.match(r"^\s{4,}\S", line) and not CASH.search(line) and len(low) < 60 and not re.search(r"page|total|balance|continued|date", low): last["raw"] += " " + line.strip()
            else: last = None
            continue
        cash = CASH.findall(m[2])
        if not cash: last = None; continue
        desc = m[2][:m[2].index(cash[0])].strip()
        if not desc or re.match(r"(beginning|ending|opening|closing|previous|new) balance|total", desc, re.I): last = None; continue
        a = money(cash[0]); credit = "CR" in cash[0].upper() or "+" in cash[0]; ds = m[1]
        x = {"date": None, "raw": desc, "amount": a, "type": "", "check": "", "balance": money(cash[-1]) if len(cash) > 1 else None, "_sign": sign, "_marked": a < 0 or credit, "_credit": credit}
        if not re.search(r"\d{4}|[/-]\d{1,2}[/-]\d{2}$", ds):
            if year: ds = ds + "/%d" % year if "/" in ds or "-" in ds else ds + " %d" % year
            x["_noyear"] = True
        parts.append(date_parts(ds if re.match(r"\d{4}-", ds) else ds.replace("-", "/"))); out.append(x); last = x
    if out:
        for x, d in zip(out, resolve_dates(parts, notes, order)): x["date"] = d
        if end:
            for x in out:
                if x["date"] and x.get("_noyear") and x["date"] > end: x["date"] = x["date"].replace(year=x["date"].year - 1)
        out = [x for x in out if x["date"]]; prev = None
        for x in out:                                            # best evidence first: the running balance, then a sign, then the heading
            a = abs(x["amount"])
            if prev is not None and x["balance"] is not None and abs(abs(x["balance"] - prev) - a) < .011 and a: x["amount"] = round(x["balance"] - prev, 2); x["_ok"] = True
            elif x["_credit"]: x["amount"] = a
            elif x["amount"] >= 0 and x["_sign"]: x["amount"] = a * x["_sign"]
            if x["balance"] is not None: prev = x["balance"]
        if [x for x in out if not (x.get("_ok") or x["_sign"] or x["_marked"])]: fix_sign(out, notes, flip)
        for x in out:
            for k in [k for k in x if k.startswith("_")]: del x[k]
    notes.append("Read from PDF text: %d lines. Compare the totals with the totals printed on the statement." % len(out))
    return out

def pdf_text(path):
    if shutil.which("pdftotext"):
        r = subprocess.run(["pdftotext", "-layout", path, "-"], capture_output=True, text=True)
        if r.stdout.strip(): return r.stdout
    for mod in ("pypdf", "PyPDF2"):
        try: return "\n".join(p.extract_text() or "" for p in __import__(mod).PdfReader(path).pages)
        except Exception: pass
    raise SystemExit("Could not read text from this PDF. Download the CSV from your bank instead, or paste the transaction lines into a .txt file.")

def read_file(path, flip="auto", order=None):
    notes = []
    if not os.path.isfile(path): raise SystemExit("There is no file at %s." % path)
    if path.lower().endswith((".xlsx", ".xls")): raise SystemExit("This is an Excel file. Save it as CSV first, then run again.")
    if path.lower().endswith(".pdf"): rows = read_text(pdf_text(path), notes, flip, order)
    else:
        text = load_text(path); rows = read_csv(text, notes, flip, order)
        if not rows: notes.clear(); rows = read_text(text, notes, flip, order)
    if not rows: raise SystemExit("No transactions found in %s. It needs a date, a description and an amount on each line." % os.path.basename(path))
    check_balance(rows, notes)
    for x in rows:
        raw = x["raw"].upper().strip(); x["exact"] = raw + "|" + str(x["check"]); x["desc"] = strip_private(raw) or "No description"
        if re.fullmatch(r"CHECK( PAID)?", x["desc"]) and x["check"]: x["desc"] = "CHECK " + x["check"]
        del x["raw"]
    return rows, notes

def check_balance(rows, notes):
    b = [x for x in rows if x["balance"] is not None]
    if len(b) < 5: return
    for seq in (b, b[::-1]):
        ok = sum(1 for p, q in zip(seq, seq[1:]) if abs(p["balance"] + q["amount"] - q["balance"]) < .011)
        if ok > .9 * (len(seq) - 1):
            for i, x in enumerate(seq): x["order"] = i
            notes.append("The running balance adds up on %d of %d lines%s" % (ok, len(seq) - 1, ", so nothing was lost reading the file." if ok == len(seq) - 1 else ". CHECK: a few rows may be missing.")); return
    notes.append("CHECK: the running balance in the file does not add up line by line. Some rows may be missing or out of order.")

def read_all(paths, flip="auto", order=None):
    allrows, notes = [], []
    for i, p in enumerate(paths):
        rows, n = read_file(p, flip, order); notes += n
        pays_in = sum(1 for x in rows if x["amount"] > 0 and re.search(r"PAYMENT.*THANK|AUTOPAY PAYMENT|PAYMENT RECEIVED", x["desc"]))
        kind = "card" if pays_in and not any(x["amount"] > 0 and re.search(r"DEPOSIT|ZELLE|PAYROLL|STRIPE|ACH", x["desc"]) for x in rows) else "bank"
        for x in rows: x["file"] = i; x["source"] = kind
        if allrows:                                              # same account downloaded twice with overlapping dates
            have = Counter((x["date"], x["exact"], x["amount"]) for x in allrows); hits = [x for x in rows if have[(x["date"], x["exact"], x["amount"])] > 0]
            if len(hits) >= 5:
                kept = []
                for x in rows:
                    k = (x["date"], x["exact"], x["amount"])
                    if have[k] > 0: have[k] -= 1
                    else: kept.append(x)
                notes.append("%d rows were in two of your files. They were counted once." % (len(rows) - len(kept))); rows = kept
        allrows += rows
    allrows.sort(key=lambda x: (x["date"], x.get("order", 0)))
    for i, x in enumerate(allrows): x["id"] = i
    return allrows, list(dict.fromkeys(notes))
