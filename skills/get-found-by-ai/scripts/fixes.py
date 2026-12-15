"""Writes the fix files. Uses only facts seen on the site or given by the owner. Anything else is a [bracket]."""
import csv, html, io, json, os, re
from collections import OrderedDict
from urllib.parse import urlsplit
from checks import SEARCH, TRAINING, FILLER, short, sentences, name_key
from crawl import Robots

E = html.escape


def join(items):
    items = list(items)
    return items[0] if len(items) == 1 else ", ".join(items[:-1]) + " and " + items[-1] if items else ""


def lower1(s):
    return s if re.match(r"[A-Z]{2}", s) else s[:1].lower() + s[1:]


def fix_robots(site):
    """Opens the door to search bots. Leaves training bots and every private folder exactly as they were."""
    old = site.robots
    names = [b for b, _, _, _ in SEARCH]
    low = {n.lower() for n in names}
    out, train_keep = [], []
    star_rules = old.rules_for("*")[0]
    star_shut = any(k == "disallow" and v in ("/", "/*") for k, v, _ in star_rules)
    if star_shut:
        # bots that were only shut out by the catch-all stay shut out, if they are training bots
        train_keep = [b for b, _, _, _ in TRAINING if old.rules_for(b)[1]]
    for agents, rules in old.groups:
        keep = [a for a in agents if a not in low]
        if not keep:
            continue
        case = {a.lower(): a for a in re.findall(r"(?im)^\s*user-agent\s*:\s*([^\s#]+)", old.text)}
        out += ["User-agent: " + case.get(a, a) for a in keep]
        for k, v, _ in rules:
            if "*" in keep and k == "disallow" and v in ("/", "/*"):
                continue
            out.append("%s: %s" % (k.capitalize(), v))
        if "*" in keep and star_shut and not [1 for k, v, _ in rules if not (k == "disallow" and v in ("/", "/*"))]:
            out.append("Disallow:")
        out.append("")
    private = [v for k, v, _ in star_rules if k == "disallow" and v not in ("", "/", "/*")]
    if train_keep:
        out += ["# Training bots. Still blocked, the same as before."] + ["User-agent: " + b for b in train_keep] + ["Disallow: /", ""]
    out += ["# Search bots. These help people find you when they ask an AI or a search engine."] + ["User-agent: " + n for n in names]
    out += ["Disallow: " + v for v in private] or []
    out += ["Allow: /", ""]
    maps = old.sitemaps or [site.base + (urlsplit(site.sitemap_files[0]).path if site.sitemap_files else "/sitemap.xml")]
    out += ["Sitemap: " + m for m in maps]
    text = "\n".join(out) + "\n"
    new = Robots(text)
    assert all(new.verdict(n, "/")[0] for n in names), "robots fix did not open the door"
    assert all(new.verdict(b, "/")[0] == old.verdict(b, "/")[0] for b, _, _, _ in TRAINING), "robots fix changed a training choice"
    return text


class Fixer:
    def __init__(self, chk):
        self.c, self.s, f = chk, chk.s, chk.facts
        self.files = OrderedDict()
        self.by_check = {}
        self.name = chk.name or "[business name]"
        self.place = ("%s, %s" % (chk.city, chk.state) if chk.state else chk.city) or ("[online, or the area you cover]" if chk.online else "[city, state]")
        self.who = f.get("who") or "[who it is for, like homeowners]"
        ph = [v[0] for v in chk.phones.values()]
        self.phone = f.get("phone") or ("[pick one phone: %s]" % " or ".join(ph[:3]) if len(ph) > 1 else ph[0] if ph else "[phone]")
        st = [v[0] for v in chk.streets.values()]
        self.street = f.get("street") or ("[pick one address: %s]" % " or ".join(st[:3]) if len(st) > 1 else st[0] if st else "[street address, or leave out if you travel to customers]")
        self.zip = chk.zip or "[zip]"
        self.services = chk.services or ["[service 1]", "[service 2]"]

    def add(self, n, name, text):
        self.files[name] = text.strip("\n") + "\n"
        self.by_check.setdefault(n, name)

    def build(self):
        out = self.c.out
        bad = lambda n: out[n]["status"] == "fail"
        if bad(1):
            self.add(1, "robots.txt", fix_robots(self.s))
        if self.c.pages:
            if bad(2):
                self.hidden()
            if bad(3):
                self.sitemap()
            if bad(4) or bad(6):
                self.first_lines()
                for n in (4, 6):
                    if bad(n):
                        self.by_check[n] = "first-lines.txt"
            if bad(5):
                self.titles()
            if bad(7):
                self.prices()
            if bad(8):
                self.service_pages()
            if bad(9):
                self.faq()
            if bad(10):
                self.reviews()
            if bad(11):
                self.schema()
            if bad(12):
                self.contact()
            if bad(13):
                self.about()
            if bad(14):
                self.dates()
            if bad(15):
                self.javascript()
            self.ai_test()
        self.start_here()
        return self.files

    def hidden(self):
        rows = [(p, self.c.hidden(p)) for p in self.c.pages if self.c.hidden(p) and p.kind != "utility"]
        t = ["TAGS TO REMOVE", "", "Each page below is telling search engines to stay away. Take the tag out, or untick", "\"hide from search engines\" in that page's settings.", ""]
        for p, (kind, what) in rows:
            t += ["Page: " + p.url, "Find: " + what, "If you hid this page on purpose, leave it and cross it off.", ""]
        self.add(2, "tags-to-remove.txt", "\n".join(t))

    def sitemap(self):
        pages = [p for p in self.c.pages if p.kind != "utility" and not (self.c.hidden(p) and not self.c.hidden(p)[0] == "nosnippet")]
        read = {p.url.rstrip("/") for p in self.c.pages}
        dead = {u.rstrip("/") for u, _ in self.s.sitemap_dead}
        urls = [p.url for p in pages] + [u for u in self.s.sitemap_urls if u.rstrip("/") not in read | dead and self.s.left]
        x = ['<?xml version="1.0" encoding="UTF-8"?>', '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">']
        x += ["  <url><loc>%s</loc></url>" % E(u) for u in urls] + ["</urlset>"]
        self.add(3, "sitemap.xml", "\n".join(x))

    def first_lines(self):
        s = join([lower1(x) for x in self.services[:4]])
        top = self.services[0]
        t = ["FIRST LINES FOR YOUR HOMEPAGE", "", "Your page opens with this now:", "  " + short(self.c.first_line(), 180), "",
             "Pick one. Put it at the very top, as normal text and not inside a picture.", "",
             "1. Plain", "  Headline: %s in %s" % (join([self.services[0]] + [lower1(x) for x in self.services[1:2]]), self.place),
             "  First line: %s does %s for %s in %s." % (self.name, s, self.who, self.place), "",
             "2. With a price", "  Headline: %s in %s, from [lowest price]" % (top, self.place),
             "  First line: %s from [lowest price] for %s in %s. Call or text %s." % (top, self.who, self.place, self.phone), "",
             "3. With a person", "  Headline: %s by %s in %s" % (top, (self.owner() or "[your first name]"), self.place),
             "  First line: I'm %s. I do %s for %s in %s, and [one true thing that is different about you]." % (self.owner() or "[your first name]", s, self.who, self.place), "",
             "Also add this to the bottom of every page:", "  %s. Serving %s and [nearby towns you really go to]." % (self.name, self.place)]
        self.add(4, "first-lines.txt", "\n".join(t))

    def owner(self):
        if self.c.facts.get("owner"):
            return self.c.facts["owner"]
        for p in self.c.pages:
            if p.kind == "about":
                hit = self.c.person(p)
                if hit:
                    return hit[0]
        return ""

    def title_for(self, p):
        svc = next((s for s in self.services if self.c.covers(p, s)), None)
        if p.kind == "home":
            return "%s in %s | %s" % (self.services[0], self.place, self.name)
        if p.kind == "service" and svc:
            return "%s in %s | %s" % (svc, self.place, self.name)
        base = {"about": "About " + (self.owner() or "[owner name]"), "contact": "Contact and Hours", "pricing": "Prices", "faq": "Questions and Answers", "services": "%s, and more" % join([self.services[0]] + [lower1(x) for x in self.services[1:2]]), "reviews": "Customer Reviews"}.get(p.kind) or p.h1 or "[what this page is about]"
        return "%s | %s" % (base, self.name)

    def desc_for(self, p):
        body = next((b.text for b in p.blocks if b.tag == "p" and b.region == "main" and len(b.text.split()) > 6), "")
        price = self.c.prices(p)
        if p.kind == "home":
            return "%s in %s for %s. %sCall %s." % (join([self.services[0]] + [lower1(x) for x in self.services[1:3]]), self.place, self.who, "From %s. " % price[0][0] if price else "Prices from [lowest price]. ", self.phone)
        first = sentences(body)[0] if body else "[One plain sentence about this page.]"
        if p.kind == "service":
            return "%s %s, %s." % (short(first, 120), self.name, self.place)
        return first if len(first) <= 155 else short(first, 155)

    def titles(self):
        pages = [p for p in self.c.pages if p.kind != "utility"]
        tcount, dcount = {}, {}
        for p in pages:
            tcount[p.title.lower()] = tcount.get(p.title.lower(), 0) + 1
            dcount[p.description.lower()] = dcount.get(p.description.lower(), 0) + 1
        t = ["<!-- TITLES AND DESCRIPTIONS", "     Only pages that need a change are here.", "     Using a website builder? Copy just the words into that page's \"SEO title\" and \"description\" boxes. -->", ""]
        for p in pages:
            weak = re.fullmatch(r"(home|home ?page|untitled.*|welcome|index|services|about( us)?|contact( us)?)", p.title.strip(), re.I)
            bt = not p.title or tcount[p.title.lower()] > 1 or weak
            bd = not p.description or dcount[p.description.lower()] > 1
            if not (bt or bd):
                continue
            t.append("<!-- Page: %s   Title now: %s -->" % (p.path, (p.title or "none").replace("--", "-")))
            if bt:
                t.append("<title>%s</title>" % E(self.title_for(p), quote=False))
            if bd or p.kind == "home":
                t.append('<meta name="description" content="%s">' % E(self.desc_for(p)))
            t.append("")
        self.add(5, "titles-and-descriptions.html", "\n".join(t))

    def prices(self):
        rows = "\n".join("  <tr><td>%s</td><td>From [price]</td><td>[what that covers, and how long it takes]</td></tr>" % E(s) for s in self.services)
        self.add(7, "prices.html", """<!-- PRICES. Paste on your prices page or homepage. Use your real numbers.
     Can't give one price? Give your lowest price, or the range most people pay. -->
<h2>%s prices</h2>
<table>
  <tr><th>Service</th><th>Price</th><th>What you get</th></tr>
%s
</table>
<p>What changes the price: [size, condition, distance]. [When you tell people the full price.]</p>
<p>Prices last updated [month year].</p>""" % (E(self.name), rows))

    def service_pages(self):
        t = ["ONE PAGE FOR EACH SERVICE", "", "Make a new page for each one below. Fill the [blanks] with true things only.", "Don't copy one page and swap the name. Each page needs its own details.", ""]
        for s in self.c.no_page or self.services:
            slug = re.sub(r"[^a-z0-9]+", "-", s.lower()).strip("-")
            t += ["=" * 60, "Page address:  /%s" % slug, "Title:         %s in %s | %s" % (s, self.place, self.name), "Headline:      %s in %s" % (s, self.place), "",
                  "First line:", "  %s does %s in %s from [price]. Most jobs take [time]." % (self.name, lower1(s), self.place), "",
                  "What you get:", "  1. [first thing you do when you arrive]", "  2. [the main job, and what you use]", "  3. [how you finish and what you check]", "",
                  "Good fit if: [the problem people have when they call]", "Not a fit if: [jobs you turn down]", "",
                  "Question: How much is %s?" % lower1(s), "Answer:   %s starts at [price] for [normal size]. [What makes it more.]" % s, "",
                  "One real job: [town], [what was wrong], [what you did], [how it turned out]. Add a photo you took.", "", "Link to this page from your homepage and your services list.", ""]
        self.add(8, "service-pages.txt", "\n".join(t))

    def faq(self):
        items, seen = [], set()
        for p, q, a in getattr(self.c, "qs", []):
            if q.lower() in seen:
                continue
            seen.add(q.lower())
            good = [x for x in sentences(a) if not FILLER.match(x) and not re.match(r"^(every|each)\b.*\b(different|unique)", x, re.I)]
            if good:
                note = "" if good[0] == sentences(a)[0] else "Your own words, with the slow start cut."
                items.append((q, " ".join(good), note))
            else:
                items.append((q, self.answer(q), "Your page says now: " + short(a, 90)))
        for q in ["How much is %s?" % lower1(self.services[0]), "What areas do you cover?", "How soon can you come?", "What if I am not happy with the work?"]:
            if len(items) >= 7:
                break
            if not any(len(set(re.findall(r"\w{4,}", q.lower())) & set(re.findall(r"\w{4,}", x[0].lower()))) >= 2 or (q.startswith("How much") and x[0].lower().startswith("how much")) for x in items):
                items.append((q, self.answer(q), "New. Keep it only if people really ask you this."))
        t = ["<!-- QUESTIONS AND ANSWERS. Paste on your questions page. The answer goes in the first sentence. -->", "<h2>Questions people ask</h2>"]
        for q, a, note in items:
            if note:
                t.append("<!-- %s -->" % note.replace("--", "-"))
            t += ["<h3>%s</h3>" % E(q, quote=False), "<p>%s</p>" % E(a, quote=False)]
        self.add(9, "questions.html", "\n".join(t))

    def answer(self, q):
        l = q.lower()
        if l.startswith("how much") or "cost" in l or "price" in l:
            return "It starts at [price] for [normal size], and most people pay between [low] and [high]. [What makes it more.]"
        if "area" in l or "where" in l:
            return "We cover %s and [nearby towns you really go to]." % self.place
        if l.startswith("how long"):
            return "Most jobs take [time]. [What makes it longer.]"
        if l.startswith("how soon") or l.startswith("when"):
            return "Usually within [number] days. [How to get a faster spot.]"
        if "not happy" in l:
            return "[What you really do about it, in one sentence.] [How long they have to tell you.]"
        if re.match(r"(do|does|can|is|are|will|did)\b", l):
            return "[Yes or No.] [One sentence of detail.]"
        return "[The answer, in one sentence.] [One more sentence if it helps.]"

    def reviews(self):
        self.add(10, "reviews.html", """<!-- REVIEWS IN TEXT. Copy real ones word for word, with the customer's okay.
     Never write one yourself. Never change the words. Keep your review widget too if you like it. -->
<h2>What customers say about %s</h2>
<blockquote>
  <p>"[Paste a real review that names the job, like the driveway or the fence]"</p>
  <footer>[First name and last initial], [town], [month year]</footer>
</blockquote>
<blockquote>
  <p>"[Paste a real review that names how it turned out]"</p>
  <footer>[First name and last initial], [town], [month year]</footer>
</blockquote>
<blockquote>
  <p>"[Paste a real review that names you or your crew]"</p>
  <footer>[First name and last initial], [town], [month year]</footer>
</blockquote>
<p><a href="[link to your full review page]">Read all our reviews</a></p>""" % E(self.name))

    def schema(self):
        c = self.c
        data = OrderedDict([("@context", "https://schema.org"), ("@type", c.facts.get("type") or ("Organization" if c.online else "LocalBusiness")), ("name", self.name), ("url", self.s.base + "/"), ("telephone", self.phone)])
        data["description"] = "%s for %s in %s." % (join([self.services[0]] + [lower1(x) for x in self.services[1:4]]), self.who, self.place)
        if not c.online:
            data["address"] = OrderedDict([("@type", "PostalAddress"), ("streetAddress", self.street), ("addressLocality", c.city or "[city]"), ("addressRegion", c.state or "[state]"), ("postalCode", self.zip)])
            data["areaServed"] = [self.place, "[another town you really serve]"]
            data["openingHours"] = c.facts.get("hours") or "[hours, written like Mo-Sa 08:00-18:00]"
        if c.email:
            data["email"] = c.email
        data["sameAs"] = c.social[:6] or ["[link to your Google, Facebook or Instagram page]"]
        txt = json.dumps(data, indent=2, ensure_ascii=False).replace("</", "<\\/")
        self.add(11, "schema.html", """<!-- BUSINESS LABEL (schema). Goes in the head of your homepage, or the "custom code" box.
     Take out any old LocalBusiness label first. Fill every [blank] or delete that line.
     Everything here must also be readable on the page itself. Don't add star ratings. -->
<script type="application/ld+json">
%s
</script>""" % txt)

    def contact(self):
        pages = OrderedDict((v[0], list(dict.fromkeys(v[1]))) for v in self.c.phones.values())
        t = ["<!-- ONE NAME, ONE ADDRESS, ONE PHONE. Use this same block at the bottom of every page."]
        if len(pages) > 1:
            t.append("     Where each number is now:")
            t += ["       %s  on  %s" % (k, ", ".join(v)) for k, v in pages.items()]
        t += ["     Then make your business listings match it, letter for letter. -->", "<address>", "  <strong>%s</strong><br>" % E(self.name), "  %s<br>" % E(self.street), "  %s %s<br>" % (E(self.place), E(self.zip))]
        d = re.sub(r"\D", "", self.phone)
        t += ['  <a href="tel:%s">%s</a><br>' % (d if "[" not in self.phone else "[same number, digits only]", E(self.phone)), "  [hours, like Monday to Saturday, 8am to 6pm]", "</address>"]
        self.add(12, "contact-block.html", "\n".join(t))

    def about(self):
        self.add(13, "about-page.txt", """ABOUT PAGE

Title:     About %s | %s
Headline:  I'm %s. I run %s.

  I started %s in [year] because [the real reason, in one sentence].
  Before that I [job or training], for [number] years.

  When you book, [who answers the phone] and [who turns up at your door].
  I don't [a job you turn down or a thing you won't do].

  We work in %s and [nearby towns you really go to].
  License or insurance: [number or company, or delete this line]

Photo: one real photo of you at work. No stock photos.
""" % ((self.owner() or "[your name]"), self.name, self.owner() or "[your name]", self.name, self.name, self.place))

    def dates(self):
        t = ["OLD DATES TO FIX", "", self.c.out[14]["proof"], "", "1. Copyright line. Change the year, or ask whoever built the site to make it update itself.",
             "2. Old offers. Take the page down or put a current offer on it. If you take it down, send its address to your main page.",
             "3. On price and service pages add: Last updated [month year]. Change it only when you really change the page."]
        self.add(14, "old-dates.txt", "\n".join(t))

    def javascript(self):
        self.add(15, "words-without-javascript.txt", "WORDS MISSING WITHOUT JAVASCRIPT\n\n%s\n\nSend this to whoever looks after your website:\n\n  Some of our pages come back empty when JavaScript is off. Please make the main\n  text part of the page the server sends (server rendering or a static page).\n  To check it: open the page, choose View Page Source, and search for a sentence\n  you can see on screen. If it isn't in the source, it isn't fixed yet.\n\nNo web person? Put the key facts in a normal text block instead: what it is, the\nprice, the area and the phone." % self.c.out[15]["proof"])

    def ai_test(self):
        svc = lower1(self.services[0]); svc2 = lower1(self.services[min(1, len(self.services) - 1)])
        qs = ["What is %s?" % self.name, "Who does %s in %s?" % (svc, self.place), "Who is a good choice for %s near %s, and why?" % (svc2, self.place), "How much does %s charge?" % self.name,
              "How much does %s cost in %s?" % (svc, self.place), "What do customers say about %s?" % self.name, "What is the phone number and address for %s?" % self.name, "Is %s any good, and what should I know before I hire them?" % self.name]
        b = io.StringIO()
        w = csv.writer(b, lineterminator="\n")
        w.writerow(["Month", "App", "Question", "Named you? (0 or 1)", "Facts right? (0 wrong, 1 part, 2 all)", "Linked to your site? (0 or 1)", "What it got wrong", "Who else it named"])
        for app in ("ChatGPT", "Claude", "Gemini"):
            for q in qs:
                w.writerow(["", app, q, "", "", "", "", ""])
        self.files["ai-test.csv"] = b.getvalue()

    def blanks(self):
        out = OrderedDict()
        for f, t in self.files.items():
            if f in ("START-HERE.txt", "ai-test.csv"):
                continue
            body = re.sub(r"<!--.*?-->", "", t, flags=re.S) if f.endswith(".html") else t
            for m in re.finditer(r"\[([^\[\]\n\"]{3,90})\]", body):
                if m.group(1) in ("blanks", "blank"):
                    continue
                out.setdefault(m.group(1), []).append(f)
        return OrderedDict(sorted(out.items(), key=lambda kv: -len(set(kv[1]))))  # the ones used in most files first

    def start_here(self):
        place = {"robots.txt": "Replace the file at yoursite.com/robots.txt. Many website builders have a box for it under SEO settings.",
                 "sitemap.xml": "Upload to yoursite.com/sitemap.xml. If your website builder makes its own, turn on the missing pages there instead.",
                 "tags-to-remove.txt": "Follow it page by page.", "first-lines.txt": "Top of your homepage.", "titles-and-descriptions.html": "Each page's SEO title and description boxes.",
                 "prices.html": "Your prices page or homepage.", "service-pages.txt": "One new page each.", "questions.html": "Your questions page.", "reviews.html": "Your homepage.",
                 "schema.html": "The head of your homepage. Last of all, once the words on the page are right.", "contact-block.html": "The bottom of every page.", "about-page.txt": "Your about page.",
                 "old-dates.txt": "Follow it line by line.", "words-without-javascript.txt": "Send it to your web person.", "ai-test.csv": "Opens in any spreadsheet. Fill it in today, then once a month."}
        t = ["START HERE", "", "Save a copy of what you have now before you change anything.", "Do them in this order:", ""]
        order = [f for f in ("robots.txt", "tags-to-remove.txt", "words-without-javascript.txt", "first-lines.txt", "contact-block.html", "service-pages.txt", "prices.html", "questions.html", "titles-and-descriptions.html", "reviews.html", "about-page.txt", "old-dates.txt", "sitemap.xml", "schema.html", "ai-test.csv") if f in self.files]
        t += ["%2d. %-30s %s" % (i, f, place[f]) for i, f in enumerate(order, 1)]
        bl = self.blanks()
        if bl:
            row = lambda kv: "  [ ] %s   (%s)" % (kv[0], ", ".join(dict.fromkeys(kv[1])))
            many = [row(x) for x in bl.items() if len(set(x[1])) > 1]
            t += ["", "FACTS ONLY YOU KNOW", "These are still in [brackets]. Don't publish a page with a bracket in it."]
            t += (["", "Get these first. Each one goes in more than one file:"] + many if many else []) + ["", "Then these:"] + [row(x) for x in bl.items() if len(set(x[1])) == 1]
        t += ["", "WHAT THIS CAN'T DO", "These fixes make your site easier to find, read and trust. Nobody can promise that an AI", "will name you, or where you will show up.", "", "There is no llms.txt here on purpose. Google says its Search does not use that file."]
        self.files["START-HERE.txt"] = "\n".join(t) + "\n"
        self.files.move_to_end("START-HERE.txt", last=False)
