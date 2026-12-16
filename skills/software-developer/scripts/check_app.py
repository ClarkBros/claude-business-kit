#!/usr/bin/env python3
"""Checks an app before you call it done.

  python3 check_app.py app.html                     one file
  python3 check_app.py my-app/                      a folder: every page, plus a search for keys left in the code
  python3 check_app.py http://localhost:3000        a small app running on this computer (browser checks only)
  python3 check_app.py app.html --pictures shots/   also save phone and computer pictures
  python3 check_app.py app.html --no-browser        skip the browser part

FIX    = wrong, fix it now.
OWNER  = sample words or blanks only the owner can fill in. Fine to show, not fine to put online.
LOOK   = might be fine. Check it yourself.
The browser part needs Playwright. Without it you get the plain checks, and it says so. Exit code 1 if there is anything to FIX.
It clicks every button, so only point it at a copy with sample data. It won't click on a live website.
"""
import os, pathlib, re, sys
from html.parser import HTMLParser

KEYS = [("a Stripe secret key", r"\b[sr]k_(?:live|test)_[A-Za-z0-9]{16,}"), ("an AWS key", r"\bAKIA[0-9A-Z]{16}\b"), ("a GitHub token", r"\bgh[pousr]_[A-Za-z0-9]{30,}|\bgithub_pat_\w{40,}"),
        ("an AI service key", r"\bsk-(?:ant-|proj-)?[A-Za-z0-9_-]{24,}"), ("a Slack token", r"\bxox[abprs]-[A-Za-z0-9-]{12,}"), ("a Google key", r"\bAIza[0-9A-Za-z_-]{35}\b"),
        ("a private key", r"-----BEGIN (?:RSA |EC |OPENSSH )?PRIVATE KEY-----"), ("a database secret key", r"\bsb_secret_[\w-]{16,}"), ("a database login", r"\b(?:postgres(?:ql)?|mysql|mongodb(?:\+srv)?)://[^\s:/\"']+:[^\s@\"'{}$<>]+@"),
        ("a password typed into the code", r"(?i)\b(?:password|passwd|secret|api_?key|auth_?token)\b[\"']?\s*[:=]\s*[\"'](?!\s*[\"']|your|xxx|\*|<|\$|process|example|change)[^\"'\s]{8,}[\"']")]
TEXTS = (".html", ".js", ".mjs", ".ts", ".tsx", ".jsx", ".py", ".json", ".env", ".yml", ".yaml", ".toml", ".sql", ".md", ".txt", ".php", ".rb")
SKIP = {"node_modules", ".git", "dist", "build", ".next", "__pycache__", "venv", ".venv"}
VOID = {"meta", "link", "img", "br", "input", "hr", "source", "area", "base", "col", "wbr"}
read = lambda p: open(p, encoding="utf-8", errors="replace").read()


class Page(HTMLParser):
    def __init__(s):
        super().__init__(); s.tags, s.stack, s.words, s.script, s.css, s.title = [], [], [], [], [], ""
    def handle_starttag(s, t, a):
        n = {"tag": t, "a": {k: v or "" for k, v in a}, "text": "", "up": [x["tag"] for x in s.stack], "in": list(s.stack)}
        s.tags.append(n)
        if t not in VOID: s.stack.append(n)
    def handle_endtag(s, t):
        if any(x["tag"] == t for x in s.stack):
            while s.stack.pop()["tag"] != t: pass
    def handle_data(s, d):
        t = s.stack[-1]["tag"] if s.stack else ""
        if t == "script": s.script.append(d)
        elif t == "style": s.css.append(d)
        else:
            if t == "title": s.title += d
            if d.strip(): s.words.append(d.strip())
            for x in s.stack: x["text"] += d


def find_keys(text):
    out = [name for name, rx in KEYS if re.search(rx, text)]
    for tok in re.findall(r"eyJ[\w-]{10,}\.(eyJ[\w-]{10,})\.[\w-]{10,}", text):
        import base64
        try:
            if b"service_role" in base64.urlsafe_b64decode(tok + "=" * (-len(tok) % 4)): out.append("a database service_role key (it can read everything)")
        except ValueError: pass
    return out


def plain(path):
    raw = read(path); s = re.sub(r"base64,[A-Za-z0-9+/=]+", "base64,X", raw); p = Page(); p.feed(s); fix, owner, look, ok = [], [], [], []
    js, css, text = "\n".join(p.script), "\n".join(p.css), " ".join(p.words)
    t = lambda good, yes, no: (ok if good else fix).append(yes if good else no)
    of = lambda *n: [x for x in p.tags if x["tag"] in n]
    t(any(x["a"].get("name") == "viewport" for x in of("meta")), "Set up for phones", "No viewport tag, so phones will show it tiny")
    t(bool(of("html") and of("html")[0]["a"].get("lang")), "Language is set", "Add lang to the html tag")
    t(len(p.title.strip()) > 2, "Has a title", "The page has no title")
    # names on boxes and buttons
    fors = {x["a"].get("for") for x in of("label")}; bad = []
    for x in of("input", "select", "textarea"):
        a = x["a"]
        if a.get("type") in ("hidden", "submit", "button", "reset", "image"): continue
        wrap = [u for u in x["in"] if u["tag"] == "label" and u["text"].strip()]
        if not (wrap or (a.get("id") and a["id"] in fors) or a.get("aria-label") or a.get("aria-labelledby") or (a.get("id") and re.search(r"\$\(['\"]%s['\"]\)\.setAttribute\(['\"]aria-label" % re.escape(a["id"]), js))): bad.append(a.get("id") or a.get("name") or a.get("type") or x["tag"])
    t(not bad, "Every box has a label", "Boxes with no label: " + ", ".join(bad))
    none = [x["a"].get("id") or "?" for x in of("button") if not x["text"].strip() and not x["a"].get("aria-label") and not (x["a"].get("id") and x["a"]["id"] in js)]
    t(not none, "Every button has words", "Buttons with no words: " + ", ".join(none))
    # things that go nowhere
    ids = {x["a"].get("id") for x in p.tags} | set(re.findall(r"data-view=\"([\w-]+)\"", s)); here = os.path.dirname(os.path.abspath(path)); dead = []
    for x in of("a"):
        h = x["a"].get("href"); name = x["text"].strip()[:30] or x["a"].get("id", "?")
        if x["a"].get("id") and x["a"]["id"] in js: continue
        if h is None or h.strip() in ("", "#") or h.startswith("javascript:"): dead.append(f"{name} goes nowhere")
        elif h.startswith("#") and h[1:] not in ids: dead.append(f"{name} jumps to #{h[1:]}, which isn't there")
        elif not re.match(r"[a-z]+:|//|#|/", h) and not os.path.exists(os.path.join(here, re.split(r"[?#]", h)[0])): dead.append(f"{name} opens {h}, which isn't there")
    t(not dead, "Links go somewhere", "Dead links: " + "; ".join(dead))
    quiet = []
    for x in of("button"):
        a = x["a"]; inform = "form" in x["up"] and a.get("type", "submit") in ("submit", "reset")
        marks = [a.get("id")] + a.get("class", "").split() + [k for k in a if k.startswith("data-")]
        if not (inform or any(k.startswith("on") for k in a) or any(m and m in js for m in marks) or re.search(r"querySelector(All)?\(['\"]button", js)): quiet.append(x["text"].strip()[:30] or "?")
    t(not quiet, "No button is missing its code", "Buttons with no code behind them: " + ", ".join(quiet))
    t(bool(re.search(r"@media[^{]*(max|min)-width|auto-fit|auto-fill", css)) or not css, "Has a phone layout", "No phone layout in the styles")
    # leftovers
    if re.search(r"\bsample\s*:\s*true", js): owner.append("Still has the sample set up (sample: true)")
    for w in dict.fromkeys(re.findall(r"\[[A-Z][^\[\]\n\"'{}<>=]{2,60}\]", text)): owner.append("Blank to fill: " + w)
    tells = [w for w in ("lorem ipsum", "your business name", "your company", "john doe", "jane doe", "placeholder text", "coming soon") if w in (text + js).lower()]
    if tells: owner.append("Filler words: " + ", ".join(tells))
    if re.search(r"555-01\d\d|@example\.(com|org)", text + js): owner.append("Made-up phone or email still in it")
    if re.search(r"\b(TODO|FIXME|XXX)\b", s): fix.append("A TODO or FIXME note was left in the code")
    # safety
    k = find_keys(raw); t(not k, "No keys in the page", "Found " + ", ".join(k) + ". Anyone can read it. Cancel that key and make a new one")
    for x in of("input"):
        a = x["a"]; hint = " ".join((a.get("name", ""), a.get("id", ""), a.get("autocomplete", ""))).lower()
        if re.search(r"cc-number|cc-csc|card.?num|cvv|cvc", hint): fix.append("Asks for a card number. Use a payment link from Stripe, Square or PayPal instead")
        if re.search(r"\bssn\b|social.?security", hint): fix.append("Asks for a Social Security number. Don't collect it here")
        if a.get("type") == "password": look.append("There's a password box. Passwords belong with a login service, never in this file")
    if "localStorage" in js:
        t(bool(re.search(r"try\s*\{[^}]*localStorage", js)), "Keeps going if the browser won't save", "localStorage isn't inside try and catch. It crashes in private windows")
        t(bool(re.search(r"download|createObjectURL", js)) and 'type="file"' in s, "Has backup and bring back", "Saves on the device but has no backup and restore")
    if re.search(r"\.innerHTML\s*\+?=(?!\s*(\"\"|''|``))|insertAdjacentHTML|document\.write", js): look.append("Uses innerHTML. If anything a person typed goes in there, use textContent")
    out = [x["a"].get("src") or x["a"].get("href") for x in of("script", "link") if re.match(r"(https?:)?//", x["a"].get("src") or (x["a"].get("href", "") if x["a"].get("rel") == "stylesheet" else ""))]
    if out: look.append("Loads from other websites: " + ", ".join(out) + ". It breaks offline, and they can see visitors")
    if re.search(r"\b(alert|confirm|prompt)\(", js): look.append("Uses browser pop-up boxes. A message on the page is nicer, and undo beats are-you-sure")
    if "\u2014" in text: look.append("Has a long dash in the words")
    return fix, owner, look, ok


STATE = """() => { window.__n = window.__n || 0; if (!window.__w) { window.__w = 1;
 new MutationObserver(m => window.__n += m.length).observe(document, {subtree:true, childList:true, attributes:true, characterData:true});
 for (const [o,k] of [[window,'print'],[window,'alert'],[window,'open']]) o[k] = () => { window.__n++; return null; };
 const c = navigator.clipboard; if (c) c.writeText = async () => { window.__n++; };
 HTMLInputElement.prototype.showPicker = function(){ window.__n++; }; } }"""


def browser(target, pics):
    fix, look, ok = [], [], []
    try: from playwright.sync_api import sync_playwright
    except ImportError: return fix, ["No Playwright here, so nobody clicked the buttons. Open it and press every one yourself, then make the window phone size"], ok
    with sync_playwright() as pw:
        try: b = pw.chromium.launch()
        except Exception: return fix, ["Playwright is here but has no browser. Run: playwright install chromium. Or press every button yourself"], ok
        for name, w, h in (("phone", 390, 844), ("computer", 1280, 860)):
            ctx = b.new_context(viewport={"width": w, "height": h}, accept_downloads=True); pg = ctx.new_page(); errs, seen = [], {"d": 0}
            start = target if target.startswith("http") else pathlib.Path(target).resolve().as_uri(); site = start.split("#")[0]
            # stay on this app: no texts, emails, calls or other sites
            ctx.route("**/*", lambda r: r.continue_() if r.request.url.startswith(("file:", "data:", "blob:", "http://localhost", "http://127.0.0.1")) else r.abort())
            pg.on("pageerror", lambda e: errs.append(str(e).split("\n")[0])); pg.on("console", lambda m: errs.append(m.text) if m.type == "error" and "ERR_FAILED" not in m.text else None)
            pg.on("download", lambda d: seen.__setitem__("d", seen["d"] + 1)); pg.on("dialog", lambda d: d.dismiss()); pg.on("request", lambda r: seen.__setitem__("d", seen["d"] + 1))
            pg.on("popup", lambda q: (seen.__setitem__("d", seen["d"] + 1), q.close()))
            pg.goto(start); pg.wait_for_timeout(400)
            if pics: os.makedirs(pics, exist_ok=True); pg.screenshot(path=os.path.join(pics, name + ".png"), full_page=True)
            views = sorted(set(pg.eval_on_selector_all("a[href^='#']", "e=>e.map(x=>x.getAttribute('href')).filter(h=>h.length>1)"))) or []
            dead, small, wide, n, done = [], set(), [], 0, set()
            for v in [""] + views:
                def fresh():
                    pg.goto("about:blank"); pg.goto(site + v); pg.wait_for_timeout(120)
                    pg.evaluate("document.querySelectorAll('details').forEach(d=>d.open=true)"); pg.evaluate(STATE)
                fresh(); over = pg.evaluate("document.documentElement.scrollWidth-innerWidth")
                if over > 1: wide.append(f"{v or 'first page'} by {over}px")
                small |= set(pg.evaluate("""()=>[...document.querySelectorAll('a,button,input,select,summary')].filter(e=>{if(e.type=='checkbox'||e.type=='radio'||e.type=='file'){e=e.closest('label')||e} const r=e.getBoundingClientRect(),i=e.tagName=='A'&&getComputedStyle(e).display=='inline'&&e.closest('p,li');return !i&&r.width&&r.height&&(r.height<43.5||r.width<43.5)}).map(e=>(e.textContent.trim()||e.id||e.getAttribute('aria-label')||e.tagName).slice(0,28))"""))
                for i in range(min(pg.locator("button").count(), 60)):
                    if i >= pg.locator("button").count(): break
                    x = pg.locator("button").nth(i)
                    if not x.is_visible() or not x.is_enabled(): continue
                    label = (x.get_attribute("aria-label") or x.inner_text()).strip()[:40]
                    if label in done: continue
                    done.add(label); before = (pg.evaluate("window.__n"), seen["d"], pg.url)
                    was = pg.evaluate("document.activeElement&&(document.activeElement.id||document.activeElement.tagName)")
                    try: x.click(timeout=1500)
                    except Exception: dead.append(label + " (something covers it)"); fresh(); continue
                    pg.wait_for_timeout(90); n += 1
                    try: same = before == (pg.evaluate("window.__n"), seen["d"], pg.url) and pg.evaluate("document.activeElement&&(document.activeElement.id||document.activeElement.tagName)") in (was, "BUTTON", x.get_attribute("id"))
                    except Exception: same = False
                    if same: dead.append(label)
                    fresh()
            t = lambda good, yes, no: (ok if good else fix).append(f"{name}: " + (yes if good else no))
            t(not errs, "no errors", "errors: " + "; ".join(dict.fromkeys(errs))); t(not wide, "nothing runs off the side", "scrolls sideways, " + ", ".join(wide))
            t(not dead, f"pressed {n} buttons, every one did something", "buttons that did nothing: " + ", ".join(dead)); t(not small, "everything is big enough to tap", "too small to tap (under 44px): " + ", ".join(sorted(small)))
            ctx.close()
        b.close()
    return fix, look, ok


def main():
    args = sys.argv[1:]; pics = None; skip = "--no-browser" in args; args = [a for a in args if a != "--no-browser"]
    if "--pictures" in args:
        i = args.index("--pictures")
        if i + 1 >= len(args): sys.exit("--pictures needs a folder name after it")
        pics = args[i + 1]; del args[i:i + 2]
    if len(args) != 1: sys.exit(__doc__)
    target = args[0]; fix, owner, look, ok, pages = [], [], [], [], []
    if target.startswith("http"):
        if not re.match(r"http://(localhost|127\.0\.0\.1)(:\d+)?(/|$)", target): sys.exit("This clicks every button, so it only runs on an app on this computer (http://localhost).")
        pages = [target]; look.append("A running app: check the security list in references/security-and-data.md by hand. This can't see logins or who can read what")
    elif os.path.isdir(target):
        for root, dirs, files in os.walk(target):
            dirs[:] = [d for d in dirs if d not in SKIP]
            for f in sorted(files):
                p = os.path.join(root, f)
                if f.endswith(".html"): pages.append(p)
                elif f.endswith(TEXTS) or f.startswith(".env"):
                    k = find_keys(read(p))
                    if k: (look if f.startswith(".env") else fix).append(f"{p}: found {', '.join(k)}. " + ("Fine here, as long as this file never goes online or into GitHub" if f.startswith(".env") else "Move it to a secret setting, cancel it, make a new one"))
        if not pages: look.append("No .html pages here. Start the app and run this again on its http://localhost address")
    elif os.path.isfile(target): pages = [target]
    else: sys.exit("Can't find " + target)
    for p in pages:
        tag = (os.path.relpath(p, target) + ": ") if os.path.isdir(target) else ""
        if not p.startswith("http"):
            for box, got in zip((fix, owner, look, ok), plain(p)): box += [tag + x for x in got]
        if not skip:
            sub = os.path.join(pics, re.sub(r"\W+", "-", tag)) if pics and tag else pics
            for box, got in zip((fix, look, ok), browser(p, sub)): box += [tag + x for x in got]
    for word, box in (("ok   ", ok), ("LOOK ", look), ("OWNER", owner), ("FIX  ", fix)):
        for x in dict.fromkeys(box): print(f"  {word}  {x}")
    print(f"\n{len(ok)} fine, {len(set(fix))} to fix, {len(set(owner))} for the owner, {len(set(look))} to look at.")
    print("Not done yet." if fix else "Works. Not ready to go online until the owner items are filled in." if owner else "Passed. Now use it yourself for five minutes.")
    return 1 if fix else 0


if __name__ == "__main__":
    sys.exit(main())
