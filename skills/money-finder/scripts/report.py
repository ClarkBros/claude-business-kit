"""Writes the one-page report. One HTML file, no outside links, works offline on a phone."""
from datetime import timedelta
from html import escape as e
from finder import nice, plural, usd
import messages

CSS = """
:root{--ink:#000;--soft:#595959;--line:#d6d6d6;--red:#d4181f;--wash:#fff1f1;color-scheme:light}
*{box-sizing:border-box}html{scroll-behavior:smooth;-webkit-text-size-adjust:100%}
body{margin:0;background:#fff;color:var(--ink);font:17px/1.5 -apple-system,BlinkMacSystemFont,"Segoe UI",Roboto,"Helvetica Neue",Arial,sans-serif;font-variant-numeric:tabular-nums}
a{color:inherit}.wrap{max-width:1120px;margin:0 auto;padding:0 20px}
h1,h2,h3,p,ol,ul{margin:0;padding:0}ol,ul{list-style:none}
.hero{padding:26px 0 34px}.meta{color:var(--soft);font-size:15px}
h1{font-size:29px;line-height:1.12;letter-spacing:-.025em;font-weight:750;margin-top:22px;text-wrap:balance}
.big{position:relative;display:inline-block;margin:20px 0 16px;padding:20px 28px 24px 18px;font-size:clamp(74px,22.6vw,112px);line-height:.95;font-weight:850;letter-spacing:-.06em;white-space:nowrap}
.big svg{position:absolute;inset:-6px -2px -6px -12px;width:calc(100% + 14px);height:calc(100% + 12px);overflow:visible;pointer-events:none}
.big path{fill:none;stroke:var(--red);stroke-width:5;stroke-linecap:round;vector-effect:non-scaling-stroke}
.big.long{font-size:clamp(58px,17.5vw,100px)}
.after{font-size:29px;line-height:1.12;letter-spacing:-.025em;font-weight:750}.back{font-size:20px;line-height:1.35;margin-top:12px}.back b{color:var(--red)}
.tally{margin-top:26px}.tally div{display:flex;justify-content:space-between;gap:16px;padding:9px 0;border-top:1px solid var(--line);font-size:17px}
.tally div b{font-weight:700;white-space:nowrap}.tally .sum{border-top:2px solid #000;border-bottom:5px double #000;font-weight:800;font-size:19px}.tally .gap{border:0;padding:8px 0 0}.tally .gap+div{border-top:0}
.fine{color:var(--soft);font-size:15px;line-height:1.45}
.jump{display:inline-flex;align-items:center;min-height:50px;margin:20px 0 14px;padding:0 22px;background:var(--red);color:#fff;font-weight:700;text-decoration:none;border-radius:4px}
:focus-visible{outline:3px solid #000;outline-offset:3px}.three :focus-visible{outline-color:#fff}
nav h2{font-size:22px;letter-spacing:-.02em;margin-bottom:6px}nav{padding:26px 0 10px;border-top:5px solid #000}
nav a{display:grid;grid-template-columns:30px 1fr auto;gap:4px;align-items:center;min-height:44px;padding:7px 0;border-top:1px solid var(--line);text-decoration:none;font-size:16px;line-height:1.25}
nav a span:first-child{color:var(--soft)}nav a b{text-align:right;white-space:nowrap}nav a.none b{color:var(--soft);font-weight:400}nav a:hover b{color:var(--red)}
section{padding:34px 0 8px;scroll-margin-top:8px}section>header{display:grid;grid-template-columns:1fr auto;gap:2px 16px;align-items:end;border-top:2px solid #000;padding-top:12px;margin-bottom:6px}
section h2{font-size:24px;line-height:1.15;letter-spacing:-.025em;font-weight:780;text-wrap:balance}section h2 i{font-style:normal;color:var(--red);margin-right:.3em}
.total{font-size:26px;font-weight:820;letter-spacing:-.035em;text-align:right;white-space:nowrap;line-height:1.1}.total small{display:block;font-size:14px;font-weight:400;letter-spacing:0;color:var(--soft)}
.say{margin:6px 0 10px;max-width:62ch}
.row{display:grid;grid-template-columns:minmax(0,1fr) auto;gap:1px 14px;padding:13px 0;border-top:1px solid var(--line)}
.row .n{font-weight:700;font-size:18px;line-height:1.3;overflow-wrap:anywhere}.row .a{font-weight:780;font-size:20px;text-align:right;white-space:nowrap;letter-spacing:-.02em;line-height:1.25}
.row .d{color:var(--soft);font-size:15px;line-height:1.42;grid-column:1;overflow-wrap:anywhere}.row .r{text-align:right;font-size:15px;line-height:1.42;white-space:nowrap}
.was{display:block;color:#3d3d3d;font-weight:400;font-size:14px;line-height:1.6;letter-spacing:.01em;text-decoration:underline wavy var(--red) 1.5px;text-underline-offset:3px;margin-bottom:3px}
.sure{display:inline-flex;align-items:center;gap:6px;font-size:14px}.sure:before{content:"";width:11px;height:11px;border-radius:50%;border:2px solid #000;background:#000}
.sure.l:before{background:linear-gradient(90deg,#000 50%,#fff 50%)}.sure.c:before{background:#fff;border-color:var(--red)}.sure.c{color:var(--red);font-weight:650}
.key{display:flex;flex-wrap:wrap;gap:6px 18px;margin:14px 0 4px}
details>summary{cursor:pointer;min-height:48px;display:flex;align-items:center;font-weight:700;border-top:1px solid var(--line);text-decoration:underline;text-underline-offset:4px;text-decoration-thickness:2px;text-decoration-color:var(--red);list-style:none}details>summary::-webkit-details-marker{display:none}
.bars li{display:grid;grid-template-columns:1fr auto;gap:0 12px;padding:9px 0}.bars .track{grid-column:1/-1;height:14px;margin-top:4px}.bars .fill{height:14px;background:#000;min-width:3px}.bars:not([data-rest]) li:nth-child(-n+3) .fill{background:var(--red)}.bars b{font-weight:750}.bars b,.bars .fine:last-child{text-align:right}
.step{display:flex;align-items:baseline;gap:10px;font-weight:780;font-size:20px;letter-spacing:-.02em}.step s{font-weight:500;color:var(--soft);text-decoration-color:var(--red)}
.run{display:grid;grid-template-columns:1fr 1fr;gap:12px;margin:12px 0}.run div{background:var(--wash);padding:16px 14px}.run strong{display:block;font-size:40px;line-height:1;letter-spacing:-.05em;font-weight:850}.run span{font-size:15px;line-height:1.35;display:block;margin-top:6px}
label{display:block;font-weight:700;margin-top:8px}input{font:inherit;font-size:20px;width:100%;max-width:260px;height:50px;border:2px solid #000;border-radius:4px;padding:0 12px;margin-top:4px}
.empty{padding:12px 0;border-top:1px solid var(--line);color:var(--soft)}
.msgs li>details>summary{font-size:18px;line-height:1.3;padding:8px 0;text-decoration:none;justify-content:space-between;gap:12px}.msgs summary:after{content:"Read";color:var(--red);font-size:16px}.msgs details[open] summary:after{content:"Close"}.msgs details[open]{padding-bottom:16px}.msgs .d{color:var(--soft);font-size:15px;margin-bottom:10px}
.three{background:#000;color:#fff;margin-top:44px;padding:40px 0 48px}.three h2{font-size:clamp(38px,10.5vw,68px);line-height:.98;letter-spacing:-.045em;font-weight:850}.three .lead{font-size:19px;margin:14px 0 24px;max-width:50ch}
.three li.act{border-top:1px solid #5c5c5c;padding:22px 0;display:grid;grid-template-columns:38px minmax(0,1fr);gap:0 6px}.three .num{font-size:34px;font-weight:850;color:#ff5a60;line-height:1.05}
.three h3{font-size:23px;line-height:1.18;letter-spacing:-.02em}.three .worth{font-size:30px;line-height:1.1;font-weight:850;letter-spacing:-.035em;margin:8px 0}.three .worth small{display:inline-block;font-size:16px;font-weight:400;letter-spacing:0}.three p{color:#d6d6d6;font-size:16px}
.three summary{border:0;text-decoration-color:#ff5a60}
pre{white-space:pre-wrap;overflow-wrap:anywhere;font:inherit;font-size:16px;margin:0 0 12px;padding:16px;background:#fff;color:#000;border:1px solid var(--line)}
button{font:inherit;font-weight:700;min-height:48px;padding:0 20px;border:0;border-radius:4px;background:var(--red);color:#fff;cursor:pointer}.msgs button{background:#000}
.three .stake{margin-top:18px;border-top:5px double #fff;padding-top:16px;font-size:21px;line-height:1.35}.three .stake b{font-size:1.2em;color:#fff}
footer{padding:26px 0 40px;color:var(--soft);font-size:15px}footer p+p{margin-top:8px}
@media(min-width:520px){.big{font-size:124px;padding:20px 34px 26px 24px;margin:16px 0 12px}.big.long{font-size:104px}h1,.after{font-size:34px}}@media(min-width:940px){.big{font-size:140px}h1,.after{font-size:38px}}
@media(min-width:940px){.hero{display:grid;grid-template-columns:1.12fr 1fr;gap:26px 64px;align-items:center;padding:44px 0 46px}.hero .meta{grid-column:1/-1}.tally{margin-top:0}h1{margin-top:0}
.cols{display:grid;grid-template-columns:330px minmax(0,1fr);gap:0 64px;align-items:start}nav{position:sticky;top:0;max-height:100vh;overflow:auto;padding:22px 0}nav a{min-height:36px;padding:5px 0;font-size:15px}section h2{font-size:29px}.total{font-size:32px}.three .wrap{display:grid;grid-template-columns:1fr 1.5fr;gap:0 64px}.three .lead{font-size:20px}}
@media(prefers-reduced-motion:reduce){html{scroll-behavior:auto}}
@media print{.jump,button,nav{display:none}.three{background:#fff;color:#000}.three p,.three .stake b{color:#000}}
"""
JS = """
document.addEventListener('click',function(ev){var b=ev.target.closest('button[data-copy]');if(!b)return;var t=document.getElementById(b.dataset.copy).textContent;
function ok(){b.textContent='Copied';setTimeout(function(){b.textContent='Copy message'},1800)}
function old(){var a=document.createElement('textarea');a.value=t;a.style.position='fixed';a.style.opacity=0;document.body.appendChild(a);a.select();var y=false;try{y=document.execCommand('copy')}catch(x){}a.remove();if(y)ok();else b.textContent='Press and hold the text to copy'}
if(navigator.clipboard&&window.isSecureContext)navigator.clipboard.writeText(t).then(ok,old);else old()});
var i=document.getElementById('bal');if(i){var say=function(d){var w=Math.floor(d);return d<60?w+(w==1?' day':' days'):(d/30.44).toFixed(1)+' months'};
i.addEventListener('input',function(){var v=parseFloat(i.value.replace(/[^0-9.]/g,''));['a','n'].forEach(function(k){var o=document.getElementById('run-'+k),m=+o.dataset.m;o.textContent=isNaN(v)||m<=0?'?':say(v/m*30.44)})})}
"""
CIRCLE = '<svg viewBox="0 0 100 100" preserveAspectRatio="none" aria-hidden="true"><path d="M62 5C30 -1 3 14 2 48C1 84 26 98 54 97C84 96 99 76 98 46C97 20 76 4 38 8C30 9 24 11 19 14"/></svg>'
TITLES = {1: "Every subscription", 2: "The ones you probably forgot", 3: "Charged twice", 4: "Prices that went up quietly", 5: "Free trials that turned into real charges", 6: "Two services doing the same job", 7: "Yearly renewals about to hit", 8: "Bank, overdraft, ATM and foreign fees", 9: "Interest and late fees", 10: "Refunds that never showed up", 11: "Business and personal mixed together", 12: "Income that stopped coming in", 13: "Where the money really goes", 14: "Due in the next 14 days", 15: "How long you could go if income stopped"}
EMPTY = {1: "No subscriptions showed up.", 2: "Nothing looks forgotten.", 3: "No double charges found.", 4: "No price increases found.", 5: "No trials turned into charges.", 6: "No two services doing the same job.", 7: "Nothing yearly seen coming up in 60 days. A short statement can miss these, because yearly charges only show once.", 8: "No bank fees. Nice.", 9: "No interest or late fees. Nice.", 10: "No missing refunds seen. The statement can't know about a return you mailed back. Tell Claude what you returned and it will look for the money.", 11: "No clear mix.", 12: "Nobody who paid on a regular beat has gone quiet.", 13: "Nothing to show.", 14: "Nothing due that repeats."}

def sure(s): return '<span class="sure %s">%s</span>' % ({"Sure": "s", "Likely": "l"}.get(s, "c"), e(s))
def row(name, amount, sub, level="", right="", was=""):
    return '<li class="row"><div class="n">%s%s</div><div class="a">%s</div><div class="d">%s</div><div class="r">%s%s</div></li>' % ('<span class="was">%s</span>' % e(was) if was else "", e(name), amount, sub, "<div>%s</div>" % right if right else "", sure(level) if level else "")
def more(rows, n, word):
    if len(rows) <= n + 2: return "<ul>%s</ul>" % "".join(rows)
    return "<ul>%s</ul><details><summary>Show the other %d%s</summary><ul>%s</ul></details>" % ("".join(rows[:n]), len(rows) - n, " " + word if word else "", "".join(rows[n:]))
def span(d): return "?" if d is None else plural(d, "day") if d < 60 else "%.1f months" % (d / 30.44)
def copybox(i, msg): return '<pre id="m%d">%s</pre><button type="button" data-copy="m%d">Copy message</button>' % (i, e(msg), i)
def each(f): return usd(f["amount"]) + " " + {"monthly": "a month"}.get(f["per"], f["per"])

def build(r):
    F = r["findings"]; mix = r["mix"]; run = F[15][0]; S = {}; T = {}
    amt = lambda k: round(sum(f["amount"] for f in F[k]), 2); yr = lambda k: round(sum(f.get("year") or 0 for f in F[k]), 2)
    def sec(k, big, small, say, make, word, first=6):
        if F[k]: S[k] = (big, small, say, more([make(f) for f in F[k]], first, word)); T[k] = big
    sec(1, usd(r["subs_total"], False), "a year", "%d going right now.%s" % (len(F[1]), " Already stopped: " + ", ".join(e(x["name"]) for x in r["ended"][:5]) + "." if r["ended"] else ""), lambda f: row(f["name"], usd(f["year"], False) if f["year"] else usd(f["amount"]), "%s, last on %s" % (e(each(f)), nice(f["date"])), f["sure"]), "subscriptions")
    sec(2, usd(yr(2), False), "a year", "Your statement can't show what you use. These have odd names, small prices, or are the kind people stop using. The line marked in red is what your bank shows.", lambda f: row(f["name"], usd(f["year"], False), "%s %s Last charged %s." % (e(f["note"]), e(f["what"]), nice(f["date"])), f["sure"], each(f), f["billed_as"]), "to check")
    sec(3, usd(amt(3)), "to ask for back", "Same seller, same cents, close together, and no refund since.", lambda f: row(f["name"], usd(f["amount"], True), "%s. %s" % (nice(f["date"]), e(f["note"])), f["sure"]), "doubles")
    sec(4, "+" + usd(yr(4), False), "a year", "Nobody sends a big announcement. The bill just gets bigger.", lambda f: '<li class="row"><div class="n">%s</div><div class="step"><s>%s</s>%s</div><div class="d">Since %s, up %d%%.%s%s</div><div class="r"><div>+%s a year</div>%s</div></li>' % (e(f["name"]), usd(f["old"]), usd(f["new"]), nice(f["date"]), f["pct"], " Only one bill at the new price so far." if f["once"] else "", " Priced by size, so the rate rose or you moved up a level." if f["usage"] else "", usd(f["year"]), sure(f["sure"])), "increases")
    sec(5, usd(yr(5), False), "a year", "They started at almost nothing, then the real price kicked in.", lambda f: row(f["name"], usd(f["amount"]), "%s. %s" % (nice(f["date"]), e(f["note"])), f["sure"], usd(f["year"]) + " a year" if f["year"] else ""), "trials")
    sec(6, usd(yr(6), False), "a year if you pick one", "You may have a good reason for both. If not, keep the one you open every day.", lambda f: row(f["name"], usd(f["year"], False), "Last charged %s. %s" % (nice(f["date"]), e(f["note"])), f["sure"], "a year saved"), "pairs")
    sec(7, usd(amt(7), False), "in the next 60 days", "Decide before the date. Getting a renewal back after it hits is much harder.", lambda f: row(f["name"], usd(f["amount"]), "%s. %s %s" % (nice(f["date"]), e(f["note"]), e(f["what"])), f["sure"], "in " + plural(f["days"], "day") if f["days"] > 0 else "now"), "renewals")
    for k, say in ((8, "Ask the bank to take some of these off. Start with the last few months."), (9, "Interest is the price of carrying a balance. Late fees are just a missed date, so turn on autopay for the minimum.")):
        sec(k, usd(amt(k)), "in this statement", say, lambda f: row(f["name"], usd(f["amount"], True), e(f["note"]), f["sure"]), "fees")
    sec(10, usd(amt(10)), "still out there", "Money that went out with a reason to come back, and hasn't." + (" The double charges in number 3 are on top of this." if F[3] else ""), lambda f: row(f["name"], usd(f["amount"]), "%s. %s" % (nice(f["date"]), e(f["note"])), f["sure"]), "refunds")
    sec(11, usd(mix["other_total"], False), "looks %s" % mix["other"], "This account looks mostly %s. These look %s. Another %s could be either, like fuel and Amazon. Sort it now and tax time is easier. Ask your tax person what counts." % (mix["main"], mix["other"], usd(mix["either_total"], False)), lambda f: row(f["name"], usd(f["amount"]), "%s. Last one %s." % (e(f["note"]), nice(f["date"])), f["sure"]), "places")
    sec(12, usd(sum(f["month"] for f in F[12]), False), "a month gone quiet", "They paid on a regular beat, then stopped. Might be a lost customer. Might be an invoice nobody sent.", lambda f: row(f["name"], usd(f["amount"]), e(f["note"]), f["sure"], "each time"), "payers")
    cats = [c for c in F[13] if c["amount"] > 0]
    if cats:
        top = cats[:3]; pct = round(sum(c["share"] for c in top)); T[13] = "%d%% in %s" % (pct, plural(len(top), "place"))
        bars = ['<li><span>%s</span><b>%s</b><div class="track"><div class="fill" style="width:%.1f%%"></div></div><span class="fine">%s a month, %s</span><span class="fine">%s%%</span></li>' % (e(c["name"]), usd(c["amount"], False), 100 * c["amount"] / cats[0]["amount"], usd(c["month"], False), plural(c["count"], "charge"), c["share"]) for c in cats]
        S[13] = (usd(r["total_out"], False), "went out, after refunds", "%s, %s and %s take %d cents of every dollar you spend." % (e(top[0]["name"]), e(top[1]["name"].lower()), e(top[2]["name"].lower()), pct) if len(top) == 3 else "", '<ul class="bars">%s</ul>' % "".join(bars[:8]) + ('<details><summary>Show the other %d</summary><ul class="bars" data-rest>%s</ul></details>' % (len(bars) - 8, "".join(bars[8:])) if len(bars) > 8 else ""))
    bal = run["balance"]
    sec(14, usd(amt(14), False), "coming out", "From %s to %s, going by what hit before.%s" % (nice(r["now"]), nice(r["now"] + timedelta(days=14)), "" if bal is None else " Your last balance was %s%s." % (usd(bal), ", so money has to come in before all of this clears" if bal < amt(14) else "")), lambda f: row(f["name"], usd(f["amount"]), "%s. %s" % (nice(f["date"]), e(f["note"])), f["sure"]), "bills")
    T[15] = span(run["days"]) if run["days"] is not None else "Add your balance"
    S[15] = (span(run["days"]) if run["days"] is not None else "", "at today's spending", "You spend about %s a month. The must-pay part (rent, loans, insurance, power, phone, groceries, fuel, taxes) is about %s.%s" % (usd(run["spend_month"], False), usd(run["need_month"], False), " This file is a card, so it doesn't know your cash." if run["only_card"] else ""),
        '<div class="run"><div><strong id="run-a" data-m="%s">%s</strong><span>if you keep spending the same</span></div><div><strong id="run-n" data-m="%s">%s</strong><span>if you only pay the must-pays</span></div></div><label for="bal">What you have in the bank</label><input id="bal" inputmode="decimal" autocomplete="off" placeholder="Type your balance" value="%s"><p class="fine" style="margin-top:8px">%s Add savings to see the real answer. Nothing you type leaves this page.</p>' % (run["spend_month"], span(run["days"]), run["need_month"], span(run["days_need"]), usd(bal, True) if bal is not None else "", "Starts with the last balance on this statement." if run["from_file"] else ""))
    secs, nav = [], []
    for k in range(1, 16):
        big, small, say, body = S.get(k, ("", "", "", '<p class="empty">%s</p>' % EMPTY.get(k, "")))
        secs.append('<section id="c%d"><header><h2><i>%d</i>%s</h2>%s</header>%s%s</section>' % (k, k, TITLES[k], '<div class="total">%s<small>%s</small></div>' % (big, small) if big else "", '<p class="say">%s</p>' % say if say else "", body))
        nav.append('<li><a href="#c%d"%s><span>%d</span><span>%s</span><b>%s</b></a></li>' % (k, "" if k in S else ' class="none"', k, TITLES[k], T.get(k, "Nothing found")))
    if r["alone"]: secs.append('<section id="alone"><header><h2>Looked at and left alone</h2></header><p class="say">These look like mistakes at first. They probably aren\'t.</p>%s</section>' % more([row(a["name"], usd(a["amount"]), "%s. Left alone because %s." % (nice(a["date"]), e(a["why"]))) for a in r["alone"]], 4, ""))
    ask = [row(u[0], usd(u[2]), "%s. Shows as: %s" % (plural(u[1], "charge"), e(u[3]))) for u in r["unknown"] if u[2] >= 5][:8]
    notes = "".join('<p class="say">%s</p>' % e(n.replace("CHECK: ", "")) for n in r["notes"] if "CHECK: " in n)
    if ask or notes: secs.append('<section id="ask"><header><h2>%s</h2></header>%s%s</section>' % ("Names I could not place" if ask else "Check this", notes, '<p class="say">I won\'t guess. Tell Claude what these are and run it again. The report gets sharper.</p><ul>%s</ul>' % "".join(ask) if ask else ""))
    allm = messages.everything(r)
    if allm[3:]: secs.append('<section id="msgs" class="msgs"><header><h2>More messages, ready to send</h2></header><p class="say">Nothing has been sent. Fill in the [brackets] first.</p><ul>%s</ul></section>' % "".join('<li><details><summary>%s</summary><p class="d">%s</p>%s</details></li>' % (e(h), e(how), copybox(100 + i, m)) for i, (a, h, w, how, m) in enumerate(allm[3:])))
    # ---- top and bottom
    line = lambda k, v, c: "<div><span>%s</span><b>%s</b></div>" % (e(k), usd(v, c)); tally = ""
    if r["tally"]: tally += "".join(line(k, v, False) for k, v in r["tally"]) + '<div class="sum"><span>Up to, every year</span><b>%s</b></div>' % usd(r["year"], False)
    if r["once"]: tally += ('<div class="gap"></div>' if tally else "") + "".join(line(k, v, True) for k, v in r["once"]) + '<div class="sum"><span>To ask for back, once</span><b>%s</b></div>' % usd(r["back"], True)
    ring = lambda b: '<div class="big%s">%s%s</div>' % (" long" if len(b) > 6 else "", CIRCLE, b)
    if r["year"]: head = "<h1>You could stop losing up to</h1>" + ring(usd(r["year"], False)) + '<p class="after">a year.</p>' + ('<p class="back">And there is <b>%s</b> to ask for back right now.</p>' % usd(r["back"]) if r["back"] else "")
    elif r["back"]: head = "<h1>You may be owed</h1>" + ring(usd(r["back"])) + '<p class="after">Ask for it back.</p>'
    else: head = '<h1>Nothing is leaking here that I can see.</h1><p class="back">All 15 checks are below.</p>'
    n3 = min(3, len(allm)); word = {1: "this first", 2: "these two first", 3: "these three first"}.get(n3, ""); three = ""
    if n3:
        worth = lambda a: usd(a["year"], False) + " <small>a year</small>" if a["year"] else usd(a["once"]) + " <small>back, once</small>" if a["once"] else usd(a["income"], False) + " <small>a year of income to win back</small>"
        acts = "".join('<li class="act"><span class="num">%d</span><div><h3>%s</h3><div class="worth">%s</div><p>%s</p><p>%s</p><details><summary>Read the message</summary>%s</details></div></li>' % (i + 1, e(h), worth(a), e(w), e(how), copybox(i, m)) for i, (a, h, w, how, m) in enumerate(allm[:3]))
        tot = lambda k: sum(a[0].get(k, 0) for a in allm[:3])
        bits = [b for b in ("<b>%s a year</b> you stop paying" % usd(tot("year"), False) if tot("year") else "", "<b>%s</b> back in your account" % usd(tot("once")) if tot("once") else "", "<b>%s a year</b> of income to win back" % usd(tot("income"), False) if tot("income") else "") if b]
        three = '<div class="three" id="three"><div class="wrap"><div><h2>Do %s</h2><p class="lead">Biggest dollars, best odds. The messages are written. You send them.</p></div><div><ol>%s</ol><p class="stake">At stake: %s.</p></div></div></div>' % (word, acts, ", ".join(bits[:-1]) + (" and " if len(bits) > 1 else "") + bits[-1])
    foot = '<footer><div class="wrap">%s<p>This sorts your own statement. It is not tax or financial advice, and it can be wrong. Check anything marked "Check this" before you act on it.</p><p>Account and card numbers were taken out before this was made.</p><p>Built with Claude by Clark Bros Media</p></div></footer>' % ("<p>%s</p>" % e(r["label"]) if r.get("label") else "")
    explain = '<p class="fine">Each subscription is counted once, even if it shows up in more than one check. Renewals, interest and lost customers are not in this number. "Up to" because some of these you may want to keep.%s</p>' % (" Fees are stretched from %d days to a year." % r["days"] if r["scaled"] else "") if r["year"] else ""
    return '<!DOCTYPE html>\n<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>Your money report</title><style>%s</style></head><body><main><div class="wrap"><div class="hero"><p class="meta">%s to %s, all %s lines checked</p><div>%s</div><div><div class="tally">%s</div>%s%s</div></div></div><div class="wrap cols"><nav aria-label="The 15 checks"><h2>The 15 checks</h2><ol>%s</ol><div class="key">%s%s%s</div></nav><div>%s</div></div>%s</main>%s<script>%s</script></body></html>' % (
        CSS, nice(r["start"]), nice(r["end"]), "{:,}".format(r["count"]), head, tally, '<a class="jump" href="#three">Show me what to do first</a>' if n3 else "", explain, "".join(nav), sure("Sure"), sure("Likely"), sure("Check this"), "".join(secs), three, foot, JS)
