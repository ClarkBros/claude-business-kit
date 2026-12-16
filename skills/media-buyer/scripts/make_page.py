#!/usr/bin/env python3
"""Turn a plain text (markdown) file into one clean web page with Copy buttons.

  python3 make_page.py ad-report.md new-ads.md ad-report.html

Give it one text file or several. They go on the page in that order.

Python 3 only, nothing to install. The page works offline, on a phone, and prints.
Write normal markdown: # title, ## section, lists, tables, **bold**, > note.
Anything the owner will paste somewhere goes in a copy box:

```copy Main text
the words to paste
```

[Square brackets] are marked yellow and counted at the top, so nothing gets missed.
"""
import html, re, sys

CSS = """
:root{--red:#d4181f;--ink:#161616;--soft:#5c5c5c;--line:#d9d9d9}
*{box-sizing:border-box}html{scroll-behavior:smooth;-webkit-text-size-adjust:100%}
body{margin:0;background:#fff;color:var(--ink);font:18px/1.55 -apple-system,BlinkMacSystemFont,"Segoe UI",Roboto,Helvetica,Arial,sans-serif}
main{max-width:780px;margin:0 auto;padding:36px 20px 90px}
h1{font-size:clamp(32px,7vw,50px);line-height:1.06;letter-spacing:-.03em;margin:0 0 14px;text-wrap:balance}
h2{font-size:28px;line-height:1.2;letter-spacing:-.02em;margin:58px 0 12px;padding-top:18px;border-top:4px solid var(--ink)}
h3{font-size:20px;line-height:1.3;margin:30px 0 8px}
p{margin:0 0 14px}ul,ol{margin:0 0 18px;padding-left:24px}li{margin:5px 0}a{color:var(--red)}
blockquote{margin:0 0 18px;padding:13px 16px;background:#f4f4f4;border-radius:6px}blockquote p{margin:0}
.scroll{overflow-x:auto;margin:0 0 20px}table{border-collapse:collapse;width:100%;font-size:16px}
th,td{text-align:left;vertical-align:top;padding:10px 12px 10px 0;border-bottom:1px solid var(--line)}th{border-bottom:2px solid var(--ink)}
td:first-child{min-width:150px}td:nth-child(2){font-weight:650;white-space:nowrap}
.box{border:1px solid var(--line);border-radius:8px;margin:0 0 14px}
.bar{display:flex;justify-content:space-between;align-items:center;gap:12px;padding:5px 5px 5px 16px;border-bottom:1px solid var(--line);font-weight:650;font-size:16px}
.bar button{flex:none;min-width:92px;min-height:44px;border:0;border-radius:5px;background:var(--red);color:#fff;font-family:inherit;font-weight:650;font-size:16px;cursor:pointer}
.bar button.done{background:#176b32}button:focus-visible,a:focus-visible{outline:3px solid #1b5fd1;outline-offset:2px}
.txt{white-space:pre-wrap;overflow-wrap:anywhere;padding:14px 16px 16px;margin:0;font:inherit}
mark{background:#ffe680;color:inherit;padding:0 3px;border-radius:3px}
.need{border:2px solid #d9b100;background:#fff9dc;border-radius:8px;padding:14px 18px;margin:22px 0}.need b{display:block;margin-bottom:4px}.need ul{margin:0}
nav{margin:24px 0 0}nav ol{columns:2;column-gap:34px;padding-left:22px}nav li{margin:0;padding:10px 0;line-height:1.35;position:relative;break-inside:avoid}nav a{color:var(--ink)}nav a::after{content:"";position:absolute;inset:0}
hr{border:0;border-top:1px solid var(--line);margin:30px 0}code{font-size:.92em}
@media(max-width:600px){nav ol{columns:1}table{font-size:15px}}
@media print{.bar button,nav{display:none}h2{break-after:avoid}.box{break-inside:avoid}body{font-size:11.5pt}}
"""
JS = """
document.querySelectorAll('.bar button').forEach(function(b){b.addEventListener('click',function(){
 var t=b.closest('.box').querySelector('.txt').textContent;
 function ok(){b.textContent='Copied';b.classList.add('done');setTimeout(function(){b.textContent='Copy';b.classList.remove('done')},1600)}
 function old(){var a=document.createElement('textarea');a.value=t;a.style.position='fixed';a.style.opacity='0';document.body.appendChild(a);a.select();
  var good=false;try{good=document.execCommand('copy')}catch(e){}a.remove();if(good)ok();else b.textContent='Press and hold to copy'}
 if(navigator.clipboard&&window.isSecureContext){navigator.clipboard.writeText(t).then(ok,old)}else old();
})});
"""
BR = re.compile(r"\[([^\[\]\n]{2,90})\](?!\()")

def inline(s):
    s = html.escape(s, quote=False)
    s = re.sub(r"\[([^\]]+)\]\((https?://[^)\s]+|#[^)\s]+|[\w./-]+\.\w+)\)", r'<a href="\2">\1</a>', s)
    s = re.sub(r"`([^`]+)`", r"<code>\1</code>", s)
    s = s.replace("&lt;br&gt;", "<br>")
    s = re.sub(r"\*\*([^*]+)\*\*", r"<strong>\1</strong>", s)
    return BR.sub(r"<mark>[\1]</mark>", s)

def slug(s):
    return re.sub(r"[^a-z0-9]+", "-", s.lower()).strip("-")

def convert(md):
    lines = md.replace("\r\n", "\n").split("\n")
    out, toc, needs, i, title = [], [], [], 0, "Page"
    def note(s):
        for m in BR.findall(s):
            if m not in needs: needs.append(m)
    while i < len(lines):
        ln = lines[i]
        if ln.startswith("```"):
            label = ln[3:].strip()
            label = re.sub(r"^copy\b", "", label).strip() or "Copy this"
            buf = []; i += 1
            while i < len(lines) and not lines[i].startswith("```"): buf.append(lines[i]); i += 1
            i += 1; text = "\n".join(buf).strip("\n"); note(text)
            body = BR.sub(r"<mark>[\1]</mark>", html.escape(text, quote=False))
            out.append('<div class="box"><div class="bar"><span>%s</span><button type="button" aria-label="Copy: %s">Copy</button></div><div class="txt">%s</div></div>' % (html.escape(label), html.escape(label), body)); continue
        note(ln)
        m = re.match(r"(#{1,3}) +(.*)", ln)
        if m:
            n, t = len(m[1]), m[2].strip()
            if n == 1: title = t; out.append("<h1>%s</h1>" % inline(t))
            elif n == 2: out.append("" if toc else "<!--TOP-->"); toc.append(t); out.append('<h2 id="%s">%s</h2>' % (slug(t), inline(t)))
            else: out.append("<h3>%s</h3>" % inline(t))
            i += 1; continue
        if ln.startswith("|"):
            rows = []
            while i < len(lines) and lines[i].startswith("|"):
                note(lines[i]); rows.append([c.strip() for c in lines[i].strip().strip("|").split("|")]); i += 1
            body = [r for r in rows[1:] if not all(re.fullmatch(r":?-+:?", c) for c in r)]
            out.append('<div class="scroll"><table><thead><tr>%s</tr></thead><tbody>%s</tbody></table></div>' % (
                "".join("<th>%s</th>" % inline(c) for c in rows[0]),
                "".join("<tr>%s</tr>" % "".join("<td>%s</td>" % inline(c) for c in r) for r in body))); continue
        m = re.match(r"([-*]|\d+\.) +", ln)
        if m:
            tag, start = ("ol", int(m[1][:-1])) if m[1][0].isdigit() else ("ul", 1); items = []
            while i < len(lines) and re.match(r"([-*]|\d+\.) +", lines[i]):
                note(lines[i]); items.append("<li>%s</li>" % inline(re.sub(r"^([-*]|\d+\.) +", "", lines[i]))); i += 1
            out.append('<%s%s>%s</%s>' % (tag, ' start="%d"' % start if start != 1 else "", "".join(items), tag)); continue
        if ln.startswith(">"):
            buf = []
            while i < len(lines) and lines[i].startswith(">"): note(lines[i]); buf.append(lines[i][1:].strip()); i += 1
            out.append("<blockquote><p>%s</p></blockquote>" % inline(" ".join(buf))); continue
        if ln.strip() == "---": out.append("<hr>"); i += 1; continue
        if not ln.strip(): i += 1; continue
        buf = []
        while i < len(lines) and lines[i].strip() and not re.match(r"(#{1,3} |```|\||>|[-*] |\d+\. |---$)", lines[i]): note(lines[i]); buf.append(lines[i].strip()); i += 1
        if not buf: buf = [lines[i]]; i += 1
        out.append("<p>%s</p>" % re.sub(r" (?=(?:What's different|Button|Shoot this):)", "<br>", inline(" ".join(buf))))
    top = ""
    if needs: top += '<div class="need"><b>Fill in %s before you use this</b><ul>%s</ul></div>' % ("this 1 thing" if len(needs) == 1 else "these %d things" % len(needs), "".join("<li>%s</li>" % html.escape(n) for n in needs))
    if len(toc) > 2: top += '<nav aria-label="On this page"><ol>%s</ol></nav>' % "".join('<li><a href="#%s">%s</a></li>' % (slug(t), html.escape(t)) for t in toc)
    page = "\n".join(out)
    page = page.replace("<!--TOP-->", top, 1) if "<!--TOP-->" in page else top + page
    return '<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><meta name="robots" content="noindex"><title>%s</title><style>%s</style></head><body><main>%s</main><script>%s</script></body></html>' % (html.escape(title), CSS, page, JS), needs

if __name__ == "__main__":
    if len(sys.argv) < 3 or not sys.argv[-1].endswith(".html"): sys.exit(__doc__)
    page, needs = convert("\n\n".join(open(f, encoding="utf-8").read() for f in sys.argv[1:-1]))
    open(sys.argv[-1], "w", encoding="utf-8").write(page)
    print("Made %s. Things to fill in: %d" % (sys.argv[-1], len(needs)))
    for n in needs: print("  [%s]" % n)
