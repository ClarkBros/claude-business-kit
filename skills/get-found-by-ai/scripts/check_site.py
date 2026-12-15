#!/usr/bin/env python3
"""Can AI find this business? Checks a website and writes the fixes.

  python3 check_site.py https://yoursite.com --out ai-check
  python3 check_site.py https://yoursite.com --out ai-check --facts facts.json --review review.json

facts.json   what the owner told you: name, owner, who, city, state, zip, street, phone, email,
             hours, type, services (list), areas (list), online (true or false)
review.json  checks you read yourself and want to correct: {"4": {"status": "pass", "proof": "..."}}
Python 3.8 or newer. Nothing to install. It only reads the site. It never changes it."""
import argparse, datetime, json, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from crawl import Site
from checks import Checker, NAMES
from fixes import Fixer
import report


def main():
    for stream in (sys.stdout, sys.stderr):
        if hasattr(stream, "reconfigure"):
            stream.reconfigure(encoding="utf-8", errors="replace")
    a = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    a.add_argument("url")
    a.add_argument("--out", default="ai-check", help="folder to write to")
    a.add_argument("--facts", help="json file of true facts from the owner")
    a.add_argument("--review", help="json file of checks you corrected after reading the page")
    a.add_argument("--pages", type=int, default=25, help="how many pages to read, 25 at most")
    a.add_argument("--delay", type=float, default=1.0, help="seconds between pages")
    a.add_argument("--owner", action="store_true", help="it is your own site, so read pages robots.txt closes to other tools")
    a.add_argument("--card", action="store_true", help="also write card.html, a 1080 by 1350 score card")
    a.add_argument("--show-as", help="address to print instead of the real one (for a test copy of a site)")
    a.add_argument("--note", default="", help="one short line to add to the report")
    o = a.parse_args()
    load = lambda p: json.load(open(p, encoding="utf-8")) if p else {}
    facts, review = load(o.facts), load(o.review)
    print("Reading %s" % o.url)
    site = Site(o.url, o.pages, o.delay, o.owner, print)
    if site.home_reply.status != 200:
        sys.exit("\nThe homepage did not open (%s). No score was made.\nCheck the address. If it opens in your browser, the site may be turning away automatic tools.\nThen paste the page text into the chat and do the 15 checks by hand (references/checks-by-hand.md)." % (site.home_reply.status or site.home_reply.error or "no answer"))
    chk = Checker(site, facts)
    res = chk.run()
    for k, v in review.items():
        n = int(k)
        if n not in NAMES or v.get("status") not in ("pass", "fail", "unknown") or not v.get("proof"):
            sys.exit("review.json: check %s needs a status (pass, fail or unknown) and a proof line" % k)
        res[n].update(status=v["status"], proof=v["proof"], notes=res[n]["notes"] + ["Read by hand."])
    fx = Fixer(chk)
    files = fx.build()
    show = lambda t: t.replace(site.base, o.show_as.rstrip("/")) if o.show_as else t
    os.makedirs(os.path.join(o.out, "fixes"), exist_ok=True)
    rpath = os.path.join(o.out, "results.json")
    last = None
    if os.path.exists(rpath):
        try:
            last = json.load(open(rpath, encoding="utf-8"))
        except ValueError:
            pass
    for old in (last or {}).get("files", []):  # clear only files this tool wrote last time, and keep the filled-in test sheet
        p = os.path.join(o.out, "fixes", os.path.basename(old))
        if os.path.exists(p) and old != "ai-test.csv":
            os.remove(p)
    for name, text in files.items():
        p = os.path.join(o.out, "fixes", name)
        if name == "ai-test.csv" and os.path.exists(p):
            continue
        with open(p, "w", encoding="utf-8-sig" if name.endswith(".csv") else "utf-8", newline="\n") as f:
            f.write(show(text))
    today = datetime.date.today()
    date = "%s %d, %d" % (today.strftime("%B"), today.day, today.year)
    score = sum(r["status"] == "pass" for r in res.values())
    ctx = {"results": res, "by_check": fx.by_check, "name": chk.name or (o.show_as or site.base).split("//")[-1], "url": (o.show_as or site.base).split("//")[-1], "date": date, "pages": len(site.pages),
           "bots": chk.bots(), "blanks": fx.blanks(), "left": site.left, "note": o.note, "last": last if last and last.get("date") != date else None, "nfiles": len([f for f in files if f not in ("START-HERE.txt", "ai-test.csv")])}
    with open(os.path.join(o.out, "report.html"), "w", encoding="utf-8") as f:
        f.write(show(report.build(ctx)))
    if o.card:
        with open(os.path.join(o.out, "card.html"), "w", encoding="utf-8") as f:
            f.write(show(report.card(ctx)))
    with open(rpath, "w", encoding="utf-8") as f:
        f.write(show(json.dumps({"site": site.base, "date": date, "score": score, "files": list(files), "checks": list(res.values()), "read": [p.path for p in site.pages],
                                 "learned": {"name": chk.name, "city": chk.city, "state": chk.state, "services": chk.services, "phones": [v[0] for v in chk.phones.values()]}}, indent=1, ensure_ascii=False)))
    print("\n%d of 15 pass\n" % score)
    for n, r in res.items():
        print("%-7s %2d. %s\n            %s" % ({"pass": "PASS", "fail": "FIX", "unknown": "?"}[r["status"]], n, r["name"], show(r["proof"])))
    print("\nReport: %s\nFixes:  %s" % (os.path.join(o.out, "report.html"), os.path.join(o.out, "fixes")))


if __name__ == "__main__":
    main()
