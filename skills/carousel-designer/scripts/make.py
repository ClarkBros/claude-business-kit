#!/usr/bin/env python3
"""One idea in, ten finished slides out.

  python3 make.py looks                         the seven looks, in words
  python3 make.py try carousel.json             the first slide in all seven looks, on one sheet, to pick from
  python3 make.py make carousel.json            check the words, make the slides, check the pictures, make the sheet
  python3 make.py make carousel.json --words    only check the words (fast, do this first)
  python3 make.py make carousel.json --redo 4   make slide 4 again even if nothing changed

Change one slide in the file and run it again: only that slide's picture is made again.

Needs a browser to make PNGs: Playwright (pip install playwright, playwright install chromium), or Chrome or
Edge on this computer. With neither, it still writes slides.html, which has its own Save button.
Nothing leaves the computer. Nothing is posted.
"""
import base64, hashlib, html, json, mimetypes, os, re, shutil, subprocess, sys, tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE)
import words  # noqa: E402

SIZES = {"portrait": (1080, 1350), "square": (1080, 1080)}
FONT = {"Anton": [("anton", "400", "normal")], "Archivo Black": [("archivo-black", "400", "normal")], "DM Sans": [("dm-sans", "100 900", "normal")],
        "Gelasio": [("gelasio", "400 700", "normal"), ("gelasio-italic", "400 700", "italic")], "Permanent Marker": [("marker", "400", "normal")],
        "Courier Prime": [("courier-prime", "400", "normal"), ("courier-prime-bold", "700", "normal")], "Plex Mono": [("plex-mono", "600", "normal")],
        "Barlow Condensed": [("barlow-condensed", "700", "normal")]}
LOOKS = {  # fonts, colour of each slide in turn, (cover, payoff, last), biggest headline
    "poster": (["Anton", "DM Sans"], ["light", "dark", "light", "main"], ("main", "main", "dark"), 270, "Tall heavy capitals, whole slides of colour, huge numbers. Trades, gyms, sales, strong opinions."),
    "magazine": (["Gelasio", "DM Sans"], ["light"], ("light", "dark", "main"), 190, "Bookish letters, thin lines, lots of quiet space. Homes, food, weddings, advice, stories."),
    "grid": (["DM Sans"], ["light", "light", "dark"], ("main", "main", "light"), 190, "Plain bold letters and one big circle that rolls from slide to slide. Coaching, software, clinics, money."),
    "sign": (["Archivo Black", "DM Sans"], ["light", "main", "light", "dark"], ("main", "dark", "main"), 170, "A painted sign with bolts in the corners, everything centred. Local shops, rules, warnings, how-to."),
    "receipt": (["Courier Prime", "DM Sans"], ["main"], ("main", "dark", "main"), 170, "A till receipt on a coloured counter. Prices, costs, what you get, mistakes that cost money."),
    "notebook": (["Permanent Marker", "DM Sans"], ["light"], ("light", "light", "main"), 170, "Marker pen on ruled paper with a highlighter. Teaching, lists, behind the scenes, friendly people."),
    "blueprint": (["Barlow Condensed", "Plex Mono", "DM Sans"], ["dark"], ("dark", "light", "dark"), 250, "A builder's drawing with a fine grid and measured lines. Step by step, how it's built, building trades."),
}
DEFAULT = {"name": "[Your business]", "handle": "", "logo": "", "logo_on_dark": "", "main": "#d4181f", "dark": "#15171c", "light": "#f6f4ef"}


def die(m):
    sys.exit("STOPPED: " + m)


def rgb(h):
    return [int(h.lstrip("#")[i:i + 2], 16) for i in (0, 2, 4)]


def lum(h):
    v = [x / 255 for x in rgb(h)]
    v = [x / 12.92 if x <= .03928 else ((x + .055) / 1.055) ** 2.4 for x in v]
    return .2126 * v[0] + .7152 * v[1] + .0722 * v[2]


def contrast(a, b):
    a, b = sorted((lum(a), lum(b)), reverse=True)
    return (a + .05) / (b + .05)


def mix(a, b, t):
    return "#" + "".join("%02x" % round(x + (y - x) * t) for x, y in zip(rgb(a), rgb(b)))


def readable(color, on, need=4.6):
    """Move a brand colour just far enough to be read on this background."""
    t, c, target = 0, color, "#ffffff" if lum(on) < .2 else "#000000"
    while contrast(c, on) < need and t < 1:
        t += .04
        c = mix(color, target, min(t, 1))
    return c


def data_uri(path, base):
    p = path if os.path.isabs(path) else os.path.join(base, path)
    if not os.path.exists(p):
        die("can't find the picture %s" % path)
    kind = mimetypes.guess_type(p)[0] or ""
    if kind not in ("image/png", "image/jpeg", "image/webp", "image/svg+xml"):
        die("%s isn't a picture a browser can show. Save it as JPG or PNG. iPhone HEIC files need converting." % path)
    return "data:%s;base64,%s" % (kind, base64.b64encode(open(p, "rb").read()).decode())


def rich(s):
    s = re.sub(r"(?<![\w.,!?])'(?=\w)", "\u2018", re.sub(r'(^|[\s(*])"', "\\1\u201c", str(s))).replace('"', "\u201d").replace("'", "\u2019")
    s = re.sub(r"\*([^*\n]+)\*", r"<em>\1</em>", html.escape(str(s)))
    s = re.sub(r"\(?\d[\d() .-]*-\d[\d-]*", r'<span style="white-space:nowrap">\g<0></span>', s)     # a phone number stays on one line
    return s.replace("\n", "<br>")


ARROW = '<svg class="arrow" viewBox="0 0 92 44"><path d="M0 22H86M66 4l20 18-20 18"/></svg>'


def slide(s, i, total, look, size, brand, base):
    fonts, turn, ends, biggest, _ = LOOKS[look]
    t = s["type"]
    if s.get("color"):
        tone = s["color"]
    else:
        tone = ends[0] if t == "cover" else ends[2] if t == "cta" else ends[1] if t == "payoff" else turn[(i - 2) % len(turn)]
    sq = size == "square"
    fit = lambda cls, text, lo, hi: '<div class="fit %s" data-fit="%d,%d"><div>%s</div></div>' % (cls, lo, hi * (.8 if sq else 1), text)
    n = '<div class="big-n" data-art>%s</div>' % rich(s["n"]) if s.get("n") else ""
    tx = '<p class="tx">%s</p>' % rich(s["text"]) if s.get("text") else ""
    head = rich(s.get("head", ""))
    if t == "cover":
        body = fit("hd", head, 64, biggest) + tx
    elif t == "point":
        body = n + fit("hd", head, 60, biggest * .95) + tx
    elif t == "number":
        body = fit("num", rich(s["number"]), 130, 620) + '<h2 class="hd h2">%s</h2>' % head + tx
    elif t == "list":
        body = '<h2 class="hd">%s</h2><ul style="--li:%dpx">' % (head, {2: 66, 3: 62, 4: 54}.get(len(s["items"]), 48) * (.8 if sq else 1)) + "".join(
            "<li><b>%s</b><span>%s</span></li>" % (k, rich(x)) if not isinstance(x, dict) else '<li class="p"><b>%s</b><span style="flex:1">%s</span><span>%s</span></li>' % (k, rich(x["t"]), rich(x["p"]))
            for k, x in enumerate(s["items"], 1)) + "</ul>" + tx
    elif t == "compare":
        body = "".join('<div class="side %s"><div class="lab">%s</div>%s</div>' % (k, rich(s[k]["label"]), fit("hd", rich(s[k]["text"]), 46, biggest * .5)) for k in "ab")
    elif t in ("quote", "payoff"):
        body = fit("hd", head, 56, biggest * (.9)) + tx
    elif t == "photo":
        body = '<div class="pic"><img alt="" src="%s" style="object-position:%s"></div>' % (data_uri(s["photo"], base), html.escape(s.get("focus", "50% 50%"))) + fit("hd", head, 46, biggest * .5) + tx
    else:
        body = fit("hd", head, 56, biggest * .9) + tx + '<div class="go">%s</div>' % rich(s["action"]) + ('<div class="bars" data-art></div>' if look == "receipt" else "")
    lightbg = tone == "light" or look == "receipt"
    if tone == "main" and not lightbg:
        lightbg = lum(brand["main"]) > .35
    logo = brand.get("logo") if lightbg else brand.get("logo_on_dark")
    who = '<img class="logo" alt="%s" src="%s">' % (html.escape(brand["name"]), data_uri(logo, brand["_base"])) if logo else rich(brand["name"])
    top = '<header class="top"><span class="who">%s</span><span class="no">%d/%d</span></header>' % (who, i, total)
    left = rich(s["swipe"]) if s.get("swipe") else "%d/%d" % (i, total) if look == "sign" else ""
    ft = '<footer class="ft"><span>%s</span>%s</footer>' % (rich(brand["handle"] or "") if t == "cta" else left, "" if t == "cta" else ARROW)
    mid = '<div class="in">%s</div>' % body
    if look == "grid":
        pos = [320, 40, 160, 280][(i - 1) % 4]
        hole = '<i data-art></i>' if t not in ("number", "list", "compare") else ""
        num = '<div class="big-n over" data-art style="right:auto;left:%dpx;width:760px;text-align:center">%s</div>' % (pos, rich(s["n"])) if s.get("n") and hole else ""
        mid = mid.replace(n, "") if n else mid
        inner = ('<div class="shape" style="--cx:%dpx">%s%s%s</div>' % (pos, hole, num, top) if t != "photo" else top) + mid + ft
    elif look == "receipt":
        inner = '<div class="paper">%s%s%s</div>' % (top, mid, ft)
    else:
        inner = {"sign": '<div class="bolts"><i></i><i></i><i></i><i></i></div>', "notebook": '<div class="lines"></div><div class="holes"><i></i><i></i><i></i></div>'}.get(look, "") + top + mid + ft
    return '<section class="s k-%s %s t-%s%s%s" id="s%d" data-i="%d" style="--gx:%dpx">%s</section>' % (look, tone, t, " sq" if sq else "", " weak" if contrast(brand["main"], brand["light"]) < 2.6 else "", i, i, -(1080 * (i - 1)) % 54, inner)


def css_for(look, size, brand):
    fonts = LOOKS[look][0]
    main, dark, light = brand["main"], brand["dark"], brand["light"]
    for k in (main, dark, light):
        if not re.fullmatch(r"#[0-9a-fA-F]{6}", k):
            die("colours look like #d4181f, not %s" % k)
    if contrast(dark, light) < 7:
        die("'dark' and 'light' in the brand file are too close together. One should be nearly black, the other nearly white.")
    if look == "blueprint":         # the drawing is done on a deep shade of their own colour
        dark = mix(main, dark, .5 if contrast(main, light) >= 2.6 else .9)
        while contrast(dark, light) < 7.5:
            dark = mix(dark, "#000000", .12)
    on_main = max((light, brand["dark"]), key=lambda c: contrast(c, main))
    if contrast(on_main, main) < 4.6:
        on_main = max(("#ffffff", "#000000"), key=lambda c: contrast(c, main))
    v = {"main": main, "dark": dark, "light": light, "on-main": on_main, "main-on-light": readable(main, light) if contrast(main, light) >= 2.6 else dark, "main-on-dark": readable(main, dark),
         "main-ink": readable(main, on_main), "hi": mix(main, "#ffffff", .62), "hi-ink": "#111111", "hole": mix(light, dark, .72), "w": "%dpx" % SIZES[size][0], "h": "%dpx" % SIZES[size][1]}
    out = []
    for n in fonts + ([] if "DM Sans" in fonts else ["DM Sans"]):
        for f, w, st in FONT[n]:
            b = base64.b64encode(open(os.path.join(ROOT, "fonts", f + ".woff2"), "rb").read()).decode()
            out.append("@font-face{font-family:'%s';font-weight:%s;font-style:%s;src:url(data:font/woff2;base64,%s) format('woff2')}" % (n, w, st, b))
    read = lambda f: open(os.path.join(ROOT, "looks", f), encoding="utf-8").read()
    return "".join(out) + ":root{" + "".join("--%s:%s;" % x for x in v.items()) + "}" + read("_base.css") + read(look + ".css")


def page(slides, css, title):
    js = open(os.path.join(ROOT, "looks", "_base.js"), encoding="utf-8").read()
    return ('<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>%s</title><style>%s</style></head><body>'
            '<div id="deck">%s</div><div id="bar"><button type="button" id="save">Save all slides</button><span id="msg">%d slides</span></div><script>%s</script></body></html>') % (
                html.escape(title), css, "".join('<div class="wrap">%s</div>' % s for s in slides), len(slides), js)


def chrome():
    for n in ("google-chrome", "google-chrome-stable", "chromium", "chromium-browser", "microsoft-edge", "chrome"):
        if shutil.which(n):
            return shutil.which(n)
    for p in ("/Applications/Google Chrome.app/Contents/MacOS/Google Chrome", "/Applications/Microsoft Edge.app/Contents/MacOS/Microsoft Edge",
              r"C:\Program Files\Google\Chrome\Application\chrome.exe", r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe"):
        if os.path.exists(p):
            return p


def sheet_page(pics, labels, size):
    W, H = SIZES[size]
    w = 380
    cells = "".join('<figure><img src="file://%s"><figcaption>%s</figcaption></figure>' % (html.escape(p), html.escape(str(l))) for p, l in zip(pics, labels))
    return ('<!doctype html><meta charset="utf-8"><style>body{margin:0;background:#e9e9ea;font:700 26px system-ui,sans-serif;color:#111}div{display:grid;grid-template-columns:repeat(5,%dpx);gap:26px;padding:30px}'
            'figure{margin:0}img{width:%dpx;height:%dpx;display:block}figcaption{padding-top:10px}</style><div>%s</div>' % (w, w, w * H // W, cells)), 5 * w + 4 * 26 + 60, (len(pics) + 4) // 5 * (w * H // W + 72) + 34


def shoot(htmlfile, jobs, size, sheet=None):
    """jobs: [(slide number, png path)]. Returns problems by slide, or None when nothing could check them."""
    W, H = SIZES[size]
    try:
        import check
        return check.run(htmlfile, jobs, W, H, sheet)
    except ImportError:
        pass
    exe = chrome()
    if not exe:
        return "nobrowser"
    with tempfile.TemporaryDirectory() as t:
        def snap(url, png, w, h):
            subprocess.run([exe, "--headless=new", "--no-sandbox", "--disable-gpu", "--hide-scrollbars", "--allow-file-access-from-files", "--user-data-dir=" + t, "--window-size=%d,%d" % (w, h),
                            "--virtual-time-budget=5000", "--screenshot=" + os.path.abspath(png), url], capture_output=True, timeout=90)
        for n, png in jobs:
            snap("file://%s#export-%d" % (os.path.abspath(htmlfile), n), png, W, H)
        if sheet:
            h, w2, h2 = sheet_page(*sheet[:2], size)
            p = os.path.join(t, "sheet.html")
            open(p, "w", encoding="utf-8").write(h)
            snap("file://" + p, sheet[2], w2, h2)
    return None


def load(path):
    base = os.path.dirname(os.path.abspath(path))
    d = json.load(open(path, encoding="utf-8"))
    b = d.get("brand", {})
    brand = dict(DEFAULT)
    brand["_base"] = base
    if isinstance(b, str):
        p = os.path.join(base, b)
        brand.update(json.load(open(p, encoding="utf-8")))
        brand["_base"] = os.path.dirname(os.path.abspath(p))
    else:
        brand.update(b)
    size = d.get("size", "portrait")
    if size not in SIZES:
        die("size is portrait or square")
    if d.get("look") not in LOOKS:
        die("look should be one of: " + ", ".join(LOOKS))
    return d, brand, size, base


def main():
    a = sys.argv[1:]
    if a[:1] == ["looks"]:
        for k, v in LOOKS.items():
            print("%-10s %s" % (k, v[4]))
        return
    if a[:1] not in (["make"], ["try"]) or len(a) < 2:
        print(__doc__)
        return
    d, brand, size, base = load(a[1])
    slides, total = d["slides"], len(d["slides"])
    out = os.path.join(base, d.get("out", "carousel"))
    bad, notes = words.check(d, brand)
    if a[0] == "try":
        os.makedirs(out, exist_ok=True)
        with tempfile.TemporaryDirectory() as t:
            pics = []
            for k in LOOKS:
                f = os.path.join(t, k + ".html")
                open(f, "w", encoding="utf-8").write(page([slide(slides[0], 1, total, k, size, brand, base)], css_for(k, size, brand), k))
                pics.append(os.path.join(t, k + ".png"))
                if shoot(f, [(1, pics[-1])], size, (pics, list(LOOKS), os.path.join(out, "pick-a-look.png")) if k == list(LOOKS)[-1] else None) == "nobrowser":
                    die("no browser here to make pictures. Pick a look from the words: make.py looks")
        print("Saved %s. Seven looks, left to right: %s" % (os.path.join(out, "pick-a-look.png"), ", ".join(LOOKS)))
        return
    print("THE STORY, first lines only. Read it out loud. Does each one make you want the next?")
    for i, s in enumerate(slides, 1):
        print("  %2d. %-8s %s" % (i, s.get("type", "?"), words.headline(s)))
    for x in bad:
        print("FIX ", x)
    for x in notes:
        print("LOOK", x)
    if any(x.startswith("slide") and "needs" in x for x in bad):
        sys.exit(1)
    if "--words" in a:
        sys.exit(bool(bad))
    os.makedirs(out, exist_ok=True)
    css = css_for(d["look"], size, brand)
    parts = [slide(s, i, total, d["look"], size, brand, base) for i, s in enumerate(slides, 1)]
    web = os.path.join(out, "slides.html")
    open(web, "w", encoding="utf-8").write(page(parts, css, d.get("out", "carousel")))
    memo = os.path.join(out, ".made.json")
    old = json.load(open(memo)) if os.path.exists(memo) else {}
    new = {str(i): hashlib.sha1((css + p).encode()).hexdigest() for i, p in enumerate(parts, 1)}
    redo = [int(x) for x in a[a.index("--redo") + 1].split(",")] if "--redo" in a else []
    name = lambda i: os.path.join(out, "%02d.png" % i)
    jobs = [(i, name(i)) for i in range(1, total + 1) if i in redo or old.get(str(i)) != new[str(i)] or not os.path.exists(name(i))]
    for f in os.listdir(out):
        if re.fullmatch(r"\d\d\.png", f) and int(f[:2]) > total:
            os.remove(os.path.join(out, f))
    sheet = ([name(i) for i in range(1, total + 1)], list(range(1, total + 1)), os.path.join(out, "contact-sheet.png"))
    found = shoot(web, jobs, size, sheet)
    if d.get("caption"):
        alt = [s.get("alt") or words.headline(s) for s in slides]
        open(os.path.join(out, "caption.txt"), "w", encoding="utf-8").write(d["caption"].strip() + "\n\n----\nDescriptions for people who can't see the pictures. Paste each one into its slide's alt text.\n" + "".join("%d. %s\n" % (i, re.sub(r"\*", "", x)) for i, x in enumerate(alt, 1)))
    if found == "nobrowser":
        print("\nNo browser here, so no PNGs and no picture check. Open %s in Chrome and press Save all slides." % web)
        sys.exit(bool(bad))
    json.dump(new, open(memo, "w"))
    print("\nMade slide %s. Left alone: %s." % (", ".join(str(j[0]) for j in jobs) or "none", ", ".join(str(i) for i in range(1, total + 1) if i not in [j[0] for j in jobs]) or "none"))
    print("Files in %s: 01.png to %02d.png, contact-sheet.png%s, slides.html" % (out, total, ", caption.txt" if d.get("caption") else ""))
    if found is None:
        print("The picture check did not run, because Playwright isn't installed. Look at every slide closely.")
    else:
        for i, ps in sorted(found.items()):
            for p in ps:
                print("FIX  slide %d: %s" % (i, p))
                bad.append(p)
    print(("Checks passed." if found is not None else "The words pass.") + " Now open contact-sheet.png and look." if not bad else "%d things to fix." % len(bad))
    sys.exit(bool(bad))


if __name__ == "__main__":
    main()
