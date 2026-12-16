#!/usr/bin/env python3
"""Put the fonts (and photos, if you want) inside the page so it is one file.

  python3 build_page.py draft.html index.html            fonts only
  python3 build_page.py draft.html index.html --photos   fonts and photos

Looks for a line like  /* FONTS: gabarito, figtree */  and swaps it for the real fonts in assets/fonts.
Python 3 only. If a font is missing the page still works with the backup font.
"""
import base64, mimetypes, os, re, sys
HERE = os.path.dirname(os.path.abspath(__file__)); FONTS = os.path.join(HERE, "..", "assets", "fonts")

def fonts(m):
    css = []
    for f in [x.strip() for x in m[1].split(",") if x.strip()]:
        p = os.path.join(FONTS, f + ".woff2")
        if not os.path.exists(p): print("Font not found, using the backup font:", f); continue
        w = "400" if f == "young-serif" else "100 900"
        css.append('@font-face{font-family:"%s";font-weight:%s;font-display:swap;src:url(data:font/woff2;base64,%s) format("woff2")}' % (
            f.replace("-", " ").title(), w, base64.b64encode(open(p, "rb").read()).decode()))
    return "/* fonts inside this file: %s, SIL Open Font License 1.1 */\n" % m[1].strip() + "\n".join(css)

def main():
    a = [x for x in sys.argv[1:] if not x.startswith("--")]
    if len(a) != 2: sys.exit(__doc__)
    s = open(a[0], encoding="utf-8").read(); base = os.path.dirname(os.path.abspath(a[0]))
    s = re.sub(r"/\* FONTS: ([\w ,-]+?) ?\*/", fonts, s)
    if "--photos" in sys.argv:
        def pic(m):
            p = os.path.join(base, m[2])
            if re.match(r"(https?:|data:)", m[2]) or not os.path.exists(p): return m[0]
            kb = os.path.getsize(p) // 1024
            if kb > 400: print("Big photo (%d KB), shrink it to about 1600 pixels wide: %s" % (kb, m[2]))
            return m[1] + "data:%s;base64,%s" % (mimetypes.guess_type(p)[0] or "image/jpeg", base64.b64encode(open(p, "rb").read()).decode()) + m[3]
        s = re.sub(r'(<img[^>]*\ssrc=")([^"]+)(")', pic, s)
    open(a[1], "w", encoding="utf-8").write(s); print("Made %s (%d KB)" % (a[1], len(s.encode()) // 1024))
main()
