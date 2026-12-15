#!/usr/bin/env python3
"""Take pictures of the page at phone and computer size, and catch sideways scrolling and small buttons.

  python3 look.py index.html pictures/

Needs Playwright (pip install playwright, then playwright install chromium). If it isn't here, this says so
and you check by opening the page and making the window narrow.
"""
import os, pathlib, sys
if len(sys.argv) != 3: sys.exit(__doc__)
try: from playwright.sync_api import sync_playwright
except ImportError: print("No Playwright here. Open the page in a browser and drag the window to phone width."); sys.exit(0)
url = pathlib.Path(sys.argv[1]).resolve().as_uri(); out = sys.argv[2]; os.makedirs(out, exist_ok=True); bad = 0
with sync_playwright() as p:
    b = p.chromium.launch()
    for name, w, h in (("phone", 390, 844), ("small-phone", 320, 640), ("computer", 1280, 860)):
        pg = b.new_page(viewport={"width": w, "height": h}); errs = []
        pg.on("pageerror", lambda e: errs.append(str(e))); pg.on("console", lambda m: errs.append(m.text) if m.type == "error" else None)
        pg.goto(url); pg.wait_for_timeout(2600)
        pg.screenshot(path="%s/%s-first-screen.png" % (out, name)); pg.screenshot(path="%s/%s-whole.png" % (out, name), full_page=True)
        over = pg.evaluate("document.documentElement.scrollWidth-innerWidth")
        small = pg.evaluate("[...document.querySelectorAll('a,button,input,select,summary')].filter(e=>{let r=e.getBoundingClientRect();return r.height&&r.height<43.5}).map(e=>e.textContent.trim().slice(0,30))")
        above = pg.evaluate("[...document.querySelectorAll('a.btn,button.btn')].some(e=>{let r=e.getBoundingClientRect();return r.top>=0&&r.bottom<=innerHeight})")
        print("%s: %s, %s, %s, %s" % (name, "scrolls sideways by %dpx" % over if over > 0 else "fits", "button on first screen" if above else "NO button on first screen", "small tap targets: %s" % small if small else "tap targets fine", "errors: %s" % errs if errs else "no errors"))
        bad += (over > 0) + (not above) + bool(errs)
    b.close()
sys.exit(1 if bad else 0)
