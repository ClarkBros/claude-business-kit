#!/usr/bin/env python3
"""Who owes you, how late, and did the money already come in?

  python3 aging.py invoices.csv --payments bank.csv stripe.csv --today 2026-12-15 --out who-owes-me.xlsx

invoices.csv needs: customer, amount, and a due date (or invoice date plus --terms days).
It also uses these if present: invoice number, paid so far, email, phone, notes.
Payments files need: date, description, amount. Any bank export works.
Python 3 standard library only. Nothing leaves the computer.
"""
import argparse
import csv
import datetime as dt
import io
import itertools
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from xlsxlite import Book  # noqa: E402

# percent and flat fee (cents) the common card companies keep. Only used to spot a likely match.
FEES = [(2.9, 30), (2.6, 10), (2.6, 15), (2.7, 5), (3.3, 30), (3.5, 15), (2.99, 49), (3.49, 49), (1.0, 0)]
HOLD = r"disput|not happy|unhappy|complain|missed (?!call)|redo|damage|\bbroke\b|refund|lawyer|attorney|bankrupt|nicked|\bcut\b|\bhurt\b|injur|bleed|scratch|ruined|\bupset\b|\bangry\b|\bmad\b|wrong|problem|\bissue|not right|wants? a call|call (?:me|him|her|them) back|refus|won.t pay|passed away|died|deceased"
SKIP = {"the", "and", "inc", "llc", "co", "company", "group", "family", "services", "of", "hoa", "from", "property",
        "properties", "auto", "check", "deposit", "transfer", "payment"}


def usd(c):
    return ("-" if c < 0 else "") + "${:,.2f}".format(abs(c) / 100)


def cents(t):
    t = str(t or "").strip()
    if not re.search(r"\d", t):
        return None
    neg = t.startswith(("(", "-")) or t.endswith("-")
    v = round(float(re.sub(r"[^0-9.]", "", t)) * 100)
    return -v if neg else v


def date(t, dayfirst):
    for f in ["%Y-%m-%d", "%Y/%m/%d", "%b %d, %Y", "%B %d, %Y", "%d %b %Y"] + (
            ["%d/%m/%Y", "%d/%m/%y"] if dayfirst else ["%m/%d/%Y", "%m/%d/%y", "%m-%d-%Y"]):
        try:
            return dt.datetime.strptime(str(t or "").strip().split("T")[0], f).date()
        except ValueError:
            pass
    return None


def table(path):
    raw = open(path, "rb").read()
    if raw[:4] == b"%PDF" or raw[:2] == b"PK":
        sys.exit("STOP: %s is not a CSV. Copy its rows into a CSV first." % path)
    try:
        text = raw.decode("utf-8-sig")
    except UnicodeDecodeError:
        text = raw.decode("cp1252")
    sep = max(",;\t", key="\n".join(text.splitlines()[:10]).count)
    return [r for r in csv.reader(io.StringIO(text), delimiter=sep) if any(c.strip() for c in r)]


def pick(head, *names):
    low = [h.lower().strip() for h in head]
    for n in names:
        if n in low:
            return low.index(n)
    for n in names:
        for i, h in enumerate(low):
            if n in h:
                return i
    return None


def words(name):
    return [w for w in re.findall(r"[a-z]+", name.lower()) if len(w) > 2 and w not in SKIP]


def read_invoices(path, terms, dayfirst):
    rows = table(path)
    h = rows[0]
    ix = {"no": pick(h, "invoice", "invoice number", "number", "invoice #", "no", "inv #", "inv#", "inv no", "inv"),
          "who": pick(h, "customer", "client", "name", "bill to"),
          "sent": pick(h, "invoice date", "sent", "date", "issued"), "due": pick(h, "due date", "due"),
          "amt": pick(h, "amount", "total", "balance"), "paid": pick(h, "paid", "paid so far", "amount paid"),
          "email": pick(h, "email"), "phone": pick(h, "phone", "cell"), "notes": pick(h, "notes", "note", "comment", "memo", "comment", "remark", "description", "job")}
    for need in ("who", "amt"):
        if ix[need] is None:
            sys.exit("STOP: the invoice list needs a customer column and an amount column. Found: " + ", ".join(h))
    out, bad = [], []
    for n, r in enumerate(rows[1:], 2):
        r += [""] * (len(h) - len(r))
        g = lambda k: r[ix[k]].strip() if ix[k] is not None else ""
        sent, due, amt = date(g("sent"), dayfirst), date(g("due"), dayfirst), cents(g("amt"))
        if due is None and sent and terms is not None:
            due = sent + dt.timedelta(terms)
        if amt is None or due is None or not g("who"):
            bad.append("row %d: %s" % (n, " | ".join(c for c in r if c)))
            continue
        left = amt - (cents(g("paid")) or 0)
        if left > 0:
            out.append({"no": g("no") or "row %d" % n, "who": g("who"), "sent": sent or due - dt.timedelta(terms or 30),
                        "due": due, "amt": amt, "left": left, "email": g("email"), "phone": g("phone"),
                        "notes": g("notes"), "match": "", "hit": ""})
    return out, bad


def read_payments(paths, dayfirst):
    out = []
    for p in paths:
        rows = table(p)
        # banks put the account name and number above the real heading row
        for k, r in enumerate(rows[:12]):
            if pick(r, "date") is not None and pick(r, "amount", "credit", "deposit", "gross") is not None and len([c for c in r if c.strip()]) >= 3:
                rows = rows[k:]
                break
        h = rows[0]
        d, a = pick(h, "date"), pick(h, "amount", "credit", "deposit", "gross")
        s = pick(h, "description", "customer", "name", "payee", "memo", "details", "narrative", "merchant", "from")
        if None in (d, a, s):
            sys.exit("STOP: %s needs date, description and amount columns. Found: %s" % (p, ", ".join(h)))
        for r in rows[1:]:
            if len(r) > max(d, a, s):
                when, amt = date(r[d], dayfirst), cents(r[a])
                if when and amt and amt > 0:
                    out.append({"date": when, "desc": " ".join(r[s].split()), "amt": amt, "used": False})
    return out


def after(inv, pay):
    return pay["date"] >= inv["sent"] - dt.timedelta(3)


def match(invs, pays):
    """Best evidence first. Each payment is used once. Nothing here is marked paid, only 'check this'."""
    def say(inv, pay, level, why):
        inv["match"] = level
        inv["in"] = min(pay["amt"], inv["left"])
        inv["hit"] = "%s %s from \"%s\". %s" % (pay["date"], usd(pay["amt"]), pay["desc"], why)
        pay["used"] = True

    def named(inv, pay):
        have = set(re.findall(r"[a-z]+", pay["desc"].lower()))
        return any(w in have for w in words(inv["who"]))

    for need_name in (True, False):
        for inv in invs:
            hits = [p for p in pays if not p["used"] and not inv["match"] and after(inv, p)
                    and p["amt"] == inv["left"] and (named(inv, p) or not need_name)]
            if hits:
                say(inv, hits[0], "Looks paid" if need_name else "Maybe paid",
                    "Same amount and the name fits." if need_name else
                    "Same amount, but the bank line does not say who." + (
                        " %d payments fit." % len(hits) if len(hits) > 1 else ""))
        if need_name:      # one payment covering two or three invoices
            for who, group in itertools.groupby(sorted(invs, key=lambda i: i["who"]), key=lambda i: i["who"]):
                group = [i for i in group if not i["match"]]
                for size in (3, 2):
                    for combo in itertools.combinations(group, size):
                        for p in pays:
                            if not p["used"] and not any(i["match"] for i in combo) and all(
                                    after(i, p) for i in combo) and p["amt"] == sum(i["left"] for i in combo):
                                for i in combo:
                                    say(i, p, "Looks paid" if named(i, p) else "Maybe paid",
                                        "One payment that equals %d of their invoices added up." % size)
    for inv in invs:       # card company took its fee first
        for p in pays:
            if inv["match"] or p["used"] or not after(inv, p):
                continue
            for pct, flat in FEES:
                if abs(inv["left"] - round(inv["left"] * pct / 100) - flat - p["amt"]) <= 1:
                    say(inv, p, "Maybe paid", "Equals the invoice after a %g%% plus %d cent card fee." % (pct, flat))
                    break
    for inv in invs:       # part payment
        for p in pays:
            if not inv["match"] and not p["used"] and after(inv, p) and named(inv, p) and p["amt"] < inv["left"]:
                say(inv, p, "Part paid?", "Same name, smaller amount.")


def plan(inv, late):
    if inv["match"]:
        return "CHECK FIRST", "Look up this payment before you write to them."
    if re.search(HOLD, inv["notes"].lower()):
        return "FIX FIRST", "There is a problem on file. Call and settle that before asking for money."
    if late <= 0:
        return "NOT DUE", ("Due in %d days. " % -late if late else "Due today. ") + "Nothing to send yet."
    if late >= 30 and re.search(r"\bno (?:reminders?|emails?|contact)\b|never (?:sent|reminded|emailed|contacted)|not (?:reminded|contacted)", inv["notes"].lower()):
        return "EMAIL 2", "Nobody has reminded them yet, so don't open with the hard one. Say the bill may have been missed and ask for a pay date."
    if late < 15:
        return "EMAIL 1", "Friendly reminder. Most late bills are just forgotten."
    if late < 30:
        return "EMAIL 2", "Direct. Ask for a pay date. Call 2 days later if it is quiet."
    if late < 60:
        return "CALL + EMAIL 3", "Call today, then send email 3 with what was said. No new work until it is paid."
    if late < 90:
        return "CALL + PLAN", "Call. Offer two or three payments with dates. Get it in writing."
    return "DECIDE", "One last call. Then pick: payment plan, small claims, a collector, or let it go."


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("invoices")
    ap.add_argument("--payments", nargs="*", default=[])
    ap.add_argument("--today")
    ap.add_argument("--terms", type=int, help="days to pay, if the list has no due date")
    ap.add_argument("--dayfirst", action="store_true")
    ap.add_argument("--name", default="My business")
    ap.add_argument("--out", default="who-owes-me.xlsx")
    a = ap.parse_args()
    today = date(a.today, False) if a.today else dt.date.today()
    if today is None:
        sys.exit("STOP: write --today like 2026-12-15")
    invs, bad = read_invoices(a.invoices, a.terms, a.dayfirst)
    pays = read_payments(a.payments, a.dayfirst)
    match(invs, pays)
    for i in invs:
        i["late"] = (today - i["due"]).days
        i["step"], i["todo"] = plan(i, i["late"])
    # check and fix come first, then the biggest money, then what is not due
    group = {"CHECK FIRST": 0, "FIX FIRST": 1, "NOT DUE": 3}
    invs.sort(key=lambda i: (group.get(i["step"], 2), -i["left"]))
    buckets = [("Not due yet", -10**6, 0), ("1 to 30 days late", 1, 30), ("31 to 60 days late", 31, 60),
               ("61 to 90 days late", 61, 90), ("Over 90 days late", 91, 10**6)]
    last = 4 + len(invs)
    L = [[{"v": a.name + ": who owes me", "s": "title"}], [{"v": "As of %s. Work from the top down." % today, "s": "note"}],
         [], [{"v": x, "s": "head"} for x in ("Do this", "Customer", "Invoice", "Due", "Days late", "Still owed",
                                               "What to do", "Money that may already be in", "Email", "Phone", "Notes")]]
    for i in invs:
        L.append([{"v": i["step"], "s": "flag" if i["step"] in ("CHECK FIRST", "FIX FIRST") else "strong"}, {"v": i["who"], "s": "wrap"},
                  i["no"], i["due"], {"v": max(i["late"], 0), "s": "int"}, {"v": i["left"] / 100, "s": "money"},
                  {"v": i["todo"], "s": "wrap"}, {"v": i["hit"], "s": "wrap"}, i["email"], i["phone"],
                  {"v": i["notes"], "s": "wrap"}])
    S = [[{"v": "How late is the money", "s": "title"}], [],
         [{"v": "", "s": "head"}, {"v": "Invoices", "s": "headr"}, {"v": "Owed", "s": "headr"}]]
    E, O = "'Who owes me'!$E$5:$E$%d" % last, "'Who owes me'!$F$5:$F$%d" % last
    for label, lo, hi in buckets:
        g = [i for i in invs if lo <= i["late"] <= hi]
        c = '%s,">=%d",%s,"<=%d"' % (E, max(lo, 0), E, hi)
        S.append([label, {"v": len(g), "s": "int", "f": "COUNTIFS(%s)" % c},
                  {"v": sum(i["left"] for i in g) / 100, "s": "money", "f": "SUMIFS(%s,%s)" % (O, c)}])
    tot = sum(i["left"] for i in invs)
    S.append([{"v": "Total owed", "s": "biglabel"}, {"v": len(invs), "s": "biglabel", "f": "SUM(B4:B8)"},
              {"v": tot / 100, "s": "big", "f": "SUM(C4:C8)"}])
    if bad:
        S += [[], [{"v": "Rows that could not be read, not in the total", "s": "flag"}]] + [[b] for b in bad]
    b = Book()
    b.sheet("Who owes me", L, [17, 24, 11, 12, 9, 13, 38, 42, 28, 15, 34], freeze=4, filter_row=4, landscape=True)
    b.sheet("How late", S, [44, 11, 15])
    b.save(a.out)
    print("Saved", a.out, "| as of", today)
    print("Total owed %s on %d invoices" % (usd(tot), len(invs)))
    for label, lo, hi in buckets:
        g = [i["left"] for i in invs if lo <= i["late"] <= hi]
        print("  %-20s %2d  %s" % (label, len(g), usd(sum(g))))
    chk = sum(i.get("in", i["left"]) for i in invs if i["step"] == "CHECK FIRST")
    print("May already be paid: %s" % usd(chk) if a.payments else
          "WARNING: no payments file, so nothing was checked against the bank. Ask for one before drafting emails.")
    for i in invs:
        print("- %s | %s | %s | %s | %d days late | %s%s%s" % (
            i["step"], i["who"], i["no"], usd(i["left"]), max(i["late"], 0), i["todo"],
            " | " + i["match"] + ": " + i["hit"] if i["hit"] else "", " | note: " + i["notes"] if i["notes"] else ""))
    for x in bad:
        print("COULD NOT READ", x)


if __name__ == "__main__":
    main()
