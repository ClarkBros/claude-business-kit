#!/usr/bin/env python3
"""Make the picture that shows up when someone texts or posts the link (1200 by 630).

  python3 share_image.py index.html share.png "We wash the outside of your house." "Dalton Exterior Cleaning" "Dallas and Tarrant counties"

Takes the colors and fonts from the page. Uses Playwright if it is here. If not, it writes share-image.html
for you to open and screenshot.
"""
import html, os, pathlib, re, sys
if len(sys.argv) != 6: sys.exit(__doc__)
src, out, line, name, where = sys.argv[1:]
s = open(src, encoding="utf-8").read()
faces = "".join(re.findall(r"@font-face\{.*?\}", s)); root = re.search(r":root\s*\{.*?\}", s, re.S)
if not root: sys.exit("Couldn't find the colors (:root) in " + src)
e = html.escape; size = 168 if len(line) < 24 else 132 if len(line) < 42 else 104
if "Big Shoulders" in root[0]: size = int(size * 1.16)
page = """<!doctype html><meta charset="utf-8"><style>%s%s
*{box-sizing:border-box}body{margin:0;width:1200px;height:630px;background:var(--field);color:var(--ink);display:flex;flex-direction:column;justify-content:space-between;padding:60px 64px 0;overflow:hidden}
h1{font:800 %dpx/.92 var(--display);letter-spacing:-.02em;margin:0;text-wrap:balance}
p{margin:0 -64px;padding:26px 64px;background:var(--go);color:var(--on-go);font:600 36px/1.2 var(--text);display:flex;justify-content:space-between;gap:30px}</style><h1>%s</h1><p><span>%s</span><span>%s</span></p>""" % (faces, root[0], size, e(line), e(name), e(where))
try: from playwright.sync_api import sync_playwright
except ImportError:
    p = os.path.join(os.path.dirname(os.path.abspath(out)), "share-image.html"); open(p, "w", encoding="utf-8").write(page)
    print("No Playwright here. Open %s and take a 1200 by 630 screenshot, save it as %s" % (p, out)); sys.exit(0)
with sync_playwright() as p:
    b = p.chromium.launch(); g = b.new_page(viewport={"width": 1200, "height": 630}); g.set_content(page); g.wait_for_timeout(500)
    if g.evaluate("document.querySelector('h1').getBoundingClientRect().bottom>510"): print("The line is too long for the picture. Use fewer words.")
    g.screenshot(path=out); b.close()
print("Made " + out)
