#!/usr/bin/env python3
"""Look at every page of a small website and say what's wrong.

  python3 site_scan.py https://example.com [most pages, default 60]
  python3 site_scan.py folder-with-html-files/

Reads only. Waits a moment between pages so it doesn't bother the site. Python 3 only.
"""
import collections, json, os, re, sys, time, urllib.error, urllib.parse as U, urllib.request, urllib.robotparser
from html.parser import HTMLParser

class P(HTMLParser):
    def __init__(s): super().__init__(); s.t = ""; s.h1 = []; s.desc = ""; s.links = []; s.words = 0; s.noalt = 0; s.noindex = False; s.canon = ""; s.types = []; s.on = []; s.ld = ""; s.phone = False
    def handle_starttag(s, t, a):
        a = dict(a)
        if t not in ("img", "meta", "link", "br", "input", "hr", "source"): s.on.append("ld" if a.get("type") == "application/ld+json" else t)
        if t == "a": s.links.append(a.get("href") or ""); s.phone |= (a.get("href") or "").startswith(("tel:", "sms:"))
        if t == "img" and "alt" not in a: s.noalt += 1
        if t == "h1": s.h1.append("")
        if t == "link" and a.get("rel") == "canonical": s.canon = a.get("href", "")
        if t == "meta":
            n = (a.get("name") or "").lower()
            if n == "description": s.desc = a.get("content") or ""
            if n in ("robots", "googlebot") and "noindex" in (a.get("content") or "").lower(): s.noindex = True
    def handle_endtag(s, t):
        if s.on and s.on[-1] == "ld" and t == "script": s.types += re.findall(r'"@type"\s*:\s*"([^"]+)"', s.ld); s.ld = ""
        while s.on:
            x = s.on.pop()
            if x == t or (x == "ld" and t == "script"): break
    def handle_data(s, d):
        if "title" in s.on and "svg" not in s.on: s.t += d
        elif s.on and s.on[-1] == "ld": s.ld += d
        elif not {"script", "style"} & set(s.on):
            s.words += len(d.split())
            if "h1" in s.on and s.h1: s.h1[-1] += d

def get(u):
    try:
        r = urllib.request.urlopen(urllib.request.Request(u, headers={"User-Agent": "Mozilla/5.0 (small site check)"}), timeout=15)
        return r.status, r.headers.get("Content-Type", ""), r.read(3_000_000).decode(r.headers.get_content_charset() or "utf-8", "replace"), r.url
    except urllib.error.HTTPError as e: return e.code, "", "", u
    except Exception as e: return 0, "", str(e), u

def main():
    if len(sys.argv) < 2: sys.exit(__doc__)
    src, top = sys.argv[1], int(sys.argv[2]) if len(sys.argv) > 2 else 60
    pages, into, broken, skipped = {}, collections.Counter(), [], 0
    if os.path.isdir(src):
        root = os.path.abspath(src); files = [os.path.join(d, f) for d, _, fs in os.walk(root) for f in fs if f.endswith((".html", ".htm"))][:top]
        rel = lambda f: "/" + os.path.relpath(f, root).replace(os.sep, "/")
        for f in files: p = P(); p.feed(open(f, encoding="utf-8", errors="replace").read()); pages[rel(f)] = p
        for f in files:
            for l in set(x.split("#")[0].split("?")[0] for x in pages[rel(f)].links):
                if not l or re.match(r"[a-z]+:|\[", l): continue
                t = "/" + os.path.relpath(os.path.join(root if l.startswith("/") else os.path.dirname(f), l.lstrip("/")), root).replace(os.sep, "/")
                if t.endswith("/") or os.path.isdir(root + t): t = t.rstrip("/") + "/index.html"
                if t in pages: into[t] += t != rel(f)
                elif not os.path.exists(root + t): broken.append((rel(f), l))
        site = []
    else:
        if not src.startswith("http"): src = "https://" + src
        st, ct, body, real = get(src)
        if st != 200: sys.exit("Couldn't open %s (%s). Check the address, or ask the owner to paste the page list." % (src, st or body))
        host = U.urlparse(real).netloc; base = "%s://%s" % (U.urlparse(real).scheme, host); bots = urllib.robotparser.RobotFileParser(); r = get(base + "/robots.txt")
        bots.parse(r[2].splitlines() if r[0] == 200 else []); sm = get(base + "/sitemap.xml"); locs = [x.strip() for x in re.findall(r"<loc>(.*?)</loc>", sm[2], re.S)] if sm[0] == 200 else []
        site = [] if locs else ["No sitemap.xml at the usual address"]
        if not bots.can_fetch("Googlebot", base + "/"): site.append("robots.txt is blocking Google from the home page")
        if base.startswith("http:"): site.append("The site isn't on https")
        path = lambda u: (U.urlparse(u).path or "/") + ("?" + U.urlparse(u).query if U.urlparse(u).query else "")
        q, seen, frm = [real], {path(real)}, {}
        while q and len(pages) < top:
            u = q.pop(0); st, ct, body, _ = (st, ct, body, real) if u == real and not pages else get(u); k = path(u)
            if st != 200: broken.append((frm.get(k, "sitemap"), k + " (%s)" % (st or "no answer"))); continue
            if "html" not in ct: continue
            p = P(); p.feed(body); pages[k] = p
            for l in {path(U.urljoin(u, l)) for l in p.links if "[" not in l and U.urlparse(U.urljoin(u, l)).netloc == host and U.urlparse(U.urljoin(u, l)).scheme in ("http", "https")}:
                into[l] += l != k
                if l not in seen and bots.can_fetch("*", base + l): seen.add(l); frm[l] = k; q.append(base + l)
            if len(pages) == 1:
                for l in locs[:top]:
                    if U.urlparse(l).netloc == host and path(l) not in seen: seen.add(path(l)); q.append(l)
            time.sleep(.3)
        skipped = len(q)
    print("%d pages read%s\n" % (len(pages), ", %d more not read" % skipped if skipped else ""))
    out = [("SITE", x) for x in site] + [("BROKEN", "%s links to %s" % b) for b in broken]
    tt = collections.defaultdict(list)
    for k, p in pages.items(): tt[p.t.strip()].append(k)
    for t, ks in tt.items():
        if t and len(ks) > 1: out.append(("SAME TITLE", "%s: \"%s\"" % (", ".join(ks), t)))
    first = next(iter(pages), None)
    for k, p in pages.items():
        t = p.t.strip(); print("%s\n   title (%d): %s\n   headline: %s\n   %d words, %d links in, types: %s" % (k, len(t), t or "none", " / ".join(" ".join(h.split()) for h in p.h1) or "none", p.words, into[k], ", ".join(dict.fromkeys(p.types)) or "none"))
        def add(c, kind, msg):
            if c: out.append((kind, "%s: %s" % (k, msg)))
        small = re.search(r"privacy|terms|cart|login", k)
        add(p.noindex, "HIDDEN", "tells Google to stay away (noindex)"); add(not t, "TITLE", "has no title"); add(t and not 25 <= len(t) <= 65 and not small, "TITLE", "title is %d characters, aim for 25 to 60" % len(t))
        add(len(p.h1) != 1, "HEADLINE", "%d main headlines, should be 1" % len(p.h1)); add(not p.desc, "DESCRIPTION", "no description"); add(p.words < 250 and not small, "THIN", "only %d words" % p.words)
        add(into[k] == 0 and k != first and len(pages) > 1 and not k.endswith("/index.html"), "ALONE", "no other page links to it"); add(p.noalt, "PHOTOS", "%d with no description" % p.noalt); add(not p.phone and not small, "CONTACT", "no tap-to-call link")
        add("[" in t + p.desc + p.canon, "UNFINISHED", "still has [brackets] in the title, description or address")
    if not any(re.search(r"Business|Store|Salon|Contractor|Restaurant|Service|Repair|Dentist|Organization", " ".join(p.types)) for p in pages.values()): out.append(("SITE", "No business details for Google (JSON-LD) on any page"))
    print("\nWHAT'S WRONG"); order = "HIDDEN SITE BROKEN UNFINISHED CONTACT TITLE SAME HEADLINE THIN ALONE DESCRIPTION PHOTOS".split()
    for a, b in sorted(out, key=lambda x: order.index(x[0].split()[0])): print("  %-12s %s" % (a, b))
    if not out: print("  Nothing broken. The work is in which pages exist, not in fixing these.")
main()
