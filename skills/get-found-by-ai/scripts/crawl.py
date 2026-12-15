"""Reads a website politely: robots.txt, sitemap, then up to 25 pages. Standard library only."""
import gzip, re, time, html
import urllib.request, urllib.error
from collections import Counter
from html.parser import HTMLParser
from urllib.parse import urljoin, urlsplit, urlunsplit, unquote

UA = "GetFoundByAI-SiteCheck/1.0 (small site self-check)"
MAX_BYTES = 3_000_000
VOID = set("area base br col embed hr img input link meta source track wbr".split())
BLOCK = set("address article aside blockquote body button caption dd details dialog div dl dt fieldset figcaption figure footer form h1 h2 h3 h4 h5 h6 header hr li main nav ol option p pre section summary table tbody td tfoot th thead title tr ul".split())
SKIP = {"script", "style", "noscript", "template", "svg", "iframe", "select"}


class Reply:
    def __init__(self, url, status, headers, body, error=""):
        self.url, self.status, self.headers, self.error = url, status, headers, error
        self.raw = body
        ctype = headers.get("content-type", "") if headers else ""
        m = re.search(r"charset=([\w-]+)", ctype) or re.search(r"charset=[\"']?([\w-]+)", body[:2000].decode("latin-1"))
        try:
            self.text = body.decode(m.group(1) if m else "utf-8", "replace")
        except LookupError:
            self.text = body.decode("utf-8", "replace")
        self.ctype = ctype.lower()


def get(url, timeout=15):
    req = urllib.request.Request(url, headers={"User-Agent": UA, "Accept": "text/html,application/xml,text/plain,*/*;q=0.5"})
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r:
            body = r.read(MAX_BYTES)
            return Reply(r.geturl(), r.status, {k.lower(): v for k, v in r.headers.items()}, body)
    except urllib.error.HTTPError as e:
        return Reply(url, e.code, {k.lower(): v for k, v in e.headers.items()}, e.read(20000) if e.fp else b"")
    except Exception as e:  # no connection, bad certificate, timeout
        return Reply(url, 0, {}, b"", str(getattr(e, "reason", e)))


# ---------- robots.txt (longest matching rule wins, allow wins a tie) ----------
class Robots:
    def __init__(self, text=""):
        self.text, self.groups, self.sitemaps = text, [], []
        agents, rules, seen_rule = [], [], False
        for n, line in enumerate(text.splitlines(), 1):
            line = line.split("#", 1)[0].strip().lstrip("\ufeff")
            if ":" not in line:
                continue
            key, val = (x.strip() for x in line.split(":", 1))
            key = key.lower()
            if key == "sitemap":
                self.sitemaps.append(val)
            elif key == "user-agent":
                if seen_rule:
                    self.groups.append((agents, rules))
                    agents, rules, seen_rule = [], [], False
                agents.append(val.lower())
            elif key in ("allow", "disallow", "crawl-delay"):
                seen_rule = True
                rules.append((key, val, n))
        if agents:
            self.groups.append((agents, rules))

    def rules_for(self, bot):
        """Returns (rules, came_from_star)."""
        bot = bot.lower()
        own = [r for a, rs in self.groups if bot in a for r in rs]
        if any(bot in a for a, _ in self.groups):
            return own, False
        return [r for a, rs in self.groups if "*" in a for r in rs], True

    def verdict(self, bot, path="/"):
        """Returns (allowed, line number of the deciding rule or None)."""
        best = None
        for kind, pat, n in self.rules_for(bot)[0]:
            if kind == "crawl-delay" or not pat:
                continue
            rx = re.escape(pat).replace(r"\*", ".*")
            rx = rx[:-2] + "$" if rx.endswith(r"\$") else rx
            if re.match(rx, path):
                score = (len(pat), kind == "allow")
                if best is None or score > best[0]:
                    best = (score, kind, n)
        return (True, None) if best is None else (best[1] == "allow", best[2])

    def delay(self):
        for kind, val, _ in self.rules_for(UA.split("/")[0])[0]:
            if kind == "crawl-delay":
                try:
                    return min(float(val), 10)
                except ValueError:
                    pass
        return 0


# ---------- page reader ----------
class Block:
    __slots__ = ("tag", "text", "region", "marks", "href")

    def __init__(self, tag, text, region, marks):
        self.tag, self.text, self.region, self.marks = tag, text, region, marks


class PageParser(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.stack, self.buf, self.blocks = [], [], []
        self.title = None
        self.in_title = False
        self.metas, self.links, self.jsonld, self.images, self.frames, self.scripts, self.times = [], [], [], [], [], [], []
        self.canonical, self.microdata, self.empty_widgets = "", [], []
        self.ld = None
        self.noscript = ""

    def _hidden(self):
        return any(s[1] for s in self.stack)

    def _flush(self):
        text = re.sub(r"\s+", " ", "".join(self.buf)).strip()
        self.buf = []
        if not text or self._hidden():
            return
        tags = [s[0] for s in self.stack]
        tag = next((t for t in reversed(tags) if t in BLOCK), "body")
        for strong in ("blockquote", "summary"):
            if strong in tags:
                tag = strong
        region = next((t for t in reversed(tags) if t in ("nav", "footer", "header")), "main")
        if "nav" in tags:
            region = "nav"
        self.blocks.append(Block(tag, text, region, " ".join(s[2] for s in self.stack if s[2]).lower()))

    def handle_starttag(self, tag, attrs):
        a = {k: (v or "") for k, v in attrs}
        if tag in BLOCK:
            self._flush()
            if self.stack and self.stack[-1][0] in ("p", "li", "dt", "dd", "option") and (tag == self.stack[-1][0] or (self.stack[-1][0] == "p") or {tag, self.stack[-1][0]} <= {"dt", "dd"}):
                self.stack.pop()
        if tag == "br":
            self.buf.append(" ")
        if tag == "title" and self.title is None and "svg" not in [s[0] for s in self.stack]:
            self.in_title, self.title = True, ""
        if tag == "meta":
            self.metas.append(((a.get("name") or a.get("property") or a.get("http-equiv") or "").lower(), a.get("content", "")))
        if tag == "link" and "canonical" in a.get("rel", "").lower():
            self.canonical = a.get("href", "")
        if tag == "a" and a.get("href"):
            self.links.append(a["href"].strip())
        if tag == "img":
            self.images.append((a.get("src", ""), a.get("alt", "")))
        if tag == "iframe":
            self.frames.append(a.get("src", ""))
        if tag == "time":
            self.times.append(a.get("datetime", ""))
        if a.get("itemtype"):
            self.microdata.append(a["itemtype"])
        if tag == "script":
            self.scripts.append(a.get("src", ""))
            if "ld+json" in a.get("type", "").lower():
                self.ld = ""
        marks = (a.get("class", "") + " " + a.get("id", "")).strip()
        if marks and re.search(r"review|testimonial", marks, re.I):
            self.empty_widgets.append(marks)
        if tag not in VOID:
            style = a.get("style", "").replace(" ", "").lower()
            self.stack.append((tag, tag in SKIP or "hidden" in a or "display:none" in style, marks))

    def handle_startendtag(self, tag, attrs):
        self.handle_starttag(tag, attrs)
        if tag not in VOID:
            self.handle_endtag(tag)

    def handle_endtag(self, tag):
        if tag == "title":
            self.in_title = False
        if tag == "script" and self.ld is not None:
            self.jsonld.append(self.ld)
            self.ld = None
        if tag in BLOCK:
            self._flush()
        for i in range(len(self.stack) - 1, -1, -1):
            if self.stack[i][0] == tag:
                del self.stack[i:]
                break

    def handle_data(self, data):
        if self.ld is not None:
            self.ld += data
        elif self.in_title:
            self.title += data
        elif self.stack and self.stack[-1][0] == "noscript":
            self.noscript += data
        elif not self._hidden():
            self.buf.append(data)

    def close(self):
        super().close()
        self._flush()


class Page:
    def __init__(self, url, reply):
        self.url, self.status, self.headers, self.html = url, reply.status, reply.headers, reply.text
        p = PageParser()
        p.feed(reply.text)
        p.close()
        self.p = p
        self.blocks = p.blocks
        self.title = re.sub(r"\s+", " ", html.unescape(p.title or "")).strip()
        self.description = next((c.strip() for n, c in p.metas if n == "description"), "")
        self.text = "\n".join(b.text for b in p.blocks)
        self.words = len(re.findall(r"\w+", self.text))
        self.path = urlsplit(url).path or "/"
        self.h1 = next((b.text for b in p.blocks if b.tag == "h1"), "")
        self.kind = "other"


def clean(url):
    s = urlsplit(url)
    path = re.sub(r"/(index|default)\.(html?|php)$", "/", s.path or "/")
    return urlunsplit((s.scheme.lower(), s.netloc.lower(), path, s.query, ""))


def host(url):
    h = urlsplit(url).netloc.lower()
    return h[4:] if h.startswith("www.") else h


SKIP_EXT = re.compile(r"\.(jpe?g|png|gif|webp|svg|ico|pdf|zip|mp4|mov|mp3|css|js|json|xml|docx?|xlsx?|woff2?)$", re.I)
WANT = [(r"about|our-story|team|meet", 1), (r"contact", 1), (r"service|what-we-do", 1), (r"pric|rates|cost|menu", 1), (r"faq|question", 1), (r"review|testimonial", 2), (r"blog|news|tag|category|author|page/\d", 8), (r"privacy|terms|cookie|login|cart|checkout|account", 9)]


def rank(url):
    path = urlsplit(url).path.lower()
    return next((r for rx, r in WANT if re.search(rx, path)), 3) + path.count("/") * 0.1


class Site:
    def __init__(self, url, limit=25, delay=1.0, owner=False, log=lambda s: None):
        if not re.match(r"https?://", url, re.I):
            url = "https://" + url
        self.limit, self.owner, self.log = min(limit, 25), owner, log
        self.pages, self.broken, self.skipped, self.notes = [], [], [], []
        self.left = 0
        self.sitemap_urls, self.sitemap_files, self.sitemap_dead, self.sitemap_foreign = [], [], [], []
        first = get(url)
        self.home_reply = first
        self.home_url = clean(first.url)
        self.base = "%s://%s" % (urlsplit(self.home_url)[:2])
        r = get(self.base + "/robots.txt")
        self.robots_status = r.status
        looks_html = "<html" in r.text[:500].lower()
        self.robots_html = r.status == 200 and looks_html
        self.robots = Robots(r.text if r.status == 200 and not looks_html else "")
        self.delay = max(delay, self.robots.delay())
        self._sitemaps()
        self._crawl()

    def _sitemaps(self):
        tries = self.robots.sitemaps or [self.base + p for p in ("/sitemap.xml", "/sitemap_index.xml", "/wp-sitemap.xml")]
        todo, seen = [urljoin(self.base, t) for t in tries[:5]], set()
        while todo and len(seen) < 8:
            u = todo.pop(0)
            if u in seen:
                continue
            seen.add(u)
            r = get(u)
            body = r.raw
            if body[:2] == b"\x1f\x8b":
                try:
                    body = gzip.decompress(body)
                except OSError:
                    continue
            text = body.decode("utf-8", "replace")
            if r.status != 200 or not re.search(r"<(urlset|sitemapindex)", text):
                continue
            self.sitemap_files.append(u)
            locs = [html.unescape(x.strip()) for x in re.findall(r"<loc>\s*(?:<!\[CDATA\[)?(.*?)(?:\]\]>)?\s*</loc>", text, re.S)]
            if "<sitemapindex" in text:
                todo += locs[:6]
                continue
            for loc in locs:
                (self.sitemap_urls if host(loc) == host(self.base) else self.sitemap_foreign).append(clean(loc))
        self.sitemap_urls = list(dict.fromkeys(self.sitemap_urls))

    def _crawl(self):
        if self.home_reply.status != 200:
            return
        queue, seen, linked = [self.home_url], set(), set()
        queue += self.sitemap_urls[:200]
        first = True
        while queue and len(seen) < self.limit:
            if not first:
                queue.sort(key=rank)
            u = queue.pop(0)
            key = u.rstrip("/").replace("://www.", "://")
            if key in seen:
                continue
            path = urlsplit(u).path or "/"
            if not self.owner and not self.robots.verdict(UA.split("/")[0], path)[0]:
                if u not in self.skipped:
                    self.skipped.append(u)
                continue
            seen.add(key)
            if first:
                r = self.home_reply
            else:
                time.sleep(self.delay)
                r = get(u)
            first = False
            self.log("  read %s (%s)" % (path, r.status or "no answer"))
            if r.status != 200:
                (self.sitemap_dead if u in self.sitemap_urls else self.broken).append((u, r.status))
                continue
            final = clean(r.url)
            fkey = final.rstrip("/").replace("://www.", "://")
            if host(final) != host(self.base) or (fkey != key and fkey in seen):
                continue
            seen.add(fkey)
            if "html" not in r.ctype and "<html" not in r.text[:1000].lower():
                continue
            pg = Page(final, r)
            self.pages.append(pg)
            for href in pg.p.links:
                if re.match(r"(mailto|tel|javascript|data|sms|#)", href, re.I):
                    continue
                try:
                    v = clean(urljoin(final, href))
                except ValueError:
                    continue
                if v.startswith("http") and host(v) == host(self.base) and not SKIP_EXT.search(urlsplit(v).path) and "/cdn-cgi/" not in v and v not in linked:
                    linked.add(v)
                    queue.append(v)
        self.left = len({q.rstrip("/") for q in queue} - {p.url.rstrip("/") for p in self.pages})
