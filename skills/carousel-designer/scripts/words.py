"""Checks the words and the story before any picture is made. Used by make.py. Plain Python."""
import re

NEEDS = {"cover": ["head"], "point": ["head"], "number": ["number", "head"], "list": ["head", "items"], "compare": ["a", "b"], "quote": ["head"], "photo": ["photo", "head"],
         "payoff": ["head"], "cta": ["head", "action"]}
MAY = {"cover": ["text"], "point": ["n", "text"], "number": ["text"], "list": ["text"], "compare": ["head"], "quote": ["text"], "photo": ["text", "focus"], "payoff": ["text"], "cta": ["text"]}
ALL = ["type", "follows", "alt", "swipe", "color"]
HEAD = {"cover": 12, "point": 11, "number": 12, "list": 8, "quote": 22, "photo": 10, "payoff": 14, "cta": 11}
STOP = set("a an and are as at be but by can do does for from get go had has have he her here his how i if in into is isn't it it's its just like make may me more most my no not of off on one or our out over she so some than that that's the their them then there they they're this to up us was we were what when where which who why will with you you'll you're your yours don't doesn't every all about now also too very only next slide says say see before after first last tells ask asks answer answers reader".split())
HYPE = r"\b(?:unlock|elevate|game.?changer|supercharge|skyrocket|level up|revolutioni[sz]e|seamless|cutting.edge|leverage|in today's|dive in|secret sauce|10x|crush it|ultimate guide|you won't believe|this will blow your mind|let that sink in|here's the thing|read that again)\b"
EMOJI = re.compile("[\U0001F000-\U0001FAFF\u2600-\u27BF\u2B00-\u2BFF\uFE0F]")
NUM = {"two": 2, "three": 3, "four": 4, "five": 5, "six": 6, "seven": 7, "eight": 8, "nine": 9, "ten": 10}


def texts(s):
    out = [s.get(k, "") for k in ("number", "head", "text", "action")]
    for x in s.get("items", []):
        out += [x["t"], str(x.get("p", ""))] if isinstance(x, dict) else [x]
    for k in "ab":
        if isinstance(s.get(k), dict):
            out += [s[k].get("label", ""), s[k].get("text", "")]
    return [str(x) for x in out if x]


def count(t):
    return len(re.findall(r"[\w$%'\u2019.,-]*\w[\w%'\u2019]*", t))


def headline(s):
    if s.get("type") == "compare":
        return " / ".join("%s: %s" % (s[k].get("label", ""), s[k].get("text", "")) for k in "ab" if k in s)
    return " ".join(x for x in (str(s.get("number", "")), s.get("head", "")) if x).replace("\n", " ").replace("*", "")


def stems(t):
    out = set()
    for w in re.findall(r"[a-z0-9$][a-z0-9'$]*", t.lower().replace("\u2019", "'")):
        if w in STOP or len(w) < 3 and not w.isdigit():
            continue
        out.add(re.sub(r"(?:'s|ing|ed|es|s|er|ly)$", "", w) if len(w) > 4 else w.rstrip("s"))
    return out


def check(d, brand):
    bad, notes, ss = [], [], d["slides"]
    B, L = bad.append, notes.append
    if len(ss) != 10:
        L("there are %d slides. Ten is the plan. Fewer is fine when the idea is done sooner. Instagram takes up to 20." % len(ss))
    for i, s in enumerate(ss, 1):
        t = s.get("type")
        if t not in NEEDS:
            B("slide %d needs a type: %s" % (i, ", ".join(NEEDS)))
            continue
        miss = [k for k in NEEDS[t] if not s.get(k)]
        if miss:
            B("slide %d (%s) needs: %s" % (i, t, ", ".join(miss)))
            continue
        odd = [k for k in s if k not in NEEDS[t] + MAY[t] + ALL]
        if odd:
            B("slide %d (%s) doesn't use: %s. It takes %s" % (i, t, ", ".join(odd), ", ".join(NEEDS[t] + MAY[t])))
        tx = texts(s)
        n = sum(map(count, tx))
        if n > 42:
            B("slide %d has %d words. 42 is the most anybody reads before swiping." % (i, n))
        if t in HEAD and count(s["head"]) > HEAD[t]:
            B("slide %d headline has %d words. Keep a %s to %d." % (i, count(s["head"]), t, HEAD[t]))
        if t == "list":
            if not 2 <= len(s["items"]) <= 5:
                B("slide %d has %d lines in its list. Use 2 to 5." % (i, len(s["items"])))
            for x in s["items"]:
                y = x["t"] if isinstance(x, dict) else x
                if count(y) > 9:
                    B('slide %d list line is %d words, keep it to 9: "%s"' % (i, count(y), y))
        if t == "number" and len(str(s["number"])) > 8:
            B("slide %d number is too long to be big. 8 characters at most." % i)
        if t == "compare" and any(count(s[k].get("text", "")) > 16 or not s[k].get("label") or not s[k].get("text") for k in "ab"):
            B("slide %d needs a label and 16 words or fewer on each side." % i)
        if t == "point" and s["head"].count(".") + s["head"].count("?") > 2:
            B("slide %d looks like it makes more than one point. One slide, one point." % i)
        whole = " ".join(tx)
        if EMOJI.search(whole):
            B("slide %d has an emoji. Take it out." % i)
        if "\u2014" in whole:
            B("slide %d has a long dash. Use a period." % i)
        m = re.search(HYPE, whole, re.I)
        if m:
            B('slide %d says "%s". Say the plain thing.' % (i, m.group(0)))
        if i > 1:
            f = s.get("follows", "")
            if count(f) < 4:
                B('slide %d has no "follows". Write one line: what did slide %d leave open that this one answers?' % (i, i - 1))
            elif stems(f) and not (stems(f) & stems(" ".join(texts(ss[i - 2]))) and stems(f) & stems(whole)):
                B('slide %d doesn\'t follow from slide %d. "%s" has to use a real word from both slides. If it can\'t, they\'re in the wrong order or one is missing.' % (i, i - 1, f))
    types = [s.get("type") for s in ss]
    if types and types[0] != "cover":
        B("slide 1 should be a cover.")
    if types and types[-1] != "cta":
        B("the last slide should be a cta, with one next step.")
    if types.count("cta") > 1:
        B("only one cta. One next step is the rule.")
    if "payoff" not in types:
        B("there's no payoff slide. Somebody swiped nine times. Give them the thing you promised.")
    elif types.index("payoff") < len(types) - 4:
        B("the payoff comes too early, on slide %d. After it people leave. Put it near the end." % (types.index("payoff") + 1))
    run = 1
    for i in range(1, len(types)):
        run = run + 1 if types[i] == types[i - 1] else 1
        if run == 3:
            B("slides %d to %d all have the same layout (%s). Change the middle one." % (i - 1, i + 1, types[i]))
    if len(ss) >= 8 and len(set(types)) < 5:
        B("only %d kinds of slide in %d. Use at least 5, or every swipe looks the same." % (len(set(types)), len(ss)))
    if types and types[0] == "cover" and ss[0].get("head"):
        m = re.search(r"\b(\d{1,2}|%s)\b(?! ?(?:%%|am|pm|minutes?|hours?|days?|weeks?|months?|years?|dollars?|percent|feet|degrees|times|o'clock|in\b))" % "|".join(NUM), re.sub(r"[$\u00a3\u20ac][\d,.]+", "", ss[0]["head"].lower()))
        marked = [str(s["n"]) for s in ss if s.get("n")]
        if m:
            want = NUM.get(m.group(1)) or int(m.group(1))
            got = max(len(marked), max([len(s.get("items", [])) for s in ss]))
            if want != got and 2 <= want <= 12:
                B("the cover says %d, and the slides give %d. Number them with \"n\", or change the cover." % (want, got))
        if marked and [x for x in marked if x.isdigit()] != [str(k) for k in range(1, len([x for x in marked if x.isdigit()]) + 1)]:
            B("the numbered slides go %s. They should go 1, 2, 3." % ", ".join(marked))
        if re.match(r"(?:welcome|introducing|about|our services|tips|hello|hi )\b", ss[0]["head"].lower()):
            B("the cover is a label, not a reason to stop. Say the surprising or useful thing.")
        if brand["name"].lower() in ss[0]["head"].lower():
            B("the cover leads with the business name. Strangers don't know it yet. Lead with their problem.")
    heads = {}
    for i, s in enumerate(ss, 1):
        w = frozenset(stems(headline(s)))
        for j, v in heads.items():
            if w and v and len(w & v) / len(w | v) > .7:
                B("slides %d and %d say the same thing." % (j, i))
        heads[i] = w
    cap = d.get("caption", "")
    if not cap:
        B("there's no caption.")
    else:
        if len(cap.strip().split("\n")[0]) > 125:
            B("the caption's first line is %d characters. The rest hides after about 125." % len(cap.strip().split("\n")[0]))
        if EMOJI.search(cap) or "\u2014" in cap:
            B("the caption has an emoji or a long dash.")
        if len(re.findall(r"#\w+", cap)) > 5:
            B("more than 5 hashtags. Three is plenty.")
        if re.search(HYPE, cap, re.I):
            B('the caption says "%s". Say the plain thing.' % re.search(HYPE, cap, re.I).group(0))
    facts = [(i, x) for i, s in enumerate(ss, 1) for x in re.findall(r"[$\u00a3\u20ac]?\d[\d,.]*\d%?|\$\d|\d%", " ".join(texts(s)))]
    if facts:
        L("numbers to check against what the owner gave you: " + ", ".join("%s (slide %d)" % (x, i) for i, x in facts))
    return bad, notes
