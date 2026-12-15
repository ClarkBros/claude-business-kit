"""The 15 checks. Takes clean rows from reader.py, returns findings. Every number comes from the rows, nothing is guessed."""
import csv, os, re
from collections import defaultdict
from datetime import date, timedelta
from statistics import median, mean

HERE = os.path.dirname(os.path.abspath(__file__))
DECODER = os.path.join(HERE, "..", "references", "decoder.csv")
PROCESSORS = [  # billing companies that print their own name first
    (r"^PADDLE\.NET\s*\*\s*|^PADDLE\s*\*\s*", "Paddle", "You can look up any charge at paddle.net"),
    (r"^FS\s*\*\s*|^FSPRG\S*\s*|^FASTSPRING\s*\*?\s*", "FastSpring", "Their site, fastspring.com, has a charge lookup page"),
    (r"^PAYPAL\s*\*\s*|^PP\s*\*\s*", "PayPal", "In PayPal: Settings, Payments, Automatic payments"),
    (r"^DRI\s*\*\s*|^DIGITAL RIVER\s*", "Digital River", "Manage it on the software maker's own site"),
    (r"^2CO\.COM\s*\*\s*|^2CHECKOUT\S*\s*\*?\s*", "2Checkout", "The order email has a link to manage it"),
    (r"^CLEVERBRIDGE\S*\s*\*?\s*|^CBI\s*\*\s*", "Cleverbridge", "The order email has a link to manage it"),
    (r"^LEMSQZY\s*\*\s*|^LEMON ?SQUEEZY\s*\*?\s*", "Lemon Squeezy", "The order email has a link to manage it"),
    (r"^GUMROAD\S*\s*\*\s*", "Gumroad", "Manage it from your Gumroad library"),
    (r"^WHOP\S*\s*\*\s*", "Whop", "Manage it in Whop under billing"),
]
POS = re.compile(r"^(SQ \*|TST\*\s*|SP \*?|CKE\*|PY \*|BT\*|EB \*|ZSK\*|GLF\*)\s*")
BANKWORDS = re.compile(r"\b(POS|DEBIT CARD|DEBIT|CHECKCARD|PURCHASE AUTHORIZED ON|PURCHASE|RECURRING PAYMENT AUTHORIZED ON|RECURRING|CARD|VISA|MASTERCARD|MC|PREAUTHORIZED|PREAUTH|PMT|WEB|ACH|PPD|CCD|TEL|AUTOPAY|AUTO PAY|BILL ?PAY|ONLINE|ELECTRONIC|WITHDRAWAL|DD|REFUND|RETURN|REVERSAL|CREDIT|PENDING)\b")
GENERIC = re.compile(r"\b(FREE|TRIAL|INTRO|OFFER|INTRODUCTORY|PRO|PLAN|PLUS|PREMIUM|MONTHLY|ANNUAL|YEARLY|RENEWAL|RENEW|SUBSCRIPTION|SUBSCR|SUBS|MEMBERSHIP|MEMBER|INC|LLC|LTD|CO|CORP|PAYMENT|THE|BILL|HELP)\b")
STATES = set("AL AK AZ AR CA CO CT DE FL GA HI ID IL IN IA KS KY LA ME MD MA MI MN MS MO MT NE NV NH NJ NM NY NC ND OH OK OR PA RI SC SD TN TX UT VT VA WA WV WI WY DC AB BC ON QC CY".split())
DIGITAL = re.compile(r"\bPDF\b|\bAPPS?\b|\.APP\b|\.IO\b|\.AI\b|SOFTWARE|SAAS|\bSCAN|\bVPN\b|\bTRIAL\b|DIGITAL PLAN")
TRIALWORD = re.compile(r"\bTRIAL|\bINTRO")
YEARLY = re.compile(r"ANNUAL|YEARLY|RENEWAL|YRLY|1 ?YEAR|12 ?MONTH|MEMBERSHIP")
MANY_IN_ONE = ("Apple subscription", "Google purchase", "Microsoft subscription")

def usd(v, cents=None):
    cents = (abs(v) < 1000 and round(v) != round(v, 2)) if cents is None else cents
    return ("-" if v < 0 else "") + ("${:,.2f}" if cents else "${:,.0f}").format(abs(v))
def short(d): return d.strftime("%b ") + str(d.day)
def nice(d): return short(d) + d.strftime(", %Y")
def plural(n, w): return "%d %s%s" % (n, w, "" if n == 1 else "s")
KEEPCAP = set("AMC HOA USA UK IRS AAA UPS USPS QT BP CVS ATM PDF TV AT&T H&R DMV ADT HVAC BBQ II III NW SW NE SE".split())
def title(s):
    w = re.sub(r"\s+", " ", s).strip(" *-.,#&/").split()
    return " ".join(x if x in KEEPCAP or re.fullmatch(r"[B-DF-HJ-NP-TV-XZ&]{2,4}|[A-Z]\.?", x) else x.capitalize() for x in w)[:44]

BLANK = {"name": "", "brand": "", "what": "", "category": "Not sorted yet", "side": "either", "kind": "", "job": "", "hides": "", "cancel": "", "keep": False, "mine": False}
class Decoder:
    """references/decoder.csv, with the owner's own answers on top."""
    def __init__(s, extra=None):
        s.rows = []
        for path in [p for p in (extra, DECODER) if p]:
            mine = path == extra
            for r in csv.DictReader(open(path, encoding="utf-8-sig")):
                r = {k: (v or "").strip() for k, v in r.items() if k}; pat = r.get("pattern") or re.escape(r.get("match", "").upper())
                if pat: s.rows.append((re.compile(pat), {"name": r.get("name", ""), "brand": "y" if mine and r.get("name") else r.get("one_company", ""), "what": r.get("what_it_is") or r.get("note", ""), "category": r.get("category", ""), "side": r.get("side", "").lower(), "kind": r.get("kind", "").lower(), "job": r.get("job", ""), "hides": r.get("hides_the_product", ""), "cancel": r.get("how_to_cancel", ""), "keep": r.get("keep", "").lower().startswith("y"), "mine": mine}))
    def find(s, desc):
        mine = None
        for rx, r in s.rows:
            if not rx.search(desc): continue
            if r["mine"]: mine = mine or r; continue
            return {**r, **{k: v for k, v in mine.items() if v}} if mine else r
        return mine and {**BLANK, **{k: v for k, v in mine.items() if v}}

def clean(desc):
    """Returns (grouping key, readable name) with phone numbers, store numbers, cities and bank words taken off."""
    t = re.sub(r"\b1?-?\(?\d{3}\)?[- .]\d{3}[- .]?\d{4}\b|\b\d{3}-\d{7}\b|\b1?8(00|33|44|55|66|77|88)\d{7}\b", " ~ ", desc)
    t = re.sub(r"\b\d{1,2}/\d{1,2}(/\d{2,4})?\b", " ", t); t = BANKWORDS.sub(" ", t)
    dom = re.match(r"\W*([A-Z0-9-]+)\.(COM|APP|IO|NET|ORG|CO|AI|US|ME|DEV|TV|GG)\b", t)
    if dom: return dom[1], dom[1]
    toks = re.sub(r"[*_,;:|]", " ", t).split()
    if len(toks) > 2 and toks[-1] in STATES:
        toks.pop()
        if len(toks) > 2 and toks[-1] != "~": toks.pop()
    show = [x for x in toks if x != "~" and not re.search(r"\d{3,}", x) and not re.fullmatch(r"[#.\d-]+", x) and not re.search(r"\.(COM|IO|NET|APP|CO)\b", x)]
    show = [x for x in show if not (len(x) >= 6 and re.search(r"\d", x))]
    key = [x for x in GENERIC.sub(" ", " ".join(show)).split() if re.search(r"[A-Z]", x)]
    return " ".join(key[:3]) or " ".join(show[:3]) or desc[:20], " ".join(show) or desc

def label(x, dec):
    d = x["desc"]; proc = None
    for rx, who, how in PROCESSORS:
        if re.search(rx, d) and len(re.sub(rx, "", d)) > 2: proc = (who, how); d = re.sub(rx, "", d); break
    r = dec.find(x["desc"]) if proc and not dec.find(d) else dec.find(d)
    if proc and r and not r["mine"] and not r["brand"] and dec.find(d) is None: r = None
    core = re.sub(r"^ABC\s*\*\s*", "", POS.sub("", d))
    if proc: core = re.sub(r"\b(LONDON|DUBLIN|AMSTERDAM|LUXEMBOURG|BELFAST|SINGAPORE)\b.*$", "", core)
    key, show = clean(core)
    if r and not r["brand"] and not r["mine"] and r["kind"] in ("shop", "habit", "bill") and DIGITAL.search(d): r = None   # "PDF TOOLS" is software, not a hammer
    r = dict(r or BLANK); r["type_note"] = ""
    if not r["name"] or not r["brand"]: r["type_note"] = r["name"]; r["name"] = title(show)
    if r["kind"] in ("fee", "interest") or r["brand"] and r["name"] != "Google purchase": key = r["name"]
    if r["kind"] == "person" and not r["mine"]:
        key = title(re.sub(r"\b(ZELLE|VENMO|PAYMENT|CASH APP|CASHAPP|TO|TRANSFER|INSTANT)\b", " ", clean(d)[1])) or "A person"; r["name"] = "Paid to " + key
    if r["kind"] == "check": m = re.search(r"\d+", d); r["name"] = key = "Check " + (m.group() if m else "")
    if r["kind"] == "deposit": r["name"] = title(re.sub(r"\b(SECURITY|DAMAGE|HOLD|REFUNDABLE|DEPOSIT|DEP)\b", " ", show)) or "Deposit"
    if proc: r["hides"] = "y"; r["via"], r["via_how"] = proc
    x.update(key=key, **{k: r.get(k, "") for k in ("name", "what", "category", "side", "kind", "job", "hides", "cancel", "keep", "via", "via_how", "type_note", "brand")})

GENERIC_IN = re.compile(r"^(REMOTE |MOBILE |ONLINE |ATM |CASH |CHECK |BRANCH |COUNTER |CUSTOMER )*(DEPOSIT|CHECK|CASH|DEP)\b")
def label_income(x, spend_keys):
    d = x["desc"]
    if x["kind"] in ("transfer", "cardpay") and "STRIPE" not in d: x["flow"] = "moved"; x["category"] = "Moved between accounts"; return
    if re.search(r"REFUND|RETURN|REVERSAL|REBATE|CHARGEBACK|CASH ?BACK|STATEMENT CREDIT", d) or x["kind"] == "deposit" or (x["key"] in spend_keys and not re.search(r"ZELLE|VENMO|STRIPE|PAYOUT", d)):
        x["flow"] = "refund"; return
    if re.search(r"\bLOAN\b|ADVANCE|\bSBA\b|LINE OF CREDIT|FUNDING", d): x["flow"] = "borrowed"; x["category"] = "Borrowed money"; return
    n = re.sub(r"\b(ZELLE|VENMO|PAYMENT|FROM|TRANSFER|ACH|CREDIT|BACS|DIRECT|DEP|PPD|CCD|ID|CARD|TAKINGS|PAYOUT|INSTANT|REAL|TIME|WIRE|IN|FASTER|PAYMENTS|REMOTE|ONLINE)\b", " ", clean(d)[1])
    n = " ".join(w for w in n.split() if not re.fullmatch(r"(ST|ID|REF)-?[A-Z0-9]{0,4}|[A-Z]?\d+", w)); n = re.sub(r"\s+(ON|REF|ID|#).*$", "", n) or d
    gen = bool(GENERIC_IN.search(d)); n = "Deposits (no name shown)" if gen else title(n) or "Money in"
    x.update(flow="income", key="IN " + n.upper(), name=n, category="Money in", side="either", kind="income", what="", job="", hides="", generic_in=gen)

# ------------------------------------------------------------- repeating charges
PERIODS = [("monthly", 30.44, 24, 37, 12), ("every 2 weeks", 14, 12, 16, 26), ("weekly", 7, 5, 9, 52), ("every 3 months", 91.3, 82, 100, 4), ("yearly", 365.25, 350, 381, 1)]
class Chain:
    def __init__(s, tx, p): s.tx = tx; s.p = p; s.extra = []; s.variable = False; s.trial = None; s.seats = 1; s.dead = False
    first = property(lambda s: s.tx[0]["date"]); last = property(lambda s: s.tx[-1]["date"]); per = property(lambda s: s.p[0]); n = property(lambda s: len(s.tx))
    @property
    def now(s): return round(mean(-x["amount"] for x in s.tx[-3:]), 2) if s.variable else -s.tx[-1]["amount"]
    @property
    def yearly(s): return round(s.now * s.p[4] * s.seats, 2)
    def nxt(s, after):
        d = step(s.last, s.p, s.tx)
        while d <= after: d = step(d, s.p, s.tx)
        return d

def step(d, p, tx):
    """The next date one period on. Monthly plans keep their usual day of the month."""
    if p[0] in ("monthly", "every 3 months", "yearly"):
        dom = int(median(x["date"].day for x in tx)); k = {"monthly": 1, "every 3 months": 3, "yearly": 12}[p[0]]
        if p[0] == "monthly" and abs(d.day - dom) > 15: d = d + timedelta(days=8) if d.day > dom else d - timedelta(days=8)
        m = d.month - 1 + k; y = d.year + m // 12; m = m % 12 + 1
        for day in range(dom, 0, -1):
            try: return date(y, m, day)
            except ValueError: pass
    return d + timedelta(days=round(p[1]))

def walk(tx, p, pause=3):
    """Longest run of charges spaced one period apart (a skipped month or two is allowed)."""
    best = []
    for s in range(min(len(tx), 6)):
        run = [tx[s]]; i = s + 1
        while i < len(tx):
            hit = None
            for j in range(i, len(tx)):
                g = (tx[j]["date"] - run[-1]["date"]).days; k = max(1, round(g / p[1]))
                if k > pause + 1 or (p[0] == "yearly" and k > 1): break
                off = abs(g - k * p[1])
                if off <= (p[3] - p[2]) / 2 + (1 if k > 1 else 0):
                    if hit is None or off < hit[0] and (tx[j]["date"] - tx[hit[1]]["date"]).days < p[1] / 2: hit = (off, j)
                    else: break
            if hit is None: break
            run.append(tx[hit[1]]); i = hit[1] + 1
        if len(run) > len(best): best = run
    return best

def levels(c):
    """Price levels in order: [[price, [charges]], ...]"""
    runs = []
    for x in c.tx:
        a = -x["amount"]
        if runs and abs(a - runs[-1][0]) <= max(.011, .006 * runs[-1][0]): runs[-1][1].append(x)
        else: runs.append([a, [x]])
    return runs

def build_chains(tx, kind, after_trial):
    tx = sorted(tx, key=lambda x: x["date"]); chains, left = [], []
    if kind in ("habit", "ticket", "atm", "check", "transfer", "fee", "interest", "tax", "cardpay", "deposit"): return [], tx
    fixed_min = {"shop": 4, "person": 4, "": 2 if after_trial else 3}.get(kind, 2)
    if kind != "variable":
        clusters = []
        for x in sorted(tx, key=lambda x: -x["amount"]):
            a = -x["amount"]
            if clusters and a <= clusters[-1][0] * 1.03 + .005: clusters[-1][1].append(x)
            else: clusters.append([a, [x]])
        for a, c in clusters:
            c.sort(key=lambda x: x["date"])
            while c:
                best = None
                for p in PERIODS:
                    r = walk(c, p)
                    if len(r) >= (2 if p[0] == "yearly" else fixed_min) and (best is None or len(r) > len(best[0])): best = (r, p)
                if not best: break
                r, p = best; ids = {x["id"] for x in r}
                if kind in ("shop", "") and len(r) < .5 * len(c): break
                chains.append(Chain(r, p)); c = [x for x in c if x["id"] not in ids]
            left += c
    else: left = tx
    left.sort(key=lambda x: x["date"])
    singles = [Chain([x], PERIODS[0]) for x in left if kind not in ("shop", "person")]
    pool = sorted(chains + singles, key=lambda c: c.first); merged = True
    while merged:                                                # the same plan before and after a price change
        merged = False
        for a in pool:
            for b in pool:
                if a is b or a.last >= b.first or (a.n == 1 and b.n == 1): continue
                per = (a if a.n > 1 else b).p
                if per[0] in ("weekly", "yearly") or (a.n > 1 and b.n > 1 and a.per != b.per): continue
                g = (b.first - a.last).days; ratio = b.now / a.now if a.now else 99
                if per[2] <= g <= per[3] and .5 <= ratio <= 4 and abs((b.first - step(a.last, per, a.tx)).days) <= 6:
                    a.tx += b.tx; a.p = per; pool.remove(b); merged = True; break
            if merged: break
    chains = [c for c in pool if c.n > 1]; used = {x["id"] for c in chains for x in c.tx}; left = [x for x in tx if x["id"] not in used]
    if kind in ("variable", "bill", "sub", "") and not any(c.n >= max(3, .5 * len(tx)) for c in chains) and len(tx) >= 3:   # a bill whose size moves every month
        r = walk(tx, PERIODS[0], 1); am = [-x["amount"] for x in r]
        if len(r) >= 3 and len(r) >= .75 * len(tx) and (kind or max(am) < 1.6 * min(am)):
            c = Chain(r, PERIODS[0]); c.variable = True; chains = [c]; ids = {x["id"] for x in r}; left = [x for x in tx if x["id"] not in ids]
    for c in chains:
        if len(levels(c)) > max(3, c.n / 3) and c.n >= 4: c.variable = True
    for c in sorted(chains, key=lambda c: -c.n):                 # the same charge billed on top of the plan
        if c.per in ("monthly", "every 3 months", "yearly"):
            for x in list(left):
                near = [y for y in c.tx if abs(y["amount"] - x["amount"]) < .01 and abs((x["date"] - y["date"]).days) <= 12]
                if near: c.extra.append((near[0], x)); left.remove(x)
    for c in chains:                                             # billed twice on the same day every month = two seats, not a mistake
        for o in chains:
            if o is not c and c.seats and o.seats and abs(o.now - c.now) < .01 and o.n >= 3 and len({x["date"] for x in c.tx} & {x["date"] for x in o.tx}) >= 3: c.seats += o.seats; o.seats = 0
    return [c for c in chains if c.seats], left

SURE, LIKELY, CHECK = "Sure", "Likely", "Check this"
OFTEN_FORGOTTEN = {"gym": 3, "credit monitoring": 3, "security": 2, "audiobooks": 2, "news": 2, "dating": 2, "delivery membership": 2, "vpn": 2, "cloud storage": 1}
FORGOT_WORD = {"gym": "A gym", "security": "Antivirus", "audiobooks": "An audiobook plan", "news": "A news plan", "vpn": "A VPN", "credit monitoring": "Credit monitoring"}
NEED = {"Rent and space", "Loans and leases", "Insurance", "Utilities", "Phone and internet", "Groceries", "Fuel", "Taxes and licenses"}

def analyze(rows, notes, asof=None, balance=None, answers=None, expect=(), account="auto"):
    dec = Decoder(answers)
    for x in rows: label(x, dec); x["flow"] = "spend" if x["amount"] < 0 else ""; x["flags"] = []; x["generic_in"] = False
    rows = [x for x in rows if x["kind"] != "ignore"]
    has_card, has_bank = any(x["source"] == "card" for x in rows), any(x["source"] == "bank" for x in rows)
    for x in rows:
        if x["amount"] < 0 and (x["kind"] == "transfer" or x["kind"] == "cardpay" and has_card and has_bank): x["flow"] = "moved"
    spend_keys = {x["key"] for x in rows if x["amount"] < 0}
    for x in rows:
        if x["amount"] == 0: x["flow"] = "zero"
        elif x["amount"] > 0: label_income(x, spend_keys)
    start, end = rows[0]["date"], rows[-1]["date"]; now = asof or end
    core = [x["date"] for x in rows][int(len(rows) * .02)]       # one old yearly charge at the front should not stretch the averages
    avg_from = core if (core - start).days > 45 else start
    days = (end - avg_from).days + 1; months = max(days / 30.44, .25)
    spend = [x for x in rows if x["flow"] == "spend"]; refunds = [x for x in rows if x["flow"] == "refund"]
    groups = defaultdict(list)
    for x in rows:
        if x["flow"] in ("spend", "zero"): groups[x["key"]].append(x)
    for k in [k for k, v in groups.items() if any(TRIALWORD.search(x["desc"]) for x in v)]:      # the trial line and the real charge often have different names
        for o in list(groups):
            if o != k and k in groups and o.split()[0] == k.split()[0] and len(k.split()[0]) >= 5 and all(x["kind"] in ("", "sub") for x in groups[o]): groups[k] += groups.pop(o)

    subs, bills, singles, trials = [], [], [], []
    for key, tx in groups.items():
        tx.sort(key=lambda x: (x["date"], x["id"])); kind = tx[0]["kind"]; first = None; paid = [x for x in tx if x["amount"] < 0]
        if kind in ("", "sub") and len(tx) >= 2:                 # a tiny or zero first charge, then the real price
            for i, a in enumerate(tx[:-1]):
                rest = [y for y in tx[i + 1:] if y["amount"] < 0]; b = rest[0] if rest else None
                if b and -a["amount"] <= 5 and -b["amount"] >= max(3 * -a["amount"], 4) and 1 <= (b["date"] - a["date"]).days <= 40 and (key not in MANY_IN_ONE or TRIALWORD.search(a["desc"])):
                    # a real plan repeats one price; a shop does not
                    if TRIALWORD.search(a["desc"]) or kind == "sub" or i == 0 and len(rest) >= 2 and sum(1 for y in rest if abs(y["amount"] - b["amount"]) < .01) >= .8 * len(rest): first = a; paid = [x for x in paid if x["id"] != a["id"]]
                    break
        chains, left = build_chains(paid, kind, first is not None)
        for c in chains:
            t = c.tx[-1]; c.key = key; c.t = t; c.kind = kind; c.name = t["name"]; quiet = (end - c.last).days; undec = "cannot decode" in t["type_note"]
            c.active = quiet <= {"monthly": 45, "weekly": 15, "every 2 weeks": 24, "every 3 months": 110, "yearly": 409}[c.per]
            known = kind == "sub"; c.known = known or bool(t["brand"])
            if kind in ("", "shop") and first is None:           # not a known subscription, so it has to behave like one
                doms = [(x["date"].day - c.tx[0]["date"].day + 15) % 30 - 15 for x in c.tx]
                if c.n < (.8 if kind == "shop" else .6) * len(paid) or c.p[4] > 12 and c.n < 6 or c.p[4] <= 12 and max(doms) - min(doms) > 6: left += c.tx; c.extra = []; continue
            c.sure = SURE if known and c.n >= 3 and not undec else LIKELY if c.n >= 3 or known else CHECK
            is_sub = known or (kind == "" and not c.variable and c.now <= 150 and c.per != "weekly" and not re.search(r"\b(RENT|LEASE|LOAN|MORTGAGE|INSUR|TUITION)\b", t["desc"])) or kind == "shop"
            (subs if is_sub else bills).append(c)
        if first:
            after = [x for x in paid if x["date"] > first["date"]]
            c = next((c for c in chains if c.first <= first["date"] + timedelta(days=41) and c.last > first["date"]), None)
            f = {"first": first, "real": after[0], "chain": c, "last": after[-1]["date"], "total": round(-sum(x["amount"] for x in after), 2), "n": len(after)}; trials.append(f)
            if c: c.trial = f
        singles += [(x, kind) for x in left]
    by = defaultdict(list)                                       # Apple and Google bill several things under one name: tell them apart by price
    for c in subs: by[c.name].append(c)
    for n, cs in by.items():
        if len(cs) > 1:
            for c in cs: c.name = "%s at %s" % (n, usd(c.now))
    yearly, newish = [], []                                      # plans seen once: yearly ones, and brand new ones
    for x, kind in singles:
        hint = bool(YEARLY.search(x["desc"]))
        if any(t["real"] is x for t in trials) or any(c.key == x["key"] and c.per == "monthly" for c in subs): continue
        if kind == "sub" or hint and kind in ("", "shop", "bill"): (yearly if (end - x["date"]).days > 45 else newish).append((x, hint))
    surely_yearly = lambda x, hint: hint or x["job"] in ("security", "domains", "website") or x["key"] == "Amazon Prime"

    out = {k: [] for k in range(1, 16)}; alone = []; stakes = {}
    def flag(x, t):
        if t not in x["flags"]: x["flags"].append(t)
    def what(x): return "%s is the billing company, not the product. %s." % (x["via"], x["via_how"]) if x["via"] and not x["brand"] else x["what"].rstrip(".") + "." if x["what"] else ""

    # 1. subscriptions
    live = sorted([c for c in subs if c.active], key=lambda c: -c.yearly)
    for c in live:
        for x in c.tx: flag(x, "Subscription")
        out[1].append({"name": c.name, "billed_as": c.t["desc"], "date": c.last, "amount": c.now, "per": c.per, "year": c.yearly, "sure": c.sure, "note": "%s, %d charges seen" % (c.per, c.n) + (", %d seats or plans" % c.seats if c.seats > 1 else ""), "what": what(c.t), "cancel": c.t["cancel"] or c.t["via_how"]})
    for x, hint in yearly:
        if (now - x["date"]).days > 400: continue
        flag(x, "Subscription"); out[1].append({"name": x["name"], "billed_as": x["desc"], "date": x["date"], "amount": -x["amount"], "per": "looks yearly", "year": -x["amount"], "sure": LIKELY if surely_yearly(x, hint) else CHECK, "note": "charged once, %s" % nice(x["date"]), "what": what(x), "cancel": x["cancel"]})
    for x, hint in newish:
        flag(x, "Subscription"); out[1].append({"name": x["name"], "billed_as": x["desc"], "date": x["date"], "amount": -x["amount"], "per": "seen once", "year": None, "sure": CHECK, "note": "first seen %s. Monthly or yearly is not clear yet" % nice(x["date"]), "what": what(x), "cancel": x["cancel"]})
    out[1].sort(key=lambda f: -(f["year"] or 0)); sub_total = round(sum(f["year"] or 0 for f in out[1]), 2)
    ended = [{"name": c.name, "last": c.last, "amount": c.now} for c in subs if not c.active]

    # 2. probably forgotten
    for c in live:
        t = c.t; s = 0; why = []; undec = "cannot decode" in t["type_note"]; unk = t["kind"] == "" or undec
        if t["keep"]: continue
        if undec: s += 3; why.append("The name gives no clue what it is.")
        elif t["via"] and not t["job"] == "security": s += 3; why.append("It hides behind %s." % t["via"])
        elif t["hides"] and t["job"] != "website": s += 2; why.append("The billing name hides what it is.")
        elif unk: s += 2; why.append("This is not a name I know.")
        f = OFTEN_FORGOTTEN.get(t["job"], 0); s += f
        if f >= 2: why.append("%s is something people often stop using." % FORGOT_WORD.get(t["job"], "This"))
        if c.now <= 20: s += 1; why.append("Small enough to miss.")
        if c.trial: s += 1
        if s < 3: continue
        mystery = unk and not t["via"] or undec
        out[2].append({"name": c.name + (", whatever that is" if undec else ""), "billed_as": t["desc"], "date": c.last, "amount": c.now, "per": c.per, "year": c.yearly, "sure": CHECK, "note": " ".join(why), "what": what(t), "cancel": t["cancel"] or t["via_how"], "unknown": mystery})
        for x in c.tx: flag(x, "Maybe forgotten")
        stakes[id(c)] = {"group": "Subscriptions you may have forgotten", "year": c.yearly, "name": c.name, "sure": CHECK, "weight": .75 if s >= 4 else .6, "act": "cancel", "c": c, "undecoded": mystery}

    # 4. price went up
    for c in live + [b for b in bills if b.active and b.kind != "person"]:
        if c.variable: continue
        runs = levels(c)
        for i, (p, q) in enumerate(zip(runs, runs[1:])):
            if len(p[1]) < 2 or len(q[1]) < 2 and i + 2 < len(runs) or q[0] < p[0] * 1.015 or q[0] - p[0] < .25 or q[0] > runs[-1][0] + .01: continue
            up = round((q[0] - p[0]) * c.p[4], 2); k = len(q[1]); usage = bool(re.search(r"climbs|moves with|move with", c.t["what"]))
            f = {"name": c.name, "billed_as": c.t["desc"], "date": q[1][0]["date"], "old": p[0], "new": q[0], "amount": round(q[0] - p[0], 2), "year": up, "pct": round(100 * (q[0] / p[0] - 1)), "once": k == 1, "usage": usage, "sure": SURE if k >= 2 and c.known and c.key not in MANY_IN_ONE else LIKELY if k >= 2 else CHECK,
                 "note": "From %s to %s starting %s.%s%s" % (usd(p[0]), usd(q[0]), nice(q[1][0]["date"]), "" if k > 1 else " Only one bill at the new price so far.", " This one is priced by size, so either the rate rose or you moved up a level." if usage else "")}
            out[4].append(f); flag(q[1][0], "Price went up")
            if id(c) not in stakes: stakes[id(c)] = {"group": "Prices that went up", "year": up, "name": c.name, "sure": f["sure"], "weight": .45, "act": "price", "c": c, "f": f}
            elif stakes[id(c)]["act"] == "price": stakes[id(c)]["year"] = round(stakes[id(c)]["year"] + up, 2)
    out[4].sort(key=lambda f: -f["year"])

    # 5. trials
    for t in trials:
        c = t["chain"]; a, b = t["first"], t["real"]; price = c.now if c else -b["amount"]; on = c.active if c else (end - t["last"]).days <= 45
        yr = 0 if not on else c.yearly if c else round(price * 12, 2)
        f = {"name": b["name"], "billed_as": b["desc"], "date": b["date"], "amount": -b["amount"], "year": yr, "sure": SURE if "TRIAL" in a["desc"] and t["n"] >= 2 else LIKELY if t["n"] >= 2 else CHECK, "note": "Started at %s on %s, then %s, %s later. %s paid since.%s" % (usd(-a["amount"], True), nice(a["date"]), usd(-b["amount"]), plural((b["date"] - a["date"]).days, "day"), usd(t["total"]), "" if on else " It looks stopped now."), "what": what(b), "cancel": b["cancel"]}
        out[5].append(f); flag(b, "Trial became paid")
        if on and not b["keep"]: stakes[id(c) if c else id(b)] = {"group": "Free trials now charging you", "year": yr, "name": b["name"], "sure": LIKELY, "weight": .85, "act": "trial", "c": c, "f": f, "undecoded": not b["brand"]}

    # 6. same job twice
    jobs = defaultdict(dict)
    for c in live:
        if c.t["job"]: jobs[c.t["job"]].setdefault(c.t["name"], c)
    for j, g in jobs.items():
        if len(g) < (3 if j == "video streaming" else 2): continue
        cs = sorted(g.values(), key=lambda c: -c.yearly); low = cs[-1]; soft = j in ("video streaming", "AI assistant", "design", "music", "gym"); names = [c.t["name"] for c in cs]
        out[6].append({"name": " and ".join(names) if len(cs) == 2 else ", ".join(names), "billed_as": " + ".join(c.t["desc"] for c in cs), "date": max(c.last for c in cs), "amount": round(sum(c.yearly for c in cs), 2), "year": low.yearly, "sure": CHECK if soft else LIKELY, "job": j, "note": "%s do %s: %s. Dropping %s alone saves %s a year." % ("Both" if len(cs) == 2 else "These all", j, ", ".join("%s is %s a year" % (c.t["name"], usd(c.yearly)) for c in cs), low.t["name"], usd(low.yearly))})
        old = stakes.get(id(low))
        if not low.t["keep"] and (not old or old["act"] in ("price", "cancel")): stakes[id(low)] = {"group": "Two tools doing one job", "year": low.yearly, "name": low.t["name"], "sure": CHECK if soft else LIKELY, "weight": .5 if soft else .8, "act": "overlap", "c": low, "pair": names[0], "job": j}

    # 3. charged twice
    handled = set(); refund_used = set()
    def refunded(x):
        for r in refunds:
            if r["id"] not in refund_used and r["key"] == x["key"] and abs(r["amount"] + x["amount"]) < .01 and 0 <= (r["date"] - x["date"]).days <= 120: refund_used.add(r["id"]); return r
    def add_dup(a, b, sure, note):
        r = refunded(b); amt = -b["amount"]
        if r: alone.append({"name": b["name"], "date": b["date"], "amount": amt, "why": "it was charged twice, but one was refunded on %s" % nice(r["date"])}); return
        old = (now - b["date"]).days > 60
        out[3].append({"name": b["name"], "billed_as": b["desc"], "date": b["date"], "first_date": a["date"], "amount": amt, "sure": sure, "late": old, "note": note + " No refund has come back." + (" It is past 60 days, so ask the seller first." if old else "")}); flag(b, "Charged twice?"); flag(a, "Charged twice?")
        stakes["dup%d" % b["id"]] = {"group": "Charged twice", "once": amt, "name": b["name"], "sure": sure, "weight": {SURE: 1, LIKELY: .9, CHECK: .5}[sure] * (.8 if old else 1.5 if amt >= 50 else 1), "act": "dup", "f": out[3][-1]}
    chain_of = {x["id"]: c for c in subs + bills for x in c.tx}
    for c in subs + bills:
        for a, b in c.extra:
            a, b = sorted((a, b), key=lambda x: (x["date"], x["id"])); handled |= {a["id"], b["id"]}; gap = (b["date"] - a["date"]).days
            add_dup(a, b, LIKELY, "Billed %s on %s and again %s, for a %s plan." % (usd(-a["amount"]), nice(a["date"]), "the same day" if not gap else plural(gap, "day") + " later", c.per))
    for tx in groups.values():
        tx = sorted([x for x in tx if x["amount"] < 0], key=lambda x: (x["date"], x["id"])); on = defaultdict(set)
        for x in tx: on[x["amount"]].add(x["date"])
        set_prices = sum(1 for v in on.values() if len(v) >= 2) >= 3          # this shop charges the same few prices over and over
        for i, a in enumerate(tx):
            if a["id"] in handled: continue
            for b in tx[i + 1:]:
                gap = (b["date"] - a["date"]).days
                if gap > 3: break
                if b["id"] in handled or abs(a["amount"] - b["amount"]) > .005: continue
                amt = -a["amount"]; kind = a["kind"]; handled |= {a["id"], b["id"]}; often = len(on[a["amount"]] - {a["date"], b["date"]}) >= 2
                say = lambda w: alone.append({"name": b["name"], "date": b["date"], "amount": amt, "why": w})
                if kind in ("fee", "interest", "tax", "transfer", "cardpay", "deposit", "atm") or chain_of.get(a["id"]) and chain_of.get(a["id"]) is chain_of.get(b["id"]): break
                if kind == "check":
                    if a["desc"] == b["desc"]: add_dup(a, b, SURE, "The same check number was paid twice.")
                    break
                if kind == "habit":
                    if gap <= 1 and amt < 150: say("two buys at the same price %s is normal here" % ("on one day" if not gap else "a day apart"))
                    elif not gap: add_dup(a, b, CHECK, "Two charges of %s on one day." % usd(amt))
                    break
                if kind == "ticket": say("two seats or two nights usually show as two charges"); break
                if amt < 3 or kind == "person" and gap: break
                if often: say("you pay this exact price there often"); break
                if set_prices and (gap or amt < 100): say("this shop has set prices, so repeats are normal"); break
                whole = amt % 5 == 0; diff = a["exact"] != b["exact"]
                if gap and whole: break
                add_dup(a, b, LIKELY if not gap and not whole and not diff and not set_prices else CHECK, "%s to the cent, twice, %s.%s%s" % (usd(amt, True), "the same day" if not gap else plural(gap, "day") + " apart", " The order codes differ, so it could be two orders." if diff else "", " Could be two real visits. Check for two receipts." if gap else "")); break
    chk = defaultdict(list)
    for x in spend:
        if x["kind"] == "check" and re.search(r"\d{3,}", x["desc"]): chk[x["desc"]].append(x)
    for v in chk.values():
        if len(v) == 2 and not {v[0]["id"], v[1]["id"]} & handled: add_dup(v[0], v[1], SURE, "The same check number was paid twice.")
    out[3].sort(key=lambda f: -f["amount"])

    # 7. yearly renewals in the next 60 days
    ren = [(x, -x["amount"], step(x["date"], PERIODS[4], [x]), hint, False) for x, hint in yearly] + [(c.t, c.now, c.nxt(end), True, True) for c in subs + bills if c.per == "yearly" and c.active]
    for x, a, d, hint, two in sorted(ren, key=lambda r: r[2]):
        n = (d - now).days
        if 0 <= n <= 60 or -20 <= n < 0 and d > end:
            out[7].append({"name": x["name"], "billed_as": x["desc"], "date": d, "amount": a, "year": a, "days": n, "sure": SURE if two else LIKELY if surely_yearly(x, hint) else CHECK, "note": ("Due in %s" % plural(n, "day") if n > 0 else "Due about now") + ". Last charged %s on %s.%s" % (usd(a), nice(x["date"]), "" if two else " Seen once, so confirm it is yearly."), "what": what(x), "cancel": x["cancel"]}); flag(x, "Renews soon")

    # 8 and 9. fees and interest
    yr_scale = 1 if days >= 330 else 365.25 / max(days, 1)
    for num, kd in ((8, "fee"), (9, "interest")):
        g = defaultdict(list)
        for x in spend:
            if x["kind"] == kd: g[(x["name"], x["desc"] if kd == "interest" else "")].append(x); flag(x, "Fee" if num == 8 else "Interest or late fee")
        for (n, d_), v in sorted(g.items(), key=lambda kv: sum(x["amount"] for x in kv[1])):
            tot = round(-sum(x["amount"] for x in v), 2); each = {-x["amount"] for x in v}
            out[num].append({"name": n, "billed_as": v[-1]["desc"], "date": v[-1]["date"], "amount": tot, "count": len(v), "sure": SURE, "dates": [x["date"] for x in v], "note": ("%d times" % len(v) if len(v) > 1 else "Once") + (", %s each" % usd(min(each), True) if len(each) == 1 and len(v) > 1 else "") + ". " + ("Last one %s." % nice(v[-1]["date"]) if len(v) > 4 or len(v) == 1 else ", ".join(short(x["date"]) for x in v) + ".")})
            recent = [x for x in v if (end - x["date"]).days < 366]
            if recent and (num == 8 or "Late" in n): stakes["fee" + n + d_] = {"group": "Bank and late fees", "year": round(-sum(x["amount"] for x in recent) * (yr_scale if len(recent) > 1 else 1), 2), "name": n, "sure": SURE, "weight": .8, "act": "fee", "count": len(recent), "total": tot}

    # 10. money owed back
    for x in spend:
        if x["kind"] != "deposit": continue
        r = refunded(x); age = (now - x["date"]).days
        if r: alone.append({"name": x["name"] + " deposit", "date": x["date"], "amount": -x["amount"], "why": "the deposit came back on %s" % nice(r["date"])}); continue
        flag(x, "Deposit not back yet")
        if age < 30: continue
        out[10].append({"name": x["name"], "billed_as": x["desc"], "date": x["date"], "amount": -x["amount"], "sure": LIKELY, "note": "A deposit paid %d days ago. Nothing the same size has come back. If you still have the rental, it is not due yet." % age})
        stakes["dep%d" % x["id"]] = {"group": "Refunds that never came", "once": -x["amount"], "name": x["name"], "sure": LIKELY, "weight": .85, "act": "deposit", "f": out[10][-1]}
    for r in refunds:
        v = groups.get(r["key"], [])
        if r["id"] in refund_used or not v or v[0]["kind"] not in ("sub", ""): continue
        same = [x for x in v if abs(x["amount"] + r["amount"]) < .01]; before = [x for x in same if x["date"] <= r["date"]]; after = [x for x in same if (x["date"] - r["date"]).days >= 14]
        if before and after and (len(before) > 1 or any(c.key == r["key"] for c in subs)):
            amt = round(-sum(x["amount"] for x in after), 2); flag(after[0], "Billed after refund")
            out[10].append({"name": r["name"], "billed_as": after[-1]["desc"], "date": after[0]["date"], "amount": amt, "sure": CHECK, "note": "They refunded you on %s, then charged you again on %s. If you canceled, this is owed back." % (nice(r["date"]), nice(after[0]["date"]))})
            stakes["aft%d" % r["id"]] = {"group": "Refunds that never came", "once": amt, "name": r["name"], "sure": CHECK, "weight": .6, "act": "after", "f": out[10][-1]}
    for e in expect:                                             # returns the owner told us about: "2026-10-03|Store|84.10"
        d, who, amt = [p.strip() for p in e.split("|")]; d = date.fromisoformat(d); amt = float(amt.replace("$", "").replace(",", ""))
        hit = next((r for r in rows if r["amount"] > 0 and abs(r["amount"] - amt) < .01 and r["date"] >= d and who.upper().split()[0] in r["desc"]), None)
        if hit: alone.append({"name": who, "date": hit["date"], "amount": amt, "why": "the refund you asked about did arrive"}); continue
        out[10].append({"name": who, "billed_as": "you told us about this return", "date": d, "amount": amt, "sure": LIKELY if (end - d).days >= 14 else CHECK, "note": "You returned this on %s. No matching credit by %s." % (nice(d), nice(end))})
        stakes["exp" + e] = {"group": "Refunds that never came", "once": amt, "name": who, "sure": LIKELY, "weight": .9, "act": "refund", "f": out[10][-1]}
    out[10].sort(key=lambda f: -f["amount"])

    # 11. business and personal mixed
    side = defaultdict(lambda: defaultdict(list))
    for x in spend:
        if x["kind"] not in ("fee", "interest", "tax", "cardpay", "deposit"): side[x["side"]][x["name"]].append(x)
    tot = {s: round(-sum(x["amount"] for v in g.values() for x in v), 2) for s, g in side.items()}
    main = account if account != "auto" else "business" if tot.get("business", 0) >= tot.get("personal", 0) or any(re.search(r"STRIPE|SQUARE|SUMUP|BUSINESS", x["desc"]) for x in rows) else "personal"
    other = "personal" if main == "business" else "business"
    for n, v in sorted(side[other].items(), key=lambda kv: sum(x["amount"] for x in kv[1])):
        out[11].append({"name": n, "billed_as": v[-1]["desc"], "date": v[-1]["date"], "amount": round(-sum(x["amount"] for x in v), 2), "count": len(v), "sure": LIKELY if v[0]["category"] not in ("Eating out", "Shopping") else CHECK, "note": "%s, %s" % (v[0]["category"], plural(len(v), "charge"))})
        for x in v: flag(x, "Looks " + other)
    mix = {"main": main, "other": other, "other_total": tot.get(other, 0), "main_total": tot.get(main, 0), "either_total": tot.get("either", 0)}

    # 12. income that stopped
    inc = defaultdict(list)
    for x in rows:
        if x["flow"] == "income": inc[x["key"]].append(x)
    for v in inc.values():
        ds = sorted({x["date"] for x in v}); level = {x["amount"] for x in v}
        if len(ds) < 3 or v[0]["generic_in"]: continue
        gaps = [(b - a).days for a, b in zip(ds, ds[1:])]; g = median(gaps); quiet = (end - ds[-1]).days; steady = sum(1 for q in gaps if abs(q - g) <= max(4, .25 * g)) / len(gaps)
        if not (g <= 45 and quiet >= max(21, 1.5 * g) and quiet > max(gaps) * 1.1 and steady >= .6): continue
        if not (len(ds) >= 4 or steady == 1 and len(level) == 1) or not (g >= 6 and len(ds) >= 5 or len(level) <= 2): continue
        avg = round(mean(x["amount"] for x in v), 2); same = len(level) == 1
        mo = avg if same and 26 <= g <= 35 else round(sum(x["amount"] for x in v) / max((ds[-1] - ds[0]).days + g, g) * 30.44, 2)
        out[12].append({"name": v[0]["name"], "billed_as": v[-1]["desc"], "date": ds[-1], "amount": avg, "month": mo, "year": round(mo * 12, 2), "sure": LIKELY if steady >= .8 and len(ds) >= 4 else CHECK, "quiet": quiet, "note": "%d payments of %s%s, about every %d days. Nothing since %s, %d days before this statement ends." % (len(v), "" if same else "about ", usd(avg), g, nice(ds[-1]), quiet)}); flag(v[-1], "Last payment seen")
    out[12].sort(key=lambda f: -f["month"])

    # 13. where it goes
    cat = defaultdict(float); cnt = defaultdict(int)
    for x in rows:
        if x["flow"] in ("spend", "refund"): k = x["category"] or "Not sorted yet"; cat[k] -= x["amount"]; cnt[k] += x["flow"] == "spend"
    total = round(sum(cat.values()), 2)
    out[13] = cats = [{"name": k, "amount": round(v, 2), "month": round(v / months, 2), "share": round(100 * v / total, 1) if total else 0, "count": cnt[k]} for k, v in sorted(cat.items(), key=lambda kv: -kv[1]) if abs(v) > .004]

    # 14. next 14 days
    for c in subs + bills:
        if not c.active: continue
        d = c.nxt(now)
        while (d - now).days <= 14:
            out[14].append({"name": c.name, "billed_as": c.t["desc"], "date": d, "amount": c.now, "sure": CHECK if c.n < 3 else LIKELY if c.variable or c.kind == "person" or c.n < 4 else SURE, "note": ("About. This bill moves. " if c.variable else "") + c.per.capitalize()}); d = step(d, c.p, c.tx)
    for f in out[7]:
        if 0 < f["days"] <= 14 and not any(g["name"] == f["name"] and g["date"] == f["date"] for g in out[14]): out[14].append({"name": f["name"], "billed_as": f["billed_as"], "date": f["date"], "amount": f["amount"], "sure": f["sure"], "note": "Yearly renewal"})
    out[14].sort(key=lambda f: (f["date"], -f["amount"]))

    # 15. runway
    bals = [x for x in rows if x["balance"] is not None and x["source"] == "bank"]; bal = balance if balance is not None else bals[-1]["balance"] if bals and len({x["file"] for x in bals}) == 1 else None
    need = round(sum(c["month"] for c in cats if c["name"] in NEED), 2); spend_mo = round(total / months, 2); income_tot = round(sum(x["amount"] for x in rows if x["flow"] == "income"), 2)
    last_for = lambda per: None if bal is None or per <= 0 else max(0, int(bal / per * 30.44))
    out[15] = [{"balance": bal, "spend_month": spend_mo, "need_month": need, "income_month": round(income_tot / months, 2), "days": last_for(spend_mo), "days_need": last_for(need), "from_file": balance is None and bal is not None, "only_card": has_card and not has_bank}]

    led = sorted([s for s in stakes.values() if s.get("year", 0) > 0 or s.get("once", 0) > 0], key=lambda s: -(s.get("year") or s.get("once")))
    tally = defaultdict(float); once = defaultdict(float)
    for s in led:
        if s.get("year"): tally[s["group"]] += s["year"]
        else: once[s["group"]] += s["once"]
    unknown = defaultdict(lambda: [0, 0.0, ""])
    for x in spend:
        if x["category"] == "Not sorted yet": u = unknown[x["name"]]; u[0] += 1; u[1] = round(u[1] - x["amount"], 2); u[2] = x["desc"]
    order = lambda d: [(k, round(v, 2)) for k, v in sorted(d.items(), key=lambda kv: -kv[1])]
    res = {"findings": out, "subs_total": sub_total, "ended": ended, "alone": alone, "tally": order(tally), "once": order(once), "year": round(sum(tally.values()), 2), "back": round(sum(once.values()), 2), "start": start, "end": end, "now": now, "days": days, "months": round(months, 1), "rows": rows, "count": len(rows), "notes": notes, "mix": mix, "total_out": total, "total_in": income_tot,
           "unknown": sorted([(k, *v) for k, v in unknown.items()], key=lambda u: -u[2]), "scaled": yr_scale > 1 and any(s["act"] == "fee" for s in led), "ledger": led}
    res["first3"] = first_three(res); return res

def first_three(r):
    """Ranks by dollars, how sure we are, and how soon it matters. Fees count as one phone call."""
    acts = []; fees = [s for s in r["ledger"] if s["act"] == "fee"]
    for s in r["ledger"]:
        if s["act"] != "fee": acts.append({"act": s["act"], "name": s["name"], "year": s.get("year", 0), "once": s.get("once", 0), "score": (s.get("year", 0) + s.get("once", 0)) * s["weight"], "s": s})
    if fees:
        y = round(sum(s["year"] for s in fees), 2); acts.append({"act": "fee", "name": "bank and late fees", "year": y, "once": 0, "score": y * .7, "s": fees[0], "fees": fees})
    for f in r["findings"][12]: acts.append({"act": "customer", "name": f["name"], "year": 0, "once": 0, "income": f["year"], "score": min(f["year"] * .3, 1500), "s": {"f": f}})
    acts.sort(key=lambda a: -a["score"]); return acts[:3]
