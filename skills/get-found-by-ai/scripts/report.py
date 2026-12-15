"""One-page HTML report and an optional share card."""
import html
from checks import GROUPS, PRIORITY, WHY, NAMES
E = lambda s: html.escape(str(s or ""))
MARK = {"pass": "Pass", "fail": "Fix", "unknown": "Couldn't check"}
DO = {1: "Let the AI search bots in", 2: "Unhide your pages", 3: "Fix your sitemap", 4: "Rewrite your first line", 5: "Give every page its own title", 6: "Name your city on the homepage", 7: "Put a price on the page",
      8: "Make a page for each service", 9: "Answer questions in the first sentence", 10: "Put real reviews in text", 11: "Fix your business label (schema)", 12: "Use one name, one address, one phone", 13: "Put a real person on the about page", 14: "Clear out the old dates", 15: "Get your words out of JavaScript"}
PLAIN = {"price": "The price of each service", "month year": "The month you last checked your prices", "time": "How long a normal job takes", "normal size": "What a normal size job is", "What makes it more.": "What makes a job cost more",
         "town": "The town for each job and review", "lowest price": "Your lowest price", "nearby towns you really go to": "The nearby towns you really go to"}
FONT = 'font-family:-apple-system,BlinkMacSystemFont,"Segoe UI",Inter,Roboto,Helvetica,Arial,sans-serif'

CSS = """
*{box-sizing:border-box;margin:0}html{-webkit-text-size-adjust:100%}
body{%s;color:#141414;background:#fff;font-size:18px;line-height:1.5}
.w{max-width:1040px;margin:0 auto;padding:0 24px}
.hero{background:#111;color:#fff;padding:40px 0 44px}
.hero p.k{color:#bdbdbd;font-size:16px;overflow-wrap:anywhere}
h1{font-size:clamp(34px,6vw,64px);line-height:1.04;letter-spacing:-.03em;margin:10px 0 28px;max-width:16ch;text-wrap:balance}
.top{display:grid;grid-template-columns:auto 1fr;gap:44px;align-items:end}
.num{font-size:clamp(120px,22vw,230px);font-weight:800;line-height:.78;letter-spacing:-.06em;font-variant-numeric:tabular-nums}
.num small{font-size:.26em;font-weight:600;letter-spacing:-.02em;color:#bdbdbd;margin-left:.14em}
.say{font-size:21px;line-height:1.4;max-width:34ch}.say b{color:#fff}.say span{color:#bdbdbd}
.strip{display:grid;grid-template-columns:repeat(15,1fr);gap:5px;margin-top:38px}
.strip a{height:46px;display:grid;place-items:center;font-size:15px;font-weight:700;text-decoration:none;border-radius:3px;color:#111;background:#fff}
.strip a.fail{background:#d4181f;color:#fff}.strip a.unknown{background:transparent;color:#bdbdbd;box-shadow:inset 0 0 0 2px #666}
.key{display:flex;gap:22px;flex-wrap:wrap;margin-top:14px;font-size:15px;color:#bdbdbd}.key i{display:inline-block;width:13px;height:13px;border-radius:2px;margin-right:7px;vertical-align:-1px;background:#fff}
.key i.f{background:#d4181f}.key i.u{background:none;box-shadow:inset 0 0 0 2px #777}
section{padding:52px 0 0}h2{font-size:clamp(27px,4vw,38px);letter-spacing:-.02em;line-height:1.1;margin-bottom:20px}
.first{display:grid;grid-template-columns:repeat(3,1fr);gap:32px}
.first li{list-style:none;border-top:5px solid #d4181f;padding-top:16px}.first{padding:0}
.first b{display:block;font-size:24px;line-height:1.15;letter-spacing:-.01em;margin-bottom:8px}.first p{color:#444}
code{font:600 .84em ui-monospace,SFMono-Regular,Menlo,Consolas,monospace;background:#f1f1f1;padding:3px 7px;border-radius:4px;overflow-wrap:anywhere}
.first code{display:inline-block;margin-top:12px}
.row{display:grid;grid-template-columns:44px 1fr 128px;gap:16px;padding:20px 0;border-top:1px solid #dcdcdc;scroll-margin-top:12px}
.row .n{font-size:24px;font-weight:700;line-height:1.2;color:#767676;font-variant-numeric:tabular-nums}.row h3{font-size:21px;line-height:1.25}
.row .p{margin-top:5px;overflow-wrap:anywhere}.row .y,.row .o{color:#595959;font-size:16px;margin-top:5px}
.tag{justify-self:end;align-self:start;font-size:15px;font-weight:700;padding:4px 12px;border-radius:99px;border:2px solid #141414;white-space:nowrap}
.fail .tag{background:#d4181f;border-color:#d4181f;color:#fff}.fail .n{color:#d4181f}.unknown .tag{border-color:#8a8a8a;color:#595959}
h3.g{font-size:16px;color:#595959;margin:30px 0 10px;font-weight:600}h3.g:first-of-type{margin-top:0}
table{border-collapse:collapse;width:100%;font-size:17px}td,th{text-align:left;padding:13px 14px 13px 0;border-top:1px solid #dcdcdc;vertical-align:top}th{font-size:15px;color:#595959;font-weight:600;border:0}
td.no{color:#b5121a;font-weight:700}
.two{display:grid;grid-template-columns:1fr 1fr;gap:48px}ul.l,ol.l{padding-left:22px}.l li{margin:8px 0}.l li::marker{color:#d4181f;font-weight:700}
.l.box{list-style:none;padding:0}.l.box li{padding-left:32px;position:relative}.l.box li:before{content:"";position:absolute;left:0;top:5px;width:17px;height:17px;border:2px solid #141414;border-radius:3px}
footer{margin-top:60px;border-top:1px solid #dcdcdc;padding:26px 0 44px;color:#595959;font-size:16px}footer p+p{margin-top:8px}
a:focus-visible{outline:3px solid #d4181f;outline-offset:3px}
@media(max-width:700px){body{font-size:17px}.w{padding:0 18px}.hero{padding:28px 0 34px}.top{grid-template-columns:1fr;gap:26px}.strip{grid-template-columns:repeat(5,1fr);margin-top:28px}.first,.two{grid-template-columns:1fr;gap:26px}
.row{grid-template-columns:34px 1fr;gap:6px 10px}.tag{grid-column:2;grid-row:1;justify-self:start;margin-bottom:4px}.row .n{grid-row:1/3}section{padding-top:42px}
.bots thead{display:none}.bots tr{display:grid;grid-template-columns:1fr auto;border-top:1px solid #dcdcdc;padding:12px 0}.bots td{border:0;padding:0}.bots td:last-child{grid-column:1/3;color:#595959}}
@media print{.hero{background:#fff;color:#111}.say b{color:#111}.strip a{box-shadow:inset 0 0 0 2px #111}.row{break-inside:avoid}}
""".replace("%s", FONT, 1)


def verdict(score, fails, unknown):
    if fails == 0 and unknown == 0:
        return "Everything we can check is in good shape.", "Run the AI test below, then check again next month."
    if fails == 0:
        return "Nothing to fix.", "Look at the ones we couldn't check."
    return "%d thing%s to fix." % (fails, "" if fails == 1 else "s"), "The files are written. Start with the first three."


def build(ctx):
    res, files = ctx["results"], ctx["by_check"]
    score = sum(r["status"] == "pass" for r in res.values())
    fails = [n for n in PRIORITY if res[n]["status"] == "fail"]
    unk = sum(r["status"] == "unknown" for r in res.values())
    v1, v2 = verdict(score, len(fails), unk)
    last = ctx.get("last")
    h = ['<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>Can AI find %s?</title><link rel="icon" href="data:,"><style>%s</style></head><body>' % (E(ctx["name"]), CSS)]
    h.append('<header class="hero"><div class="w"><p class="k">%s, checked %s. %d pages read.%s</p><h1>Can AI find %s?</h1><div class="top"><div class="num" aria-label="%d of 15 checks pass">%d<small>/ 15</small></div><p class="say"><b>%s</b> <span>%s%s%s</span></p></div>' % (
        E(ctx["url"]), E(ctx["date"]), ctx["pages"], (" " + E(ctx["note"])) if ctx.get("note") else "", E(ctx["name"]), score, score, E(v1), E(v2),
        " %d could not be checked." % unk if unk else "", " Last time, on %s, you had %d." % (E(last["date"]), last["score"]) if last else ""))
    h.append('<nav class="strip" aria-label="All 15 checks">%s</nav><p class="key"><span><i></i>Pass</span><span><i class="f"></i>Fix</span><span><i class="u"></i>Couldn\'t check</span></p></div></header><main class="w">' % "".join('<a class="%s" href="#c%d" aria-label="Check %d: %s">%d</a>' % (r["status"], n, n, MARK[r["status"]], n) for n, r in res.items()))
    if fails:
        h.append('<section><h2>Fix these first</h2><ol class="first">%s</ol></section>' % "".join('<li><b>%s</b><p>%s</p>%s</li>' % (E(DO[n]), E(WHY[n]), "<code>fixes/%s</code>" % E(files[n]) if n in files else "") for n in fails[:3]))
    h.append('<section><h2>All 15 checks</h2>')
    for g, ns in GROUPS:
        h.append('<h3 class="g">%s</h3>' % E(g))
        for n in ns:
            r = res[n]
            h.append('<div class="row %s" id="c%d"><div class="n">%d</div><div><h3>%s</h3><p class="p">%s</p>%s%s%s</div><span class="tag">%s</span></div>' % (
                r["status"], n, n, E(NAMES[n]), E(r["proof"]), '<p class="y">%s</p>' % E(WHY[n]) if r["status"] != "pass" else "", "".join('<p class="o">%s</p>' % E(x) for x in r["notes"][:3]),
                '<p class="o">Your fix: <code>fixes/%s</code></p>' % E(files[n]) if r["status"] == "fail" and n in files else "", MARK[r["status"]]))
    h.append('</section><section><h2>Which bots can get in</h2><table class="bots"><thead><tr><th>Bot</th><th>Right now</th><th>What it does</th></tr></thead><tbody>')
    for b in ctx["bots"]:
        h.append('<tr><td><b>%s</b> (%s)</td><td%s>%s</td><td>%s</td></tr>' % (E(b["bot"]), E(b["who"]), ' class="no"' if b["state"] != "open" and b["job"] in ("search", "visit") else "", E(b["state"].capitalize()), E(b["says"])))
    h.append('</tbody></table></section>')
    if ctx["blanks"]:
        items = list(ctx["blanks"])
        h.append('<section><h2>Facts only you know</h2><p style="margin-bottom:12px">These are in [brackets] in your fix files. Fill them in before you publish.</p><ul class="l box">%s</ul>%s</section>' % ("".join("<li>%s</li>" % E(PLAIN.get(x) or x[0].upper() + x[1:]) for x in items[:8]), '<p style="margin-top:12px">And %d more, listed in <code>fixes/START-HERE.txt</code></p>' % (len(items) - 8) if len(items) > 8 else ""))
    h.append("""<section class="two"><div><h2>Claim your listings</h2><ol class="l"><li><b>Google Business Profile.</b> No charge. Google says it can help you show up in its AI answers.</li><li><b>ChatGPT.</b> Open Business Hub in the ChatGPT sidebar and search for your business. Local shops can claim an existing US listing.</li><li><b>Bing Places.</b> No charge. You can bring your details over from Google. bing.com/forbusiness</li><li><b>Apple Business.</b> Your place card shows up in Maps and Siri.</li></ol><p>Use the same name, address and phone on all four.</p></div>
<div><h2>Ask the AIs yourself</h2><ol class="l"><li>Open a new chat in ChatGPT, Claude and Gemini.</li><li>Ask the 8 questions in <code>fixes/ai-test.csv</code>, word for word.</li><li>Write down if it named you, got the facts right and linked to you.</li><li>Do it again next month with the same questions.</li></ol></div></section>""")
    h.append('</main><footer><div class="w"><p>This checks what bots can open and read. Nobody can promise that an AI will name you, or where you will show up. Answers change from day to day.</p><p>It read up to 25 pages without running JavaScript%s.</p><p>Built with Claude by Clark Bros Media</p></div></footer></body></html>' % (", and %d more page%s went unread" % (ctx["left"], "" if ctx["left"] == 1 else "s") if ctx["left"] else ""))
    return "".join(h)


def card(ctx):
    """A 1080 by 1350 picture-shaped page for sharing."""
    res = ctx["results"]
    score = sum(r["status"] == "pass" for r in res.values())
    fails = [n for n in PRIORITY if res[n]["status"] == "fail"]
    return """<!doctype html><html lang="en"><head><meta charset="utf-8"><title>Score card</title><style>*{box-sizing:border-box;margin:0}body{%s;width:1080px;height:1350px;background:#111;color:#fff;padding:72px 76px;display:flex;flex-direction:column}
h1{font-size:74px;line-height:1.02;letter-spacing:-.035em;text-wrap:balance}.s{display:flex;align-items:flex-end;gap:34px;margin:48px 0 40px}.n{font-size:360px;font-weight:800;line-height:.74;letter-spacing:-.06em}.s p{font-size:52px;font-weight:700;line-height:1.08}.s span{color:#bdbdbd}
.t{display:grid;grid-template-columns:repeat(15,1fr);gap:7px}.t i{height:54px;border-radius:4px;background:#fff}.t .fail{background:#d4181f}.t .unknown{background:none;box-shadow:inset 0 0 0 3px #777}
h2{font-size:40px;margin:44px 0 12px}ol{padding:0;list-style:none;counter-reset:a}li{counter-increment:a;display:flex;gap:26px;font-size:45px;font-weight:700;line-height:1.12;padding:15px 0;border-top:2px solid #3a3a3a;letter-spacing:-.015em}li:before{content:counter(a);color:#ff4b51;min-width:34px}
.f{margin-top:auto;font-size:30px;color:#bdbdbd}</style></head><body><h1>Can AI find %s?</h1><div class="s"><div class="n">%d</div><p>out of 15<br><span>%d to fix</span></p></div><div class="t">%s</div>%s<p class="f">%s</p></body></html>""" % (
        FONT, E(ctx["name"]), score, len(fails), "".join('<i class="%s"></i>' % r["status"] for r in res.values()),
        "<h2>Fix these first</h2><ol>%s</ol>" % "".join("<li>%s</li>" % E(DO[n]) for n in fails[:5]) if fails else "", E("%d fix files written. %s" % (ctx["nfiles"], ctx.get("note") or "")))
