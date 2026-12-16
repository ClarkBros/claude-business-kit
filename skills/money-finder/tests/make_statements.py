"""Builds the made-up practice statements and their answer keys. Every business, person and charge is invented.
Run: python3 make_statements.py      (same output every time)"""
import csv, json, os, random
from datetime import date, timedelta as td
HERE = os.path.dirname(os.path.abspath(__file__))

def month_iter(y, m, n):
    for _ in range(n):
        yield y, m
        m += 1
        if m == 13: y, m = y + 1, 1

class Book:
    def __init__(s): s.rows = []
    def add(s, d, desc, amt, kind=""): s.rows.append([d if isinstance(d, date) else date.fromisoformat(d), desc, round(amt, 2), kind])
    def monthly(s, day, desc, amts, start, kind=""):
        for (y, m), a in zip(month_iter(start[0], start[1], len(amts)), amts):
            if a is not None: s.add(date(y, m, day), desc() if callable(desc) else desc, a, kind)
def out_of(rows): return round(-sum(r[2] for r in rows if r[2] < 0), 2)
def into(rows): return round(sum(r[2] for r in rows if r[2] > 0), 2)
def subs(*pairs): return [["1", m, {"annual": a}] for m, a in pairs]
def save_key(name, key): json.dump(key, open(os.path.join(HERE, name + ".key.json"), "w"), indent=1)

# ---------------------------------------------------------------- A. twelve months, owner-run cleaning company, checking account
def dalton():
    R = random.Random(41); b = Book(); S = (2025, 12)
    ref = lambda: "".join(R.choice("0123456789ABCDEFGHJK") for _ in range(8))
    # subscriptions
    b.monthly(3, "INTUIT *QBOOKS ONLINE CL.INTUIT.COM CA", [-38.00]*12, S)
    b.monthly(5, "JOBBER SOFTWARE 8887217115 AB", [-69.00]*12, S)
    b.monthly(19, "HOUSECALLPRO.COM 858-842-5746 CA", [None]*5 + [-79.00]*7, S)
    b.monthly(8, "MAILCHIMP *MISC MAILCHIMP.COM GA", [-20.00]*6 + [-26.50]*6, S)
    b.monthly(11, "ADOBE *ACROPRO SUBS 408-536-6000 CA", [-19.99]*8 + [-23.99]*4, S)
    b.monthly(14, "GOOGLE *GSUITE_DALTONEX CC@GOOGLE.COM CA", [-14.40]*12, S)
    b.monthly(21, "GOOGLE *GOOGLE STORAGE G.CO/HELPPAY# CA", [-2.99]*12, S)
    b.monthly(6, "APPLE.COM/BILL 866-712-7753 CA", [-2.99]*12, S)
    b.monthly(24, "APPLE.COM/BILL 866-712-7753 CA", [None]*2 + [-12.99]*10, S)
    b.monthly(16, lambda: "DROPBOX*%s DROPBOX.COM CA" % ref(), [-11.99]*12, S)
    b.monthly(27, "NETFLIX.COM LOS GATOS CA", [-15.49]*7 + [-17.99]*5, S)
    b.monthly(9, "SPOTIFY USA 877-7781161 NY", [-11.99]*12, S)
    b.monthly(17, "ABC*ANYTIME FIT 4471 888-827-9262 TX", [-41.99]*12, S)
    b.monthly(13, "PADDLE.NET* SNAPRESIZE LONDON", [None]*3 + [-18.00]*9, S)
    b.monthly(26, "WHCS PREMIUM 8004410092 DE", [-24.95]*12, S)
    b.monthly(22, "CALENDLY LLC CALENDLY.COM GA", [-12.00]*12, S)
    b.monthly(4, "HULU 877-8244858 CA", [-18.99]*6 + [None]*6, S)                    # trap: cancelled in May
    # trials
    b.add("2026-07-12", "VIDVAULT PRO TRIAL VIDVAULT.IO", -1.00); b.monthly(19, "VIDVAULT PRO VIDVAULT.IO", [-49.00]*5, (2026, 7))
    b.add("2026-09-28", "BIZSCAN* PDF TOOLS CY", -0.99); b.monthly(5, "BIZSCAN* PDF TOOLS CY", [-39.99]*2, (2026, 10))
    # yearly
    b.add("2025-12-09", "SQSP* WEBSIT#184420 SQUARESPACE.COM NY", -276.00)
    b.add("2025-12-28", "DRI*NORTON LIFELOCK 877-294-5265 MN", -104.99)
    b.add("2026-01-12", "DNH*GODADDY.COM 480-505-8855 AZ", -44.34)
    b.add("2026-03-18", "SAMS CLUB MEMBERSHIP 888-746-7726 AR", -50.00)               # trap: not due soon
    # fixed and variable bills
    b.monthly(1, "OAKFIELD STORAGE & YARD RENT", [-385.00]*12, S)
    b.monthly(2, "FORD MOTOR CREDIT AUTOPAY", [-512.33]*12, S)
    b.monthly(7, "NEXT INSUR* POLICY NEXTINSURANCE CA", [-142.10]*7 + [-161.30]*5, S)
    b.monthly(15, "SPECTRUM 855-707-7328 MO", [-79.99]*11 + [-94.99], S)
    b.monthly(20, "DALTON UTILITIES ELEC PMT", [-x for x in (188.20,203.77,197.42,161.08,120.55,108.31,139.90,177.64,182.06,151.27,119.48,141.19)], S)  # trap
    b.monthly(23, "VERIZON WRLS MYVZ NV", [-x for x in (118.42,118.42,118.61,118.61,118.55,118.55,118.55,118.70,118.70,118.64,118.64,118.64)], S)  # trap: tax pennies
    b.monthly(12, "VERCEL DOMAINS PLUS", [-9.00]*5 + [-7.00]*7, S)                  # trap: price went down
    b.monthly(28, "WESTERN LEASE EQUIP PMT", [-236.00]*12, S)
    # charged twice
    b.add("2026-10-14", "PRESSURE PARTS DIRECT 706-555-0142 GA", -412.86); b.add("2026-10-14", "PRESSURE PARTS DIRECT 706-555-0142 GA", -412.86)
    b.add("2026-06-09", "TOOL BARN 418 DALTON GA", -189.97); b.add("2026-06-11", "TOOL BARN 418 DALTON GA", -189.97)
    b.add("2026-11-14", "PADDLE.NET* SNAPRESIZE LONDON", -18.00)
    # traps that look like doubles
    b.add("2026-04-21", "LOWES #01822 DALTON GA", -96.12); b.add("2026-04-21", "LOWES #01822 DALTON GA", -96.12); b.add("2026-04-27", "LOWES #01822 DALTON GA REFUND", 96.12)
    for d in ("2026-02-11", "2026-09-03"):
        for _ in "ab": b.add(d, "SQ *RIVER ROAST COFFEE DALTON GA", -5.85)
    b.add("2026-05-14", "SHELL OIL 57442 DALTON GA", -60.00); b.add("2026-05-14", "SHELL OIL 57442 DALTON GA", -60.00)
    b.add("2026-03-06", "CHECK 1041", -300.00, "check"); b.add("2026-03-06", "CHECK 1042", -300.00, "check")
    b.add("2026-06-19", "DELTA AIR 0062217784410 ATLANTA", -238.40); b.add("2026-06-19", "DELTA AIR 0062217784411 ATLANTA", -238.40)
    b.add("2026-08-05", "USPS PO 1225700 DALTON GA", -9.85); b.add("2026-08-06", "USPS PO 1225700 DALTON GA", -9.85)
    # fees, interest, late
    for d in ("2026-02-27", "2026-03-31", "2026-04-30", "2026-07-31"): b.add(d, "MONTHLY SERVICE FEE", -15.00, "fee")
    for d in ("2026-03-02", "2026-03-03", "2026-08-03"): b.add(d, "OVERDRAFT FEE FOR A $512.33 ITEM", -35.00, "fee")
    for d in ("2026-01-17", "2026-05-23", "2026-07-03", "2026-10-10"):
        b.add(d, "NON-CHASE ATM WITHDRAW DALTON GA", -100.00, "atm"); b.add(d, "NON-CHASE ATM FEE-WITH", -3.00, "fee")
    for d, a in (("2026-03-13", .54), ("2026-06-15", .54), ("2026-10-05", 1.20)): b.add(d, "FOREIGN TRANSACTION FEE", -a, "fee")
    for d in ("2026-04-09", "2026-09-10"): b.add(d, "LATE FEE WESTERN LEASE EQUIP", -39.00)
    b.monthly(25, "INTEREST CHARGE BUSINESS LINE OF CREDIT", [None]*3 + [-x for x in (41.18,40.02,38.77,44.61,43.90,42.15,40.88,39.61,38.02)], S)
    # refunds owed
    b.add("2026-08-04", "BLUE RIDGE RENTALS SECURITY DEPOSIT", -500.00)
    b.add("2026-05-04", "PINE HILL RENTALS DEPOSIT HOLD", -250.00); b.add("2026-05-12", "PINE HILL RENTALS DEPOSIT HOLD", 250.00)   # trap: came back
    b.monthly(10, "LEADPOPPER.COM 4155550188", [-59.00]*6, S); b.add("2026-05-20", "LEADPOPPER.COM REFUND", 59.00); b.add("2026-08-10", "LEADPOPPER.COM 4155550188", -59.00)
    # personal on the business account
    b.monthly(18, "LITTLE STEPS DANCE ACADEMY", [-85.00]*6 + [None]*3 + [-85.00]*3, S)
    for d, t, a in (("2025-12-20","TARGET 00014472 DALTON GA",142.55),("2026-02-13","BATH & BODY WORKS 1877",38.20),("2026-07-22","PLAYSTATION NETWORK 800-345-7669",69.99),("2026-08-15","AMC 4471 DALTON GA",54.60),("2026-11-08","OLD NAVY US 6120",88.14),("2026-06-27","PETSMART # 1204",61.75)): b.add(d, t, -a)
    # transfers and taxes
    b.monthly(28, "ONLINE TRANSFER TO SAV ...8841 TRANSACTION#: 20881734421", [-200.00]*12, S, "xfer")
    for d in ("2026-01-15", "2026-04-15", "2026-06-15", "2026-09-15"): b.add(d, "IRS USATAXPYMT 270542208811", -900.00)
    # everyday spend
    start, end = date(2025, 12, 1), date(2026, 11, 30); days = (end - start).days
    def spread(n, desc, lo, hi):
        for _ in range(n): b.add(start + td(R.randrange(days)), desc, -round(R.uniform(lo, hi), 2))
    spread(46, "SHELL OIL 57442 DALTON GA", 38, 92); spread(28, "QT 892 DALTON GA", 30, 80); spread(22, "KROGER 0512 DALTON GA", 24, 130)
    spread(20, "HOME DEPOT #6543 DALTON GA", 18, 260); spread(13, "LOWES #01822 DALTON GA", 15, 190); spread(12, "AMZN MKTP US*%s" % ref(), 11, 90)
    spread(14, "CHICK-FIL-A 0231 DALTON GA", 9, 34); spread(16, "SQ *RIVER ROAST COFFEE DALTON GA", 4, 12); spread(8, "TST* EL RANCHO GRILL DALTON GA", 22, 64)
    spread(11, "SOUTHEAST SOFTWASH SUPPLY", 60, 420); spread(6, "VISTAPRINT 866-207-4955", 25, 120); spread(5, "SUNPASS*ACC FL", 10, 20); spread(5, "CVS/PHARMACY #04471", 8, 40)
    d = date(2025, 12, 5)
    while d <= end: b.add(d, "ZELLE PAYMENT TO MARCUS T JPM99%s" % ref(), -320.00); d += td(14)                   # trap: helper pay
    b.add("2026-11-30", "QT 892 DALTON GA", -41.17)                                # so the statement really ends on Nov 30
    # money in
    b.monthly(5, "ZELLE PAYMENT FROM MAPLE RIDGE HOA", [650.00]*9 + [None]*3, S)
    d = date(2025, 12, 4)
    while d <= end: b.add(d, "STRIPE TRANSFER ST-%s" % ref(), R.uniform(380, 1150)); d += td(7)
    b.monthly(12, "ZELLE PAYMENT FROM BRIGHTWATER DENTAL", [480.00]*12, S)
    for d in ("2026-01-22", "2026-03-11", "2026-07-30", "2026-11-03"): b.add(d, "ZELLE PAYMENT FROM T BRANNON", R.choice((220, 260, 340)))     # trap: now and then customer
    for d in ("2025-12-16","2026-02-10","2026-03-24","2026-05-05","2026-06-16","2026-07-21","2026-09-01","2026-10-13","2026-11-17"): b.add(d, "REMOTE ONLINE DEPOSIT # 1", R.uniform(300, 900))
    rows = sorted(b.rows, key=lambda r: r[0]); bal = 1810.55; out = []
    for d, t, a, k in rows:
        bal = round(bal + a, 2); det = "CREDIT" if a > 0 else "CHECK" if k == "check" else "DEBIT"
        typ = {"fee": "FEE_TRANSACTION", "check": "CHECK_PAID", "atm": "ATM", "xfer": "ACCT_XFER"}.get(k, "ACH_CREDIT" if a > 0 else "DEBIT_CARD")
        out.append([det, d.strftime("%m/%d/%Y"), t, "%.2f" % a, typ, "%.2f" % bal, t.split()[1] if k == "check" else ""])
    out.reverse()                                                                  # this bank lists newest first
    with open(os.path.join(HERE, "a-cleaning-company.csv"), "w", newline="") as f:
        w = csv.writer(f); w.writerow(["Details", "Posting Date", "Description", "Amount", "Type", "Balance", "Check or Slip #"]); w.writerows(out)
    fuel = round(-sum(r[2] for r in rows if r[1].startswith(("SHELL", "QT "))), 2)
    save_key("a-cleaning-company", {"plants": [
      *subs(("QBOOKS",456.0),("JOBBER",828.0),("HOUSECALL",948.0),("MAILCHIMP",318.0),("ADOBE",287.88),("GSUITE",172.8),("GOOGLE STORAGE",35.88),("APPLE.COM",35.88),("APPLE.COM",155.88),("DROPBOX",143.88),("NETFLIX",215.88),("SPOTIFY",143.88),("ABC*ANYTIME",503.88),("SNAPRESIZE",216.0),("WHCS",299.4),("CALENDLY",144.0),("VIDVAULT",588.0),("BIZSCAN",479.88),("SQSP",276.0),("NORTON",104.99),("GODADDY",44.34),("SAMS CLUB MEM",50.0),("VERCEL",84.0)),
      *[["2", m, {}] for m in ("ABC*ANYTIME","SNAPRESIZE","WHCS","APPLE.COM")],
      ["3","PRESSURE PARTS",{"amount":412.86}],["3","TOOL BARN",{"amount":189.97}],["3","SNAPRESIZE",{"amount":18.0}],
      ["4","MAILCHIMP",{"old":20.0,"new":26.5}],["4","ADOBE",{"old":19.99,"new":23.99}],["4","NETFLIX",{"old":15.49,"new":17.99}],["4","NEXT INSUR",{"old":142.1,"new":161.3}],["4","SPECTRUM",{"old":79.99,"new":94.99}],
      ["5","VIDVAULT",{"amount":49.0}],["5","BIZSCAN",{"amount":39.99}],
      ["6","JOBBER+HOUSECALL",{}],["6","DROPBOX+GOOGLE STORAGE",{}],
      ["7","SQSP",{"date":"2026-12-09"}],["7","NORTON",{"date":"2026-12-28"}],["7","GODADDY",{"date":"2027-01-12"}],
      ["8","MONTHLY SERVICE FEE",{"amount":60.0}],["8","OVERDRAFT",{"amount":105.0}],["8","ATM FEE",{"amount":12.0}],["8","FOREIGN",{"amount":2.28}],
      ["9","INTEREST CHARGE",{"amount":369.14}],["9","LATE FEE",{"amount":78.0}],
      ["10","BLUE RIDGE RENTALS",{"amount":500.0}],["10","LEADPOPPER",{"amount":59.0}],
      ["11","*",{"lists_personal":["NETFLIX","SPOTIFY","LITTLE STEPS","TARGET","PLAYSTATION","KROGER"]}],
      ["12","MAPLE RIDGE",{"amount":650.0}], ["13","*",{"fuel":fuel}],
      ["14","*",{"due":["OAKFIELD","FORD MOTOR","QBOOKS","JOBBER","APPLE.COM","NEXT INSUR","MAILCHIMP","SPOTIFY","ADOBE","SNAPRESIZE","GSUITE","SQSP","BIZSCAN","VERCEL"],"not_due":["NETFLIX","HULU","SPECTRUM"]}],
      ["15","*",{"balance":bal}]],
     "traps": [["3","LOWES"],["3","RIVER ROAST"],["3","SHELL"],["3","CHECK"],["3","DELTA"],["3","USPS"],["3","MARCUS"],["3","APPLE"],["4","DALTON UTILITIES"],["4","VERIZON"],["4","VERCEL"],["1","HULU"],["1","MARCUS"],["7","SAMS CLUB"],["10","PINE HILL"],["10","LOWES"],["12","BRANNON"],["12","STRIPE"],["12","BRIGHTWATER"],["5","APPLE"],["1","SHELL"],["1","TRANSFER"],["8","OAKFIELD"]],
     "rows": len(rows), "out": out_of(rows), "in": into(rows)}); return len(rows)

# ---------------------------------------------------------------- B. card export: charges are POSITIVE, extra account columns
def card():
    R = random.Random(7); b = Book(); S = (2026, 3)
    b.monthly(4, "SHOPIFY* 318842201 SHOPIFY.COM IL", [39.00]*8, S); b.monthly(9, "KLAVIYO INC. SOFTWARE BOSTON MA", [45.00]*4+[60.00]*4, S)
    b.monthly(12, "OPENAI *CHATGPT SUBSCR SAN FRANCISCO CA", [20.00]*8, S); b.monthly(18, "CLAUDE.AI SUBSCRIPTION SAN FRANCISCO CA", [None]*4+[20.00]*4, S)
    b.monthly(21, "PP*CRAFTYFONTS 4029357733", [9.00]*8, S); b.monthly(26, "AUDIBLE*RT4K19 AMZN.COM/BILLNJ", [14.95]*8, S)
    b.monthly(15, "CANVA* I04312-2217 CANVA.COM DE", [15.00]*8, S); b.monthly(28, "PELOTON* MEMBERSHIP NY", [49.99]*8, S)
    b.add("2026-05-02", "LABELGENIE.APP FREE TRIAL", 0.00); b.monthly(9, "LABELGENIE.APP PRO PLAN", [29.00]*6, (2026, 5))
    b.add("2025-11-20", "AMAZON PRIME*2K41L AMZN.COM/BILL WA", 139.00)
    b.add("2026-09-16", "ULINE *SHIP SUPPLIES 800-295-5510 WI", 226.31); b.add("2026-09-17", "ULINE *SHIP SUPPLIES 800-295-5510 WI", 226.31)
    b.add("2026-07-07", "ETSY.COM*SUPPLYNEST", 64.20); b.add("2026-07-07", "ETSY.COM*SUPPLYNEST", 64.20); b.add("2026-07-10", "ETSY.COM*SUPPLYNEST", -64.20)  # trap
    for d in ("2026-04-28", "2026-06-28"): b.add(d, "LATE PAYMENT FEE", 40.00)
    b.monthly(28, "INTEREST CHARGE ON PURCHASES", [None, 31.07, 28.44, 33.90, 30.02, None, 18.80, 22.65], S)
    for d, a in (("2026-06-03", 2.14), ("2026-08-19", 3.66)): b.add(d, "FOREIGN TRANSACTION FEE", a)
    b.monthly(25, "AUTOPAY PAYMENT - THANK YOU", [-x for x in (400, 380, 410, 900, 350, 500, 450, 620)], S)
    for n, t, lo, hi in ((12,"STARBUCKS STORE 08812 AUSTIN TX",4,11),(9,"H-E-B #455 AUSTIN TX",20,110),(8,"JOANN STORES #2201",12,70),(10,"USPS.COM CLICKNSHIP 800-344-7779",8,30),(6,"MICHAELS STORES 1177",9,60),(5,"UBER *TRIP HELP.UBER.COM",9,28)):
        for _ in range(n): b.add(date(2026, 3, 1) + td(R.randrange(244)), t, round(R.uniform(lo, hi), 2))
    for _ in "ab": b.add("2026-08-08", "STARBUCKS STORE 08812 AUSTIN TX", 6.45)                                   # trap
    rows = sorted(b.rows, key=lambda r: r[0])
    with open(os.path.join(HERE, "b-card-positive-charges.csv"), "w", newline="") as f:
        w = csv.writer(f); w.writerow(["Date", "Description", "Card Member", "Account #", "Amount"])
        for d, t, a, _ in rows: w.writerow([d.strftime("%m/%d/%Y"), t, "J SAMPLE", "-31007", "%.2f" % a])
    save_key("b-card-positive-charges", {"plants": [*subs(("SHOPIFY",468.0),("KLAVIYO",720.0),("OPENAI",240.0),("CLAUDE",240.0),("CRAFTYFONTS",108.0),("AUDIBLE",179.4),("CANVA",180.0),("PELOTON",599.88),("LABELGENIE",348.0),("AMAZON PRIME",139.0)),
      ["2","CRAFTYFONTS",{}],["3","ULINE",{"amount":226.31}],["4","KLAVIYO",{"old":45.0,"new":60.0}],["5","LABELGENIE",{"amount":29.0}],["6","OPENAI+CLAUDE",{}],["7","AMAZON PRIME",{"date":"2026-11-20"}],
      ["8","FOREIGN",{"amount":5.8}],["9","LATE PAYMENT",{"amount":80.0}],["9","INTEREST CHARGE",{"amount":164.88}]],
      "traps": [["3","ETSY"],["3","STARBUCKS"],["10","ETSY"],["12","AUTOPAY"],["1","STARBUCKS"],["5","CANVA"]], "rows": len(rows), "out": into(rows), "in": out_of(rows)}); return len(rows)

# ---------------------------------------------------------------- C. semicolons, day first, money in / money out columns, junk lines on top, newest first
def union():
    R = random.Random(19); b = Book(); S = (2026, 1)
    b.monthly(2, "DD HARTWELL LETTINGS RENT", [-1150.00]*9, S); b.monthly(6, "ZOOM.US 888-799-9666", [-13.99]*9, S)
    b.monthly(8, "MSFT * E0400RXLP7 MSBILL.INFO", [-10.30]*9, S); b.monthly(11, "DD CITYGYM LEISURE", [-27.50]*4+[-32.00]*5, S)
    b.monthly(14, "DOCUSIGN INC", [-12.00]*9, S); b.monthly(17, "PANDADOC INC", [None]*3+[-19.00]*6, S); b.monthly(20, "FS *TYPESMITH FASTSPRING", [-7.50]*9, S)
    b.monthly(23, "DD HARBOUR VAN INSURANCE", [-88.40]*9, S); b.add("2026-02-03", "SKETCHLY TRIAL", -1.00); b.monthly(10, "SKETCHLY", [-24.00]*8, (2026, 2))
    b.add("2025-11-04", "NAMECHEAP* DOMAIN RENEWAL", -15.88)
    for _ in "ab": b.add("2026-08-12", "TRADEPOINT TIMBER", -301.75)
    for d in ("2026-04-30", "2026-07-31"): b.add(d, "UNARRANGED OVERDRAFT FEE", -12.00)
    b.add("2026-05-19", "NON-STERLING TRANSACTION FEE", -2.75); b.add("2026-06-02", "TOOLHIRE DEPOSIT", -150.00)
    b.monthly(1, "BACS CREDIT FERNBANK SCHOOL", [920.00]*6+[None]*3, S)
    d = date(2026, 1, 9)
    while d < date(2026, 9, 28): b.add(d, "CARD TAKINGS SUMUP PAYOUT", R.uniform(250, 1300)); d += td(7)
    for n, t, lo, hi in ((14,"SAINSBURYS S/MKTS",12,70),(12,"SHELL GARAGE M4",35,80),(9,"SCREWFIX DIRECT",9,95),(11,"GREGGS PLC",3,9)):
        for _ in range(n): b.add(date(2026, 1, 2) + td(R.randrange(268)), t, -round(R.uniform(lo, hi), 2))
    for _ in "ab": b.add("2026-03-13", "GREGGS PLC", -4.20)                                                       # trap
    rows = sorted(b.rows, key=lambda r: r[0]); bal = 2104.20; out = []
    for d, t, a, _ in rows:
        bal = round(bal + a, 2); out.append([d.strftime("%d/%m/%Y"), str(R.randrange(10**11, 10**12)), t, "" if a > 0 else "{:,.2f}".format(-a), "{:,.2f}".format(a) if a > 0 else "", "{:,.2f}".format(bal)])
    out.reverse()
    with open(os.path.join(HERE, "c-day-first-semicolons.csv"), "w", newline="", encoding="utf-8-sig") as f:
        f.write("Account name;Sample Joinery\nAccount number;40718842 / 20-11-06\nStatement period;04/11/2025 to 28/09/2026\n\n"); w = csv.writer(f, delimiter=";")
        w.writerow(["Transaction Date", "Reference", "Details", "Money Out", "Money In", "Running Balance"]); w.writerows(out)
    save_key("c-day-first-semicolons", {"plants": [*subs(("ZOOM",167.88),("MSFT",123.6),("CITYGYM",384.0),("DOCUSIGN",144.0),("PANDADOC",228.0),("TYPESMITH",90.0),("SKETCHLY",288.0),("NAMECHEAP",15.88)),
      ["2","TYPESMITH",{}],["3","TRADEPOINT",{"amount":301.75}],["4","CITYGYM",{"old":27.5,"new":32.0}],["5","SKETCHLY",{"amount":24.0}],["6","DOCUSIGN+PANDADOC",{}],["7","NAMECHEAP",{"date":"2026-11-04"}],
      ["8","OVERDRAFT",{"amount":24.0}],["8","NON-STERLING",{"amount":2.75}],["10","TOOLHIRE",{"amount":150.0}],["12","FERNBANK",{"amount":920.0}],["15","*",{"balance":bal}]],
      "traps": [["3","GREGGS"],["1","HARTWELL"],["1","SHELL"],["12","SUMUP"],["4","INSURANCE"]], "rows": len(rows), "out": out_of(rows), "in": into(rows)}); return len(rows)

# ---------------------------------------------------------------- D. no header row at all, personal checking (written after the finder, to test it cold)
def headerless():
    R = random.Random(88); b = Book(); S = (2026, 5); rec = "RECURRING PAYMENT AUTHORIZED ON 05/%s %s CARD 4471"
    b.monthly(1, "ROCKET MORTGAGE LOAN 3361774410", [-1284.11]*7, S); b.monthly(4, rec % ("03", "PEACOCK TV LLC 212-664-4444 NY"), [-7.99]*3+[-10.99]*4, S)
    b.monthly(9, rec % ("08", "YOUTUBEPREMIUM G.CO/HELPPAY# CA"), [-13.99]*7, S); b.monthly(12, rec % ("11", "PANDORA*MUSIC 866-729-5069 CA"), [-10.99]*7, S)
    b.monthly(15, rec % ("14", "EXPERIAN* CREDIT REPORT 479-343-6237 TX"), [-24.99]*7, S)
    b.monthly(18, "QUILLFORGE STUDIO", [-11.00]*7, S); b.monthly(22, "T-MOBILE*AUTO PAY 800-937-8997 WA", [-85.00]*7, S); b.monthly(25, "CITY WATER DEPT UTILITY", [-x for x in (44.1,51.9,63.2,60.4,48.8,41.0,39.7)], S)
    b.add("2026-08-16", "MEALMUSE INTRO OFFER", -2.00); b.monthly(23, "MEALMUSE", [-34.99]*4, (2026, 8))
    b.add("2025-12-30", "AAA MEMBERSHIP RENEWAL", -92.00)
    for _ in "ab": b.add("2026-11-02", "BRIGHTSIDE DENTAL GROUP", -145.50)
    b.add("2026-10-05", "CHECK 220", -75.00); b.add("2026-10-13", "CHECK 220", -75.00)
    for d in ("2026-06-30", "2026-07-31"): b.add(d, "MONTHLY SERVICE FEE", -10.00)
    b.add("2026-09-08", "OVERDRAFT FEE FOR A TRANSACTION POSTED ON 09/07", -35.00); b.add("2026-07-19", "LATE CHARGE ROCKET MORTGAGE", -51.36)
    d = date(2026, 5, 8)
    while d < date(2026, 11, 28): b.add(d, "HOLLOWAY FREIGHT PAYROLL PPD ID 9111111101", 1642.18); d += td(14)
    b.monthly(16, "ZELLE FROM K DELANEY ON 05/16 REF # WFCT0ABCD", [400.00]*4 + [None]*3, S)
    for n, t, lo, hi in ((16,"PUBLIX #1184 TAMPA FL",20,160),(12,"WAWA 5201 TAMPA FL",25,60),(9,"PANERA BREAD #601 TAMPA FL",9,28),(7,"TARGET T-1820 TAMPA FL",15,120),(4,"HOMEGOODS 0455",20,80)):
        for _ in range(n): q = date(2026, 5, 2) + td(R.randrange(207)); b.add(q, "PURCHASE AUTHORIZED ON %s %s S%012d CARD 4471" % (q.strftime("%m/%d"), t, R.randrange(10**12)), -round(R.uniform(lo, hi), 2))
    for _ in "ab": b.add("2026-06-13", "PURCHASE AUTHORIZED ON 06/13 REGAL CINEMAS 0714 TAMPA FL CARD 4471", -16.75)             # trap
    rows = sorted(b.rows, key=lambda r: r[0], reverse=True)
    with open(os.path.join(HERE, "d-no-header-row.csv"), "w", newline="") as f:
        w = csv.writer(f, quoting=csv.QUOTE_ALL)
        for d, t, a, _ in rows: w.writerow([d.strftime("%m/%d/%Y"), "%.2f" % a, "*", "", t])
    save_key("d-no-header-row", {"plants": [*subs(("PEACOCK",131.88),("YOUTUBE",167.88),("PANDORA",131.88),("EXPERIAN",299.88),("QUILLFORGE",132.0),("MEALMUSE",419.88),("AAA",92.0)),
      ["2","EXPERIAN",{}],["2","QUILLFORGE",{}],["3","BRIGHTSIDE",{"amount":145.5}],["3","CHECK 220",{"amount":75.0}],["4","PEACOCK",{"old":7.99,"new":10.99}],["5","MEALMUSE",{"amount":34.99}],["6","YOUTUBE+PANDORA",{}],["7","AAA",{"date":"2026-12-30"}],
      ["8","SERVICE FEE",{"amount":20.0}],["8","OVERDRAFT",{"amount":35.0}],["9","LATE CHARGE",{"amount":51.36}],["12","DELANEY",{"amount":400.0}]],
      "traps": [["3","REGAL"],["3","ROCKET"],["12","HOLLOWAY"],["1","ROCKET"],["1","PUBLIX"],["4","WATER"]], "rows": len(rows), "out": out_of(rows), "in": into(rows)}); return len(rows)

# ---------------------------------------------------------------- E. the text you get out of a PDF statement, no minus signs, sections, year only in the heading
def pdftext():
    R = random.Random(5); b = Book(); S = (2025, 11)
    b.monthly(3, "SQUARESPACE INC. SQSP.COM NY", [-23.00]*4, S); b.monthly(7, "XERO INC HTTPSWWW.XERO CO", [-42.00]*4, S); b.monthly(12, "FS *CLIPNEST FASTSPRING", [-12.95]*4, S); b.monthly(19, "INTUIT *QUICKBOOKS ONLINE", [-35.00]*2+[-40.00]*2, S)
    for _ in "ab": b.add("2025-12-11", "GRANGER TILE SUPPLY", -221.09); b.add("2026-01-16", "STARBUCKS 771 BOISE ID", -5.25)
    b.add("2026-01-08", "WIRE TRANSFER FEE", -25.00)
    for n, t, lo, hi in ((9,"MAVERIK FUEL 221",30,80),(6,"WINCO FOODS BOISE ID",25,120),(5,"STARBUCKS 771 BOISE ID",4,9)):
        for _ in range(n): b.add(date(2025, 11, 2) + td(R.randrange(116)), t, -round(R.uniform(lo, hi), 2))
    d = date(2025, 11, 6)
    while d < date(2026, 2, 27): b.add(d, "SQUARE INC SQ TRANSFER", R.uniform(300, 2100)); d += td(7)
    rows = sorted(b.rows, key=lambda r: r[0]); cols = "DATE      DESCRIPTION                                   AMOUNT"
    L = ["FIRST EXAMPLE BANK", "Statement period 11/01/2025 - 02/28/2026          Account number 000440718842", "", "Deposits and additions", cols]
    for q in (1, -1):
        if q < 0: L += ["Total deposits and additions      $%s" % "{:,.2f}".format(into(rows)), "", "Electronic withdrawals and purchases", cols]
        L += ["%s     %-45s %s" % (d.strftime("%m/%d"), t, "{:,.2f}".format(abs(a))) for d, t, a, _ in rows if a * q > 0]
    L += ["Total withdrawals      $%s" % "{:,.2f}".format(out_of(rows)), "Page 2 of 2"]
    open(os.path.join(HERE, "e-pdf-text.txt"), "w").write("\n".join(L))
    save_key("e-pdf-text", {"plants": [*subs(("SQUARESPACE",276.0),("XERO",504.0),("CLIPNEST",155.4),("QUICKBOOKS",480.0)),["2","CLIPNEST",{}],["3","GRANGER",{"amount":221.09}],["4","QUICKBOOKS",{"old":35.0,"new":40.0}],["6","XERO+QUICKBOOKS",{}],["8","WIRE",{"amount":25.0}]],
      "traps": [["3","STARBUCKS"],["1","STARBUCKS"],["12","SQUARE INC"]], "rows": len(rows), "out": out_of(rows), "in": into(rows)}); return len(rows)

if __name__ == "__main__": print("rows:", dalton(), card(), union(), headerless(), pdftext())
