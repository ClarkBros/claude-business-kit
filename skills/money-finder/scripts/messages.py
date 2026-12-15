"""Writes the messages the owner can send. Nothing is sent from here. Brackets mark what only the owner knows."""
from finder import nice, usd

def build(act):
    """Returns (headline, why line, where to send it, message)."""
    s = act["s"]; f = s.get("f") or {}; k = act["act"]; n = act["name"]; c = s.get("c"); t = c.t if c else {}
    how = t.get("cancel") or (t.get("via_how") + "." if t.get("via_how") else "Sign in and look for billing or plan. If there is no cancel button, send this.")
    per = usd(c.now) + " " + c.per.replace("monthly", "a month") if c else ""; who = t.get("desc", f.get("billed_as", ""))
    if k in ("cancel", "trial"):
        extra = " I signed up for a trial and did not mean to keep it. Please refund the charges since %s." % nice(f["date"]) if k == "trial" else ""
        return ("Find out what %s is, then cancel it" if s.get("undecoded") else "Cancel %s, unless you use it") % n, "%s each time. %s a year." % (usd(c.now) if c else usd(f["amount"]), usd(act["year"])), how, \
            "Subject: Please cancel my plan\n\nHi,\n\nPlease cancel my %s plan today and stop all future charges. It bills me %s and shows on my statement as \"%s\".%s\n\nThe email on the account is [your email]. Please reply to confirm the cancel date and that I won't be billed again.\n\nThanks,\n[Your name]" % (n.split(" at $")[0], per or usd(f.get("amount", 0)), who, extra)
    if k == "overlap":
        return "Pick one: %s or %s" % (n, s["pair"]), "You pay for two tools that do %s. Dropping %s saves %s a year." % (s["job"], n, usd(act["year"])), "Export your data first. " + how, \
            "Subject: Please cancel my %s plan\n\nHi,\n\nWe have moved to one system, so please cancel my %s plan (%s) at the end of this billing period. Before it closes, how do I download my records and files?\n\nThe account is under [your email]. Please confirm the last day and that billing has stopped.\n\nThanks,\n[Your name]" % (n, n, per)
    if k == "dup" and f["sure"] == "Sure":                       # the same check number, so it is the bank's to fix
        return "Ask your bank about %s" % n.lower(), "%s was paid on %s and again on %s." % (n, nice(f["first_date"]), nice(f["date"])), "Call your bank or message them in the app, with the check number.", \
            "Hi, %s for %s cleared my account twice, on %s and again on %s. I only wrote it once. Please reverse the second one and tell me how long it will take.\n\n[Your name]\n[Your phone]" % (n.lower(), usd(act["once"]), nice(f["first_date"]), nice(f["date"]))
    if k == "dup":
        when = "twice on %s" % nice(f["date"]) if f["date"] == f["first_date"] else "on %s and again on %s" % (nice(f["first_date"]), nice(f["date"]))
        return "Ask %s for %s back" % (n, usd(act["once"])), "Charged %s. No refund has come back." % when, "Email or call the seller first. Check you don't have two receipts.", \
            "Subject: Charged twice, please refund one\n\nHi,\n\nYou charged my card %s, %s each time. I only made one purchase, so please refund the second charge.\n\nOrder or receipt number: [number from your receipt]\nOn my statement it shows as: %s\n\nCan you confirm the refund and how many days it will take? I'd rather fix it with you than open a dispute with my bank.\n\nThanks,\n[Your name]\n[Your phone]" % (when, usd(act["once"]), who)
    if k in ("deposit", "refund", "after"):
        amt = usd(act["once"]); body = {"deposit": "I paid you a %s deposit on %s and it hasn't come back. Everything was returned on [date returned]. Please refund it, or tell me what is holding it up.", "refund": "You told me I would get %s back for my return on %s. It hasn't shown up. Please check on it and send me the refund confirmation number.", "after": "You refunded me and then charged me %s again on %s. I had canceled. Please refund it and make sure the account is fully closed."}[k] % (amt, nice(f["date"]))
        return "Get your %s back from %s" % (amt, n), f["note"], "Email or call them. Have the paperwork in front of you.", \
            "Subject: Waiting on my refund of %s\n\nHi,\n\n%s\n\nReference: [agreement, order or account number]\n\nThanks,\n[Your name]\n[Your phone]" % (amt, body)
    if k == "price":
        return "Ask %s for your old price" % n, f["note"], "Use chat or call, and ask for the person who handles cancels.", \
            "Hi, my bill went from %s to %s on %s. I'd like to stay, but not at that price. Can you put me back on the old rate, or tell me what plan or discount gets me close to it? If not, please tell me how to cancel.\n\n[Your name], account under [your email]" % (usd(f["old"]), usd(f["new"]), nice(f["date"]))
    if k == "fee":
        lines = "\n".join("- %s: %d, %s in all" % (x["name"], x["count"], usd(x["total"], True)) for x in act["fees"])
        return "Make one call about your fees", "%s a year in fees. Asking costs you one call." % usd(act["year"]), "Bank fees: call the number on the back of your card, or message in the bank app. Late fees: call whoever charged them.", \
            "Hi, I've been going through my account and I'm paying these fees:\n%s\n\nCan you refund any of them as a one-time courtesy? And is there an account type I qualify for that doesn't have the monthly fee?\n\n[Your name]" % lines
    if k == "customer":
        return "Check in with %s" % n, f["note"] + " At that pace it is %s a year." % usd(act["income"]), "Text or call. It can be as simple as an invoice that never went out.", \
            "Hi [first name], it's [your name] from [your business]. I was going through my books and the last payment I have from you is %s. Is everything okay on your end, and do you want me to get you back on the schedule? If something wasn't right, I'd like to hear it.\n\n[Your phone]" % nice(f["date"])

def everything(r):
    """The three to do first, then the rest, each as (act, headline, why, how, message)."""
    acts = list(r["first3"]); have = {(a["act"], a["name"]) for a in acts}
    for s in r["ledger"]:
        if s["act"] == "price" and s["c"].t["category"] == "Fun and streaming": continue        # streaming prices are not up for a chat
        if s["act"] != "fee" and (s["act"], s["name"]) not in have: acts.append({"act": s["act"], "name": s["name"], "year": s.get("year", 0), "once": s.get("once", 0), "s": s})
    fees = [s for s in r["ledger"] if s["act"] == "fee"]
    if fees and not any(a["act"] == "fee" for a in acts): acts.append({"act": "fee", "name": "bank and late fees", "year": round(sum(s["year"] for s in fees), 2), "once": 0, "s": fees[0], "fees": fees})
    for f in r["findings"][12]:
        if ("customer", f["name"]) not in have: acts.append({"act": "customer", "name": f["name"], "year": 0, "once": 0, "income": f["year"], "s": {"f": f}})
    return [(a, *build(a)) for a in acts]

def as_text(r):
    out = ["READY TO SEND", "Nothing here has been sent. Read each one, fill in the [brackets], and send it yourself.", ""]
    for i, (a, head, why, how, msg) in enumerate(everything(r), 1): out += ["=" * 60, "%d. %s" % (i, head), why, "How: " + how, "-" * 60, msg, ""]
    return "\n".join(out)
