#!/usr/bin/env python3
"""Money finder. Reads a bank or card statement and writes a report, a spreadsheet and ready messages.

  python3 money_finder.py statement.csv [more.csv statement.pdf pasted.txt] --out results
Options
  --today 2026-12-01     count due dates from this day (default: the last day on the statement)
  --balance 4200         money in the bank now, for the runway
  --expect "2026-10-03|Store name|84.10"   something you returned, to see if the refund came (repeat it for more)
  --answers answers.csv  what the owner told you about names (see references/answers-example.csv)
  --account business     or personal. Default works it out
  --dates dmy            force day first dates (or mdy)
  --flip yes|no          force charges-are-positive on or off
  --clean-only           only write statement-clean.csv with account numbers removed
"""
import argparse, csv, json, os, sys
from datetime import date
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import finder, messages, reader, report, xlsx_out

def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("files", nargs="+"); ap.add_argument("--out", default="money-finder-results"); ap.add_argument("--today", type=date.fromisoformat); ap.add_argument("--balance", type=lambda s: float(s.replace("$", "").replace(",", "")))
    ap.add_argument("--expect", action="append", default=[]); ap.add_argument("--answers"); ap.add_argument("--account", choices=["auto", "business", "personal"], default="auto")
    ap.add_argument("--dates", choices=["dmy", "mdy"]); ap.add_argument("--flip", choices=["auto", "yes", "no"], default="auto"); ap.add_argument("--label", help="a line for the bottom of the report"); ap.add_argument("--clean-only", action="store_true")
    a = ap.parse_args(); p = lambda n: os.path.join(a.out, n)
    rows, notes = reader.read_all(a.files, a.flip, a.dates); os.makedirs(a.out, exist_ok=True)
    with open(p("statement-clean.csv"), "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f); w.writerow(["Date", "Description", "Amount"])
        for x in rows: w.writerow([x["date"], ("'" if x["desc"][0] in "=+@" else "") + x["desc"], "%.2f" % x["amount"]])
    print("Account and card numbers removed. Clean copy: %s (%d lines)" % (p("statement-clean.csv"), len(rows)))
    for n in notes: print("note:", n)
    if a.clean_only: return
    r = finder.analyze(rows, notes, asof=a.today, balance=a.balance, answers=a.answers, expect=a.expect, account=a.account); r["label"] = a.label
    with open(p("report.html"), "w", encoding="utf-8") as f: f.write(report.build(r))
    with open(p("messages.txt"), "w", encoding="utf-8") as f: f.write(messages.as_text(r))
    xlsx_out.workbook(p("transactions.xlsx"), r)
    with open(p("findings.json"), "w", encoding="utf-8") as f: json.dump({k: r[k] for k in ("year", "back", "tally", "once", "findings", "alone", "unknown", "notes")}, f, default=str, indent=1)
    F = r["findings"]; u = finder.usd
    print("\n%s to %s: in %s, out %s" % (r["start"], r["end"], u(r["total_in"], True), u(r["total_out"], True)))
    print("UP TO %s A YEAR, plus %s to ask for back" % (u(r["year"]), u(r["back"], True)))
    for k, v in r["tally"]: print("   %-40s %s a year" % (k, u(v)))
    for k, v in r["once"]: print("   %-40s %s once" % (k, u(v, True)))
    for k, t in report.TITLES.items():
        print("\n%d. %s" % (k, t))
        if k == 13:
            for c in F[13][:8]: print("   %-28s %10s  %5s%%" % (c["name"], u(c["amount"], False), c["share"]))
        elif k == 15: x = F[15][0]; print("   balance %s, spending %s a month, must-pay %s a month: %s / %s" % (u(x["balance"]) if x["balance"] is not None else "not known", u(x["spend_month"]), u(x["need_month"]), report.span(x["days"]), report.span(x["days_need"])))
        elif not F[k]: print("   nothing found")
        else:
            for f in F[k]: print("   [%s] %s  %s  %s%s  %s" % (f["sure"], f["date"], f["name"], u(f["amount"], True), "  (%s a year)" % u(f["year"]) if f.get("year") else "", f.get("note", "")))
    if r["unknown"]:
        print("\nNames it could not place. Work these out, put them in answers.csv, run again:")
        for n, c, t, d in r["unknown"][:20]: print("   %s | %s | %s | %s" % (n, finder.plural(c, "charge"), u(t, True), d))
    print("\nDo these first:" if messages.everything(r) else "\nNothing to chase here.")
    for i, (x, h, w, how, m) in enumerate(messages.everything(r)[:3]): print("   %d. %s. %s" % (i + 1, h, w))
    print("\nWrote report.html, transactions.xlsx, messages.txt, findings.json and statement-clean.csv in", a.out)
if __name__ == "__main__": main()
