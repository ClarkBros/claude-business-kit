#!/usr/bin/env python3
"""Make a finished post, flyer, story or menu.

  python3 make.py list                        show the layouts and what each one needs
  python3 make.py make design.json            write the HTML, export the PNG, run the checks
  python3 make.py make design.json --pdf      also write a print PDF

design.json:
  {"template": "big-number", "size": "square", "out": "spring-offer",
   "brand": "brand.json", "colors": "dark", "fields": {"number": "$149", ...}}
It can also be a list of designs, for a set. The same design can be made in several
sizes with "sizes": ["square", "story"].

In text: *word* makes the template's highlight, and a line break is a line break.
Photos are file paths. They are built into the HTML, so it is one file.
"""
import base64, html, json, mimetypes, os, re, shutil, subprocess, sys, tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE)
import qr  # noqa

SIZES = {"square": (1080, 1080), "portrait": (1080, 1350), "story": (1080, 1920), "wide": (1200, 630),
         "letter": (1275, 1650), "a4": (1240, 1754)}
FONTS = {"loud": ("Anton", "DM Sans"), "solid": ("Archivo Black", "DM Sans"),
         "classic": ("Gelasio", "DM Sans"), "clean": ("DM Sans", "DM Sans")}
FILES = {"Anton": [("anton", "400", "normal")], "Archivo Black": [("archivo-black", "400", "normal")],
         "DM Sans": [("dm-sans", "100 900", "normal")],
         "Gelasio": [("gelasio", "400 700", "normal"), ("gelasio-italic", "400 700", "italic")]}
DEFAULT = {"name": "[Your business]", "phone": "", "site": "", "handle": "", "logo": "", "logo_on_dark": "",
           "main": "#d4181f", "dark": "#15171c", "light": "#f6f4ef", "fonts": "solid"}


def die(m):
    sys.exit("STOPPED: " + m)


def lum(h):
    h = h.lstrip("#")
    h = "".join(c * 2 for c in h) if len(h) == 3 else h
    v = [int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)]
    v = [x / 12.92 if x <= .03928 else ((x + .055) / 1.055) ** 2.4 for x in v]
    return .2126 * v[0] + .7152 * v[1] + .0722 * v[2]


def contrast(a, b):
    a, b = sorted((lum(a), lum(b)), reverse=True)
    return (a + .05) / (b + .05)


def mix(a, b, t):
    f = lambda h: [int(h.lstrip("#")[i:i + 2], 16) for i in (0, 2, 4)]
    return "#" + "".join(f"{round(x + (y - x) * t):02x}" for x, y in zip(f(a), f(b)))


def readable(color, on):
    """Nudge a brand colour until it can be read on this background."""
    t = 0
    target = "#ffffff" if lum(on) < .2 else "#000000"
    c = color
    while contrast(c, on) < 4.5 and t < 1:
        t += .05
        c = mix(color, target, t)
    return c


def data_uri(path, base):
    p = path if os.path.isabs(path) else os.path.join(base, path)
    if not os.path.exists(p):
        die(f"can't find the picture {path}")
    kind = mimetypes.guess_type(p)[0] or ""
    if kind not in ("image/png", "image/jpeg", "image/webp", "image/svg+xml", "image/gif"):
        die(f"{path} isn't a picture a browser can show. Save it as JPG or PNG. (iPhone HEIC files need converting.)")
    raw = open(p, "rb").read()
    if kind == "image/jpeg":            # phones store which way is up separately, keep it as is
        pass
    return f"data:{kind};base64,{base64.b64encode(raw).decode()}"


def rich(s):
    s = html.escape(str(s))
    s = re.sub(r"(?<!\*)\*([^*\n]+)\*(?!\*)", r"<em>\1</em>", s)
    return s.replace("\n", "<br>")


def fill(t, ctx):
    """{{x}} text, {{{x}}} as is, {{#x}}...{{/x}} loop or if, {{^x}}...{{/x}} if not."""
    def block(m):
        inv, key, body = m.group(1) == "^", m.group(2), m.group(3)
        v = ctx.get(key)
        if inv:
            return fill(body, ctx) if not v else ""
        if isinstance(v, list):
            return "".join(fill(body, {**ctx, "n": i, **(x if isinstance(x, dict) else {"item": x})}) for i, x in enumerate(v, 1))
        return fill(body, ctx) if v else ""
    t = re.sub(r"\{\{([#^])(\w+)\}\}(.*?)\{\{/\2\}\}", block, t, flags=re.S)
    t = re.sub(r"\{\{\{(\w+)\}\}\}", lambda m: str(ctx.get(m.group(1), "")), t)
    return re.sub(r"\{\{(\w+)\}\}", lambda m: rich(ctx.get(m.group(1), "")), t)


def meta(name):
    p = os.path.join(ROOT, "templates", name + ".html")
    if not os.path.exists(p):
        die(f"no template called {name}. Run: make.py list")
    t = open(p, encoding="utf-8").read()
    m = re.match(r"\s*<!--(\{.*?\})-->", t, re.S)
    return json.loads(m.group(1)), t[m.end():]


def fontface(names):
    out = []
    for n in dict.fromkeys(names):
        for f, w, st in FILES[n]:
            b = base64.b64encode(open(os.path.join(ROOT, "fonts", f + ".woff2"), "rb").read()).decode()
            out.append(f"@font-face{{font-family:'{n}';font-weight:{w};font-style:{st};src:url(data:font/woff2;base64,{b}) format('woff2')}}")
    return "".join(out)


def build(d, size, base):
    info, body = meta(d["template"])
    if size not in info["sizes"]:
        die(f"{d['template']} works as {', '.join(info['sizes'])}, not {size}")
    brand = dict(DEFAULT)
    b = d.get("brand")
    if isinstance(b, str):
        bp = b if os.path.isabs(b) else os.path.join(base, b)
        brand.update(json.load(open(bp, encoding="utf-8")))
        bbase = os.path.dirname(os.path.abspath(bp))
    else:
        brand.update(b or {})
        bbase = base
    for k in ("main", "dark", "light"):
        if not re.fullmatch(r"#[0-9a-fA-F]{6}", brand[k]):
            die(f"brand colour {k} should look like #d4181f, not {brand[k]}")
    f = dict(d.get("fields", {}))
    miss = [k for k in info["needs"] if not f.get(k)]
    if miss:
        die(f"{d['template']} still needs: {', '.join(miss)}")
    odd = [k for k in f if k not in info["needs"] and k not in info["can"]]
    if odd:
        die(f"{d['template']} doesn't use: {', '.join(odd)}. It takes {', '.join(list(info['needs']) + list(info['can']))}")
    for k in list(f):
        if k.startswith("photo") and f[k]:
            f[k] = data_uri(f[k], base)
    if f.get("link"):
        f["qr"] = qr.svg(f["link"])
    head, text = FONTS.get(brand["fonts"]) or die("fonts should be one of: " + ", ".join(FONTS))
    W, H = SIZES[size]
    light, dark, main_ = brand["light"], brand["dark"], brand["main"]
    look = d.get("colors", info.get("colors", "light"))
    if look not in ("light", "dark", "main"):
        die("colors should be light, dark or main")
    bg = {"light": light, "dark": dark, "main": main_}[look]
    ink = dark if contrast(dark, bg) >= contrast(light, bg) else light
    pop = main_ if look != "main" else (light if ink == dark else dark)
    v = {"bg": bg, "ink": ink, "pop": pop, "pop-text": readable(pop, bg) if contrast(pop, bg) >= 2.6 else ink, "dark": dark, "light": light, "main": main_,
         "on-pop": max(("#ffffff", "#111111"), key=lambda c: contrast(c, pop)),
         "on-main": max(("#ffffff", "#111111"), key=lambda c: contrast(c, main_)),
         "on-ink": max(("#ffffff", "#111111"), key=lambda c: contrast(c, ink)),
         "soft": mix(bg, ink, .12), "quiet": readable(mix(bg, ink, .62), bg)}
    ctx = {**{k: brand[k] for k in ("name", "phone", "site", "handle")}, **f}
    # the logo made for dark backgrounds goes on dark ones; without it the name is set in type
    pick = brand.get("logo") if lum(bg) > .35 else brand.get("logo_on_dark")
    ctx["sig"] = f'<img class="logo" src="{data_uri(pick, bbase)}" alt="{html.escape(brand["name"])}">' if pick else rich(brand["name"])
    star = '<svg viewBox="0 0 24 24"><path d="M12 1.8l3.1 6.6 7.2.9-5.3 5 1.4 7.1L12 17.9l-6.4 3.5L7 14.3 1.7 9.3l7.2-.9z"/></svg>'
    if f.get("stars"):
        n = int(f["stars"])
        if not 1 <= n <= 5:
            die("stars should be 1 to 5")
        ctx["starsvg"] = star * n
    if f.get("tab"):
        if not brand["phone"]:
            die("tear-off tabs need a phone number in the brand file")
        ctx["tabs10"] = f"<div><span>{rich(f['tab'])}</span><b>{rich(brand['phone'])}</b></div>" * 10
    if d["template"] == "menu-board":
        ctx["menu"] = "".join('<section><h2 class="hd">' + rich(s["s"]) + "</h2>" + "".join(
            f'<div class="i"><p><span>{rich(i["t"])}</span><span>{rich(i.get("p", ""))}</span></p>' + (f'<small>{rich(i["d"])}</small>' if i.get("d") else "") + "</div>"
            for i in s["items"]) + "</section>" for s in f["sections"])
    ctx["contact"] = "   ".join(x for x in (brand["phone"], brand["site"] or brand["handle"]) if x)
    ctx[size] = True
    css = fontface((head, text)) + ":root{" + "".join(f"--{k}:{x};" for k, x in v.items()) + f"--head:'{head}';--text:'{text}';--w:{W}px;--h:{H}px}}"
    css += open(os.path.join(ROOT, "templates", "_base.css"), encoding="utf-8").read()
    js = open(os.path.join(ROOT, "templates", "_base.js"), encoding="utf-8").read()
    art = fill(body, ctx)
    style = "".join(re.findall(r"<style>(.*?)</style>", art, re.S))
    art = re.sub(r"<style>.*?</style>", "", art, flags=re.S)
    title = html.escape(d.get("out", d["template"]))
    return (f'<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">'
            f'<title>{title}</title><style>@page{{size:{W / 150 if size in ("letter", "a4") else W / 96}in {H / 150 if size in ("letter", "a4") else H / 96}in;margin:0}}{css}{style}</style></head>'
            f'<body class="{size} f-{brand["fonts"]} c-{look}" data-size="{size}" data-name="{title}"><div id="stage"><main id="art">{art.strip()}</main></div>'
            f'<div id="bar"><button type="button" id="save">Save as PNG</button><span id="msg">{W} x {H}</span></div><script>{js}</script></body></html>')


def chrome():
    for n in ("google-chrome", "google-chrome-stable", "chromium", "chromium-browser", "microsoft-edge", "chrome"):
        if shutil.which(n):
            return shutil.which(n)
    for p in ("/Applications/Google Chrome.app/Contents/MacOS/Google Chrome", "/Applications/Microsoft Edge.app/Contents/MacOS/Microsoft Edge",
              r"C:\Program Files\Google\Chrome\Application\chrome.exe", r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe"):
        if os.path.exists(p):
            return p


def export(path, png, size, pdf=None):
    W, H = SIZES[size]
    scale = 2 if size in ("letter", "a4") else 1
    try:
        import check
        return check.run(path, png, W, H, scale, pdf)
    except ImportError:
        pass
    exe = chrome()
    if not exe:
        print(f"  No browser here, so no PNG and no checks. Open {path} in any browser and press Save as PNG.")
        return None
    with tempfile.TemporaryDirectory() as t:
        subprocess.run([exe, "--headless=new", "--no-sandbox", "--disable-gpu", "--hide-scrollbars", f"--user-data-dir={t}", f"--force-device-scale-factor={scale}",
                        f"--window-size={W},{H}", "--virtual-time-budget=4000", f"--screenshot={os.path.abspath(png)}",
                        "file://" + os.path.abspath(path) + "#export"], capture_output=True, timeout=90)
    print("  PNG made with the browser on this computer. Playwright isn't installed, so the overflow check did not run. Look at it closely.")
    return None


def main():
    a = sys.argv[1:]
    if a[:1] == ["list"]:
        for f in sorted(os.listdir(os.path.join(ROOT, "templates"))):
            if f.endswith(".html"):
                m, _ = meta(f[:-5])
                print(f"\n{f[:-5]}  ({', '.join(m['sizes'])})\n  {m['use']}")
                for lab, k in (("needs", "needs"), ("can have", "can")):
                    print(f"  {lab}: " + "; ".join(f"{x} ({y})" for x, y in m[k].items()))
        return
    if a[:1] != ["make"] or len(a) < 2:
        print(__doc__)
        return
    base = os.path.dirname(os.path.abspath(a[1]))
    ds = json.load(open(a[1], encoding="utf-8"))
    bad = 0
    for d in ds if isinstance(ds, list) else [ds]:
        sizes = d.get("sizes") or [d.get("size") or meta(d["template"])[0]["sizes"][0]]
        for s in sizes:
            out = os.path.join(base, d.get("out", d["template"]) + (f"-{s}" if len(sizes) > 1 else ""))
            with open(out + ".html", "w", encoding="utf-8") as f:
                f.write(build(d, s, base))
            print(f"{os.path.basename(out)}  {d['template']}  {s}")
            probs = export(out + ".html", out + ".png", s, out + ".pdf" if "--pdf" in a else None)
            if probs:
                bad += 1
                for p in probs:
                    print("  FIX:", p)
            elif probs == []:
                print("  Checks passed.")
    if bad:
        sys.exit(1)


if __name__ == "__main__":
    main()
