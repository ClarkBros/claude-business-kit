"""The 15 checks. Each returns pass, fail or unknown, plus the proof line it saw."""
import datetime, json, re
from collections import Counter, OrderedDict
from urllib.parse import urlsplit

YEAR = datetime.date.today().year
MONTH = datetime.date.today().month

# (robots name, owner, job, what its owner's page says blocking does)
SEARCH = [
    ("OAI-SearchBot", "ChatGPT", "search", "Blocked sites are left out of ChatGPT search answers."),
    ("Claude-SearchBot", "Claude", "search", "Blocking it can make you harder to find in Claude's search results."),
    ("Claude-User", "Claude", "visit", "Blocking it stops Claude opening your page when someone asks about you."),
    ("Googlebot", "Google", "search", "Google's AI answers only use pages that are in Google Search."),
    ("Bingbot", "Bing", "search", "Bing's search bot."),
]
TRAINING = [
    ("GPTBot", "ChatGPT", "training", "Training only. Blocking it does not take you out of ChatGPT search."),
    ("ClaudeBot", "Claude", "training", "Training only. Search has its own bot."),
]
NOTED = [("PerplexityBot", "Perplexity", "not confirmed", "We could not confirm what blocking this one does.")]

NAMES = OrderedDict([
    (1, "AI search bots can get in"), (2, "No page is hidden by accident"), (3, "Your sitemap lists the pages that matter"),
    (4, "The first line says what, who and where"), (5, "Every page has its own title and description"),
    (6, "Your city or service area is in plain text"), (7, "Prices are in text"), (8, "Each service has its own page"),
    (9, "Customer questions get a straight answer"), (10, "Reviews are in text on your site"),
    (11, "Your business label (schema) matches the page"), (12, "Name, address and phone match everywhere"),
    (13, "The about page shows a real person"), (14, "Dates are current"), (15, "Your words show up without JavaScript")])
GROUPS = [("Can they get in?", (1, 2, 3, 15)), ("Can they tell what you do?", (4, 5, 6, 7, 8, 9)), ("Can they trust it?", (10, 11, 12, 13, 14))]
PRIORITY = [1, 2, 15, 4, 12, 11, 8, 7, 3, 6, 9, 5, 10, 13, 14]
WHY = {
    1: "If the search bot can't open your site, nothing else here counts.",
    2: "A noindex tag tells search engines to leave the page out.",
    3: "A sitemap is the list of pages you hand to search engines.",
    4: "A reader, or an AI, should know what you do from the first line alone.",
    5: "The title is the name on the folder. Two folders with one name get mixed up.",
    6: "Nobody can match you to a town you never name.",
    7: "\"How much is it\" is one of the first things people ask.",
    8: "One page about one job is easier to match to one question.",
    9: "Put the answer first and it can be quoted as it stands.",
    10: "A review box loaded from another company may not be in your page's text at all.",
    11: "Schema is a hidden label with your facts on it. A wrong label is worse than none.",
    12: "Two phone numbers means a reader has to guess.",
    13: "A named person is a fact someone can check.",
    14: "Old dates make true facts look out of date.",
    15: "Not every reader runs JavaScript. Plain text is there for all of them."}

STATES = dict(zip("AL AK AZ AR CA CO CT DE FL GA HI ID IL IN IA KS KY LA ME MD MA MI MN MS MO MT NE NV NH NJ NM NY NC ND OH OK OR PA RI SC SD TN TX UT VT VA WA WV WI WY DC".split(),
    "Alabama,Alaska,Arizona,Arkansas,California,Colorado,Connecticut,Delaware,Florida,Georgia,Hawaii,Idaho,Illinois,Indiana,Iowa,Kansas,Kentucky,Louisiana,Maine,Maryland,Massachusetts,Michigan,Minnesota,Mississippi,Missouri,Montana,Nebraska,Nevada,New Hampshire,New Jersey,New Mexico,New York,North Carolina,North Dakota,Ohio,Oklahoma,Oregon,Pennsylvania,Rhode Island,South Carolina,South Dakota,Tennessee,Texas,Utah,Vermont,Virginia,Washington,West Virginia,Wisconsin,Wyoming,District of Columbia".split(",")))
CITY = r"((?:St\. |Ft\. )?[A-Z][a-zA-Z'-]+(?: [A-Z][a-zA-Z'-]+){0,3})"
PLACE = re.compile(CITY + r", (%s|%s)\b(?:\s+(\d{5}))?" % ("|".join(STATES), "|".join(STATES.values())))
SUFFIX = "street st avenue ave road rd drive dr lane ln boulevard blvd way court ct place pl highway hwy parkway pkwy suite ste unit circle cir".split()
ABBR = {"street": "st", "avenue": "ave", "road": "rd", "drive": "dr", "lane": "ln", "boulevard": "blvd", "court": "ct", "place": "pl", "highway": "hwy", "parkway": "pkwy", "suite": "ste", "circle": "cir", "north": "n", "south": "s", "east": "e", "west": "w"}
STREET = re.compile(r"\b(\d{1,6} (?:[NSEW]\.? )?(?:[A-Z0-9][\w'.-]*\s){1,4}?(?:Street|St|Avenue|Ave|Road|Rd|Drive|Dr|Lane|Ln|Boulevard|Blvd|Way|Court|Ct|Place|Pl|Highway|Hwy|Parkway|Pkwy|Circle|Cir))\b\.?")
PHONE = re.compile(r"(?<![\d$.-])(?:\+?1[\s.-]?)?\(?([2-9]\d{2})\)?[\s.-]?(\d{3})[\s.-](\d{4})(?!\d)")
INTL = re.compile(r"(?<![\d$])(?:\+\d{1,3}|0)[\d\s().-]{8,15}\d")
ONLINE = re.compile(r"\b(online|nationwide|all 50 states|remote(?:ly)?|worldwide|ship(?:s|ping)? (?:to|across)|anywhere in the)\b", re.I)
MONEY = re.compile(r"(?:[$£€]\s?\d[\d,]*(?:\.\d\d)?|\b\d[\d,]*(?:\.\d\d)?\s?(?:dollars|USD|GBP|EUR))")
NOT_PRICE_BEFORE = re.compile(r"(save|saved|savings of|get|take|up to|insured (?:for|to)|worth|over|earn(?:ed)?|fine[sd]? of|coverage of|raised)\s*(?:an extra |another |up to )?$", re.I)
NOT_PRICE_AFTER = re.compile(r"^\s*(off\b|million|m\b|billion|k in\b|in (?:coverage|insurance|savings|revenue|missed)|discount|gift|coupon|insurance|liability)", re.I)
LB = set("LocalBusiness AnimalShelter ArchiveOrganization AutomotiveBusiness AutoRepair AutoDetailing AutoBodyShop ChildCare Dentist DryCleaningOrLaundry EmergencyService EmploymentAgency EntertainmentBusiness FinancialService AccountingService InsuranceAgency FoodEstablishment Bakery CafeOrCoffeeShop Restaurant GovernmentOffice HealthAndBeautyBusiness BeautySalon DaySpa HairSalon NailSalon HealthClub HomeAndConstructionBusiness Electrician GeneralContractor HVACBusiness HousePainter Locksmith MovingCompany Plumber RoofingContractor LegalService Attorney Notary Library LodgingBusiness Hotel BedAndBreakfast MedicalBusiness MedicalClinic Optician Pharmacy Physician ProfessionalService RealEstateAgent RecyclingCenter SelfStorage ShoppingCenter SportsActivityLocation ExerciseGym Store ClothingStore Florist FurnitureStore GroceryStore HardwareStore JewelryStore PetStore VeterinaryCare TouristInformationCenter TravelAgency".split())
ORG = {"Organization", "Corporation", "OnlineBusiness", "OnlineStore", "EducationalOrganization", "NGO", "NewsMediaOrganization"}
STOP = set("and the for our your with of in a an to at on all from service services more best quality professional company local near expert experts solutions repair work home page residential commercial".split())
AUDIENCE = re.compile(r"\b(homeowners?|families|contractors?|business owners?|small businesses|restaurants?|landlords?|property managers?|renters?|parents|couples|brides|seniors|dog owners?|cat owners?|pet owners?|drivers|athletes|students|founders|creators|freelancers|realtors|dentists|churches|schools|offices|startups|shops|women|men|kids|beginners|homes and businesses)\b", re.I)
FOR_WHO = re.compile(r"\bfor (?!you\b|your\b|a\b|an\b|the best\b|free|more\b|over\b|all\b|less\b|quality|years|life|every need|any\b|\d|decades|sale|hire|it\b|that\b|this\b|us\b|everything)((?:[a-z][\w-]*(?:,)? ){0,4}?[a-z][\w-]*s)\b")
CTA_Q = re.compile(r"^(ready|have (?:a |any |more |other )?questions?|still|need|want|got|looking|interested|questions|not sure|why (?:choose|us)|who we are|what our)\b", re.I)
Q_WORD = re.compile(r"^(how|what|when|where|who|why|which|do|does|did|can|is|are|will|should|could)\b", re.I)
FILLER = re.compile(r"^(great question|good question|that'?s a (?:great|good)|it depends|that depends|this depends|we get (?:asked )?this|thank(?:s| you)|at [A-Z][\w' ]+, we (?:believe|understand|pride|know)|there are many|many (?:people|customers|factors)|every \w+ is (?:different|unique)|as (?:a|an) |we understand|please (?:call|contact)|contact us|call us|(?:simply |just )?(?:give us a call|reach out)|well,|lorem|when it comes to|our team of)", re.I)
REVIEW_HOST = re.compile(r"elfsight|trustindex|birdeye|podium|yotpo|trustpilot|reviewsonmywebsite|embedsocial|sociablekit|grade\.us|nicejob|broadly|widget", re.I)
PERSON = r"([A-Z][a-z]+(?:[ -][A-Z][a-zA-Z'-]+)?)"
WHO = [re.compile(p) for p in (
    r"\b(?:I'm|I’m|I am|[Mm]y name is|[Mm]y name's)\s+" + PERSON,
    r"\b(?:founded|started|owned|run|opened|led)(?: and (?:run|owned|operated|led))? by (?:husband and wife |brothers |sisters )?" + PERSON,
    r"\b" + PERSON + r",? (?:is )?(?:the |our |your )?(?:owner|founder|co-founder|president|head groomer|lead \w+|started|founded|opened)\b",
    r"\b(?:[Oo]wner|[Ff]ounder)[,:]? " + PERSON,
    r"\b[Mm]eet " + PERSON)]
NOT_PERSON = set("The Our Your We You They This That Meet Team Company Business Inc LLC Family Us About Services Owner Founder Staff A An It He She Who Local Since Here People Crew Now Proud Proudly So Also Very".split())
UTILITY = re.compile(r"/(?:library|account|my-account|log-?in|sign-?in|sign-?up|register|members?|dashboard|portal|order-complete)(?:/|$)|thank|cart|checkout|login|log-in|account|search|tag/|/tag|category|author|privacy|terms|cookie|legal|unsubscribe|confirm|404|feed|wp-", re.I)


def short(s, n=150):
    s = re.sub(r"\s+", " ", s or "").strip()
    return s if len(s) <= n else s[: n - 3].rsplit(" ", 1)[0] + "..."


def stems(s):
    out = set()
    for w in re.findall(r"[a-z]+", s.lower()):
        if len(w) > 2 and w not in STOP:
            out.add(re.sub(r"(ing|ers|er|ies|es|s|y|e)$", "", w)[:7] if len(w) > 4 else w)
    return out


def sentences(s):
    return [x.strip() for x in re.split(r"(?<=[.!?])\s+(?=[A-Z0-9\"“$])", s) if x.strip()]


def phones_in(text):
    """{digits: first written form}. Skips fax numbers."""
    out = OrderedDict()
    for m in PHONE.finditer(text):
        if re.search(r"\bfax\b[\s:.]*$", text[max(0, m.start() - 12): m.start()], re.I):
            continue
        out.setdefault("".join(m.groups()), m.group(0).strip())
    return out


def street_key(s):
    return " ".join(ABBR.get(w, w) for w in re.findall(r"[a-z0-9]+", s.lower()))


def trim_city(c):
    words = c.split()
    for i in range(len(words) - 1, -1, -1):
        if words[i].lower().strip(".") in SUFFIX and i < len(words) - 1 and not (i == 0):
            return " ".join(words[i + 1:])
    return c


def name_key(n):
    n = re.sub(r"\b(llc|inc|ltd|co|corp|the)\b\.?", " ", n.lower().replace("&", " and "))
    return " ".join(re.findall(r"[a-z0-9]+", n))


class Checker:
    def __init__(self, site, facts=None):
        self.s, self.facts = site, facts or {}
        self.pages = site.pages
        self.home = site.pages[0] if site.pages else None
        self.out = {}
        self.missing = []
        self.ld, self.ld_bad = [], []
        for p in self.pages:
            for raw in p.p.jsonld:
                try:
                    self._walk(json.loads(raw), p)
                except ValueError as e:
                    self.ld_bad.append((p, str(e)))
        self._learn()

    # ----- learn the basic facts from the site itself -----
    def _walk(self, o, page):
        if isinstance(o, list):
            for x in o:
                self._walk(x, page)
        elif isinstance(o, dict):
            t = o.get("@type")
            types = {str(x).split("/")[-1] for x in (t if isinstance(t, list) else [t]) if x}
            if types & (LB | ORG):
                self.ld.append((o, types, page))
            for k, v in o.items():
                if isinstance(v, (dict, list)) and k in ("@graph", "publisher", "mainEntity", "about", "provider"):
                    self._walk(v, page)

    def _learn(self):
        f, pages = self.facts, self.pages
        # names
        names = OrderedDict()
        def add(n, where):
            n = re.sub(r"\s+", " ", n).strip(" .|-")
            if 2 < len(n) < 60:
                names.setdefault(n, []).append(where)
        tails = Counter()
        for p in pages:
            parts = re.split(r"\s+[|–—-]\s+|\s*\|\s*", p.title)
            for x in {parts[0], parts[-1]} if len(parts) > 1 else set():
                tails[x] += 1
        for p in pages:
            og = next((c for n, c in p.p.metas if n == "og:site_name"), "")
            if og:
                add(og, p.path)
            for m in re.finditer(r"(?:©|\(c\)|[Cc]opyright)\s*(?:©\s*)?(?:(?:19|20)\d\d(?:\s*[-–]\s*(?:(?:19|20)\d\d|\w+))?)?\s*(?:by )?([A-Z][\w&'’ -]+?)(?=[.,|]| All | all |$)", p.text, re.M):
                add(m.group(1), p.path)
            for x in re.split(r"\s+[|–—-]\s+|\s*\|\s*", p.title):
                if tails.get(x, 0) >= 2:
                    add(x, p.path)
        for o, _, p in self.ld:
            if isinstance(o.get("name"), str):
                add(o["name"], p.path + " (schema)")
        self.names = names
        best = max(names, key=lambda n: len(names[n])) if names else ""
        self.name = f.get("name") or best
        # phones, streets, places
        self.phones, self.streets, self.places = OrderedDict(), OrderedDict(), OrderedDict()
        for p in pages:
            found = phones_in(p.text)
            for h in p.p.links:
                if h.lower().startswith("tel:"):
                    d = re.sub(r"\D", "", h)
                    if len(d) >= 10:
                        found.setdefault(d[-10:], h[4:])
            if not found:
                for m in INTL.finditer(p.text):
                    d = re.sub(r"\D", "", m.group(0))
                    if 9 <= len(d) <= 14:
                        found.setdefault(d[-9:], m.group(0).strip())
            for d, form in found.items():
                self.phones.setdefault(d, (form, []))[1].append(p.path)
            for m in STREET.finditer(p.text):
                if re.search(r"(?:©|\(c\)|[Cc]opyright)[\s\d–-]*$", p.text[max(0, m.start() - 20): m.start()]):
                    continue  # "(c) 2024 Juniper Lane" is not a street address
                self.streets.setdefault(street_key(m.group(1)), (m.group(1).strip(), []))[1].append(p.path)
            for m in PLACE.finditer(p.text):
                c = trim_city(m.group(1))
                st = m.group(2) if m.group(2) in STATES else next(k for k, v in STATES.items() if v == m.group(2))
                e = self.places.setdefault((c, st), {"pages": [], "zip": ""})
                e["pages"].append(p.path)
                e["zip"] = e["zip"] or m.group(3) or ""
        top = max(self.places, key=lambda k: len(self.places[k]["pages"])) if self.places else None
        self.city = f.get("city") or (top[0] if top else "")
        self.state = f.get("state") or (top[1] if top else "")
        self.zip = f.get("zip") or (self.places[top]["zip"] if top else "")
        self.online = bool(f.get("online"))
        self.email = f.get("email") or next(iter(re.findall(r"[\w.+-]+@[\w-]+\.[\w.-]*\w", "\n".join(p.text for p in pages))), "")
        self.social = list(dict.fromkeys(h for p in pages for h in p.p.links if re.match(r"https?://(www\.)?(facebook|instagram|youtube|tiktok|linkedin|yelp|x|twitter|nextdoor)\.com/\w", h, re.I)))
        # services
        self.services = list(f.get("services") or []) or self._services()
        listed = {u.rstrip("/").replace("://www.", "://") for u in self.s.sitemap_urls}
        for p in pages:
            p.kind = self._kind(p)
            # A hidden page that isn't one people need to find (a landing page, a sample, a private page) was hidden on purpose.
            if p.kind == "other" and p.url.rstrip("/").replace("://www.", "://") not in listed and self.hidden(p):
                p.kind = "utility"

    def _services(self):
        head = re.compile(r"\b(services|what we do|what we offer|what we clean|our work|treatments|how we help|packages)\b", re.I)
        best = []
        for p in self.pages:
            if not (p is self.home or re.search(r"service|what-we-do|treat", p.path)):
                continue
            bl = [b for b in p.blocks if b.region != "nav"]
            for i, b in enumerate(bl):
                if b.tag not in ("h1", "h2", "h3") or not head.search(b.text):
                    continue
                subs, lis = [], []
                for c in bl[i + 1:]:
                    if c.region == "footer" or (re.match(r"h\d$", c.tag) and c.tag <= b.tag):
                        break
                    if re.match(r"h\d$", c.tag):
                        subs.append(c.text)
                    elif c.tag == "li":
                        lis.append(c.text)
                items = subs if len(subs) >= 2 else lis
                got = []
                for t in items:
                    t = re.split(r":| [-–—] |\(|\.|,? (?:from|starting)\b|[$£€]", t)[0].strip()
                    if 0 < len(t.split()) <= 5 and not t.endswith("?") and not re.search(r"\b(quote|contact|call|about|book|why|price|learn|free|insured|licensed)\b", t, re.I):
                        got.append(t)
                if len(got) >= 2 and len(got) > len(best):
                    best = got
        return list(OrderedDict((name_key(x), x) for x in best).values())[:15]

    def covers(self, page, service):
        want = stems(service)
        have = stems(page.path.replace("-", " ")) | stems(page.h1) | stems(re.split(r"\s+[|–—-]\s+|\s*\|\s*", page.title)[0])
        return bool(want) and want <= have

    def _kind(self, p):
        path = p.path.lower()
        if p is self.home:
            return "home"
        if UTILITY.search(path) or re.search(r'<input[^>]+type=["\']?password', p.html, re.I):
            return "utility"
        if re.search(r"blog|news|article|post|/20\d\d/", path) or re.search(r'"@type"\s*:\s*"(?:Blog|News)?(?:Article|Posting)"', p.html):
            return "article"
        for rx, k in ((r"about|our-story|\bteam\b|\bmeet\b", "about"), (r"contact|location|find-us", "contact"), (r"pric|rates|cost", "pricing"), (r"faq|question", "faq"), (r"review|testimonial", "reviews")):
            if re.search(rx, path) or re.match(rx.replace("-", " "), p.h1.lower()):
                return k
        if re.search(r"/(our-)?services/?$|/(our-)?services\.\w+$|what-we-do", path):
            return "services"
        if any(self.covers(p, s) for s in self.services) or re.search(r"/services?/", path):
            return "service"
        return "other"

    def key_pages(self):
        return [p for p in self.pages if p.kind in ("home", "about", "contact", "pricing", "faq", "reviews", "services", "service")]

    def put(self, n, status, proof, notes=None, where=""):
        if n != 1:
            fixup = lambda t: re.sub(r"(?<![\w/.:\"<-])/(?=[\s,;:]|\.(?:\s|$)|$)", "the homepage", t)
            proof, notes = fixup(proof), [fixup(x) for x in notes or []]
            proof = proof[:1].upper() + proof[1:]
        self.out[n] = {"n": n, "name": NAMES[n], "status": status, "proof": short(proof, 260), "notes": notes or [], "where": where}

    # ----- the checks -----
    def run(self):
        self.c1()
        if not self.pages:
            why = "Your robots.txt turns this checker away, so no page was read. If it is your site, run it again with --owner." if self.s.skipped else (
                "The homepage did not open (%s)." % (("error %s" % self.s.home_reply.status) if self.s.home_reply.status else self.s.home_reply.error or "no answer"))
            for n in NAMES:
                if n != 1:
                    self.put(n, "unknown", why)
            return self.out
        for n in range(2, 16):
            getattr(self, "c%d" % n)()
        self.out = OrderedDict((n, self.out[n]) for n in NAMES)
        return self.out

    def bots(self):
        rows = []
        paths = ["/"] + [p.path for p in self.key_pages()[1:]]
        for bot, who, job, says in SEARCH + TRAINING + NOTED:
            blocked = [(x, self.s.robots.verdict(bot, x)[1]) for x in paths if not self.s.robots.verdict(bot, x)[0]]
            state = "open" if not blocked else ("blocked" if blocked[0][0] == "/" else "partly blocked")
            rows.append({"bot": bot, "who": who, "job": job, "says": says, "state": state, "paths": [b[0] for b in blocked], "line": blocked[0][1] if blocked else None})
        return rows

    def c1(self):
        s = self.s
        if s.robots_status == 0 or s.robots_status >= 500:
            return self.put(1, "unknown", "robots.txt did not answer (%s), so nobody can tell what is allowed. Try again later." % (s.robots_status or "no reply"))
        rows = self.bots()
        bad = [r for r in rows if r["job"] in ("search", "visit") and r["state"] != "open"]
        notes = []
        tr = [r["bot"] for r in rows if r["job"] == "training" and r["state"] != "open"]
        if tr:
            notes.append("%s %s blocked. That is the training switch, not the search switch. It is your choice and does not count against you." % (" and ".join(tr), "is" if len(tr) == 1 else "are"))
        if rows[-1]["state"] != "open":
            notes.append("PerplexityBot is blocked too. We could not confirm what that does, so it is not scored.")
        notes.append("A firewall or bot blocker at your host can also turn bots away. This check reads robots.txt only.")
        if s.robots_html:
            notes.append("/robots.txt shows a normal web page instead of a rules file.")
        if bad:
            line = bad[0]["line"]
            txt = s.robots.text.splitlines()[line - 1].strip() if line else ""
            part = "" if bad[0]["state"] == "blocked" else " on %s" % ", ".join(bad[0]["paths"][:2])
            self.put(1, "fail", "robots.txt line %s says \"%s\". It blocks %s%s." % (line, txt, ", ".join(b["bot"] for b in bad), part), notes, "/robots.txt")
        elif s.robots_status == 200 and not s.robots_html:
            self.put(1, "pass", "robots.txt lets in OAI-SearchBot, Claude-SearchBot, Claude-User, Googlebot and Bingbot.", notes, "/robots.txt")
        else:
            self.put(1, "pass", "There is no robots.txt rules file, so nothing in it blocks a bot.", notes, "/robots.txt")

    def hidden(self, p):
        bits = [(n, c) for n, c in p.p.metas if n in ("robots", "googlebot", "bingbot")]
        if p.headers.get("x-robots-tag"):
            bits.append(("X-Robots-Tag header", p.headers["x-robots-tag"]))
        for n, c in bits:
            if re.search(r"\bnoindex\b|\bnone\b", c, re.I):
                return "noindex", "%s: %s" % (n, c)
            if re.search(r"nosnippet|max-snippet:\s*0\b", c, re.I):
                return "nosnippet", "%s: %s" % (n, c)
        return None

    def c2(self):
        bad, fine = [], []
        for p in self.pages:
            h = self.hidden(p)
            if h:
                (fine if p.kind in ("utility",) else bad).append((p, h))
        notes = ["%s is hidden, and that is fine for that kind of page." % p.path for p, _ in fine]
        if any(h[0] == "nosnippet" for _, h in bad):
            notes.append("Google's AI features need a page that is allowed to show a snippet. A nosnippet tag says no.")
        if bad:
            p, h = bad[0]
            more = " Also: " + ", ".join(x.path for x, _ in bad[1:5]) + "." if len(bad) > 1 else ""
            self.put(2, "fail", "%s carries the tag \"%s\".%s" % (p.path, h[1], more), notes, p.path)
        else:
            self.put(2, "pass", "Read %d pages. None that matter carry a noindex tag." % len(self.pages), notes)

    def c3(self):
        s = self.s
        if not s.sitemap_files:
            return self.put(3, "fail", "No sitemap at /sitemap.xml, /sitemap_index.xml or /wp-sitemap.xml, and none named in robots.txt." if not s.robots.sitemaps else "robots.txt names a sitemap (%s) but it did not open." % s.robots.sitemaps[0], where="/sitemap.xml")
        have = {u.rstrip("/").replace("://www.", "://") for u in s.sitemap_urls}
        miss = [p.path for p in self.key_pages() if p.url.rstrip("/").replace("://www.", "://") not in have]
        dead = [urlsplit(u).path for u, _ in s.sitemap_dead]
        bits = []
        if miss:
            bits.append("It leaves out %s." % ", ".join(miss[:5]))
        if dead:
            bits.append("It lists %s, which %s not open." % (", ".join(dead[:3]), "does" if len(dead) == 1 else "do"))
        if s.sitemap_foreign:
            bits.append("%d of its links point to another website." % len(s.sitemap_foreign))
        if not s.sitemap_urls:
            bits = ["The sitemap opens but has no pages from this site in it."]
        path = urlsplit(s.sitemap_files[0]).path
        notes = [] if s.robots.sitemaps else ["robots.txt does not name your sitemap. Adding one line helps Bing find it."]
        if bits:
            self.put(3, "fail", "%s: %s" % (path, " ".join(bits)), notes, path)
        else:
            self.put(3, "pass", "%s lists %d pages, with every key page we found." % (path, len(s.sitemap_urls)), notes, path)

    def first_line(self):
        bl = [b for b in self.home.blocks if b.region != "nav" and b.region != "footer"]
        # Many themes print the site name as an h1 in the header. The real headline is the one in the page itself.
        own = [k for k, b in enumerate(bl) if b.tag == "h1" and not re.search(r"site-title|site-name|logo", b.marks) and name_key(b.text) != name_key(self.name or "")]
        i = next((k for k in own if bl[k].region == "main"), own[0] if own else next((k for k, b in enumerate(bl) if b.tag == "h1"), None))
        if i is None:
            bl = [b for b in bl if b.region != "header"] or bl
            i = 0
        take, n = [], 0
        for b in bl[i:i + 4]:
            if take and re.match(r"h[1-6]$|li$", b.tag):
                break
            take.append(b.text)
            n += len(b.text.split())
            if n >= 40:
                break
        return " ".join(t if re.search(r"[.!?]$", t) else t + "." for t in take)

    def has_place(self, text):
        if PLACE.search(text) or (self.city and re.search(r"\b%s\b" % re.escape(self._plain_city()), text) and self._city_not_name(text)):
            return True
        for x in self.facts.get("areas", []):
            if re.search(r"\b%s\b" % re.escape(x), text):
                return True
        return bool(re.search(r"\b(?:based in|located in|serving|serves|across|throughout|around|near) (?:the )?(?:greater )?[A-Z][a-z]+", text))

    def _plain_city(self):
        return self.city

    def _city_not_name(self, text):
        """A city that is also part of the business name only counts when it appears outside the name."""
        t = text.replace(self.name, " ") if self.name else text
        return re.search(r"\b%s\b" % re.escape(self.city), t)

    def c4(self):
        line = self.first_line()
        low = stems(line.replace(self.name, " ") if self.name else line)
        want = set().union(*[stems(x) for x in self.services]) if self.services else set()
        what = bool(low & want) if want else None
        who = bool(AUDIENCE.search(line) or FOR_WHO.search(line))
        where = self.has_place(line) or bool(ONLINE.search(line))
        gaps = [w for w, ok in (("what you do", what is not False), ("who it is for", who), ("where you work", where)) if not ok]
        quote = "The page opens with \"%s\"" % short(line, 130)
        if gaps:
            self.put(4, "fail", "%s It does not say %s." % (quote, " or ".join(gaps)), where=self.home.path)
        elif what is None:
            self.put(4, "unknown", quote + " Read it yourself: does it say what you do?", where=self.home.path)
        else:
            self.put(4, "pass", quote, where=self.home.path)

    def c5(self):
        pages = [p for p in self.pages if p.kind != "utility"]
        bits, notes = [], []
        for label, key in (("title", lambda p: p.title), ("description", lambda p: p.description)):
            none = [p.path for p in pages if not key(p)]
            if none:
                bits.append("No %s on %s." % (label, ", ".join(none[:4])))
            c = Counter(key(p).lower() for p in pages if key(p))
            for v, n in c.items():
                if n > 1:
                    same = [p for p in pages if key(p).lower() == v]
                    bits.append("%s share the %s \"%s\"." % (" and ".join(p.path for p in same[:4]), label, short(key(same[0]), 50)))
        for p in pages:
            if re.fullmatch(r"(home|home ?page|untitled.*|welcome|index|new page.*|page \d+|services|about( us)?|contact( us)?)", p.title.strip(), re.I):
                bits.append("%s is titled only \"%s\"." % (p.path, p.title))
            elif len(p.title) > 70:
                notes.append("%s has a long title (%d letters)." % (p.path, len(p.title)))
        if bits:
            self.put(5, "fail", " ".join(bits[:3]), notes + bits[3:])
        else:
            self.put(5, "pass", "%d pages, %d different titles, %d different descriptions." % (len(pages), len(pages), len(pages)), notes)

    def c6(self):
        h = self.home
        if self.has_place(h.text):
            m = PLACE.search(h.text) or re.search(r"\b(?:based in|located in|serving|serves|across|throughout|around|near) (?:the )?(?:greater )?[A-Z][^.]{2,60}", h.text)
            ctx = next((b.text for b in h.blocks if self.has_place(b.text)), m.group(0) if m else "")
            return self.put(6, "pass", "The homepage says \"%s\"." % short(ctx, 110), where=h.path)
        if self.online or ONLINE.search(h.text):
            m = ONLINE.search(h.text)
            return self.put(6, "pass", "The homepage says you work %s." % (("\"" + m.group(0) + "\"") if m else "online"), where=h.path)
        alt = next((a for _, a in h.p.images if PLACE.search(a) or re.search(r"\b(map|serving|service area)\b", a, re.I)), "")
        if self.places:
            (c, st), e = next(iter(self.places.items()))
            self.put(6, "fail", "The homepage never names a place in text. \"%s, %s\" is only on %s." % (c, st, ", ".join(dict.fromkeys(e["pages"]))), where=h.path)
        else:
            self.put(6, "fail", "No city, state or service area in the text of any page we read." + (" There is one picture described as \"%s\"." % short(alt, 60) if alt else ""), where=h.path)

    def prices(self, p):
        out = []
        prev = ""
        for b in p.blocks:
            if b.region == "nav":
                continue
            before, prev = prev, b.text
            for m in MONEY.finditer(b.text):
                if NOT_PRICE_BEFORE.search(b.text[: m.start()]) or NOT_PRICE_AFTER.search(b.text[m.end():]) or re.fullmatch(r"[$£€]\s?0+", m.group(0)):
                    continue
                out.append((m.group(0), b.text if len(b.text.split()) > 2 else before + " " + b.text))
        return out

    def c7(self):
        sell = [p for p in self.pages if p.kind in ("home", "pricing", "services", "service", "faq", "other")]
        hits = [(p, self.prices(p)) for p in sell]
        hits = [(p, x) for p, x in hits if x]
        none = [p.path for p in sell if p.kind == "service" and not self.prices(p)]
        notes = ["No price on %s." % ", ".join(none[:5])] if none and hits else []
        if hits:
            p, x = next(((p, x) for p, x in hits if p.kind in ("pricing", "service", "services")), hits[0])
            return self.put(7, "pass", "%s says \"%s\"." % (p.path, short(x[0][1], 110)), notes, p.path)
        for p in sell:
            m = re.search(r"[^.!?\n]*\b(call|contact|text|email|ask)\b[^.!?\n]*\b(pric\w+|quotes?|estimates?|rates?)\b[^.!?\n]*", p.text, re.I)
            if m:
                return self.put(7, "fail", "No price in text on any page. %s says \"%s\"." % (p.path, short(m.group(0), 90)), where=p.path)
        js = [p.path for p in sell if p.words < 40]
        self.put(7, "fail", "No price in text on any page we read." + (" %s came back almost empty, so a price there can't be read." % js[0] if js else ""))

    def c8(self):
        self.no_page = []
        if not self.services:
            n = [p.path for p in self.pages if p.kind == "service"]
            if len(n) >= 2:
                return self.put(8, "pass", "Found separate service pages: %s." % ", ".join(n[:5]))
            return self.put(8, "unknown", "We could not find a list of your services in the text. Tell us what you sell and run it again.")
        cand = [p for p in self.pages if p.kind not in ("home", "services", "article", "faq", "utility", "contact", "about")]
        self.no_page = [s for s in self.services if not any(self.covers(p, s) for p in cand)]
        if self.no_page:
            self.put(8, "fail", "You list %d services. No page of its own for %s." % (len(self.services), ", ".join(self.no_page[:5])))
        else:
            self.put(8, "pass", "All %d have a page: %s." % (len(self.services), ", ".join(self.services[:6])))

    def questions(self):
        out = []
        for p in self.pages:
            if p.kind in ("article", "utility"):
                continue
            bl = [b for b in p.blocks if b.region not in ("nav", "footer")]
            for i, b in enumerate(bl):
                t = re.sub(r"^\s*(Q[:.]|\d+[.)])\s*", "", b.text)
                if not (t.endswith("?") and 3 <= len(t.split()) <= 22 and Q_WORD.match(t) and not CTA_Q.match(t)):
                    continue
                if b.tag not in ("h2", "h3", "h4", "h5", "dt", "summary", "button") and not re.search(r"faq|question|accordion", b.marks) and b.tag != "p":
                    continue
                nxt = bl[i + 1] if i + 1 < len(bl) else None
                ans = "" if nxt is None or nxt.text.endswith("?") and Q_WORD.match(nxt.text) or re.match(r"h[1-4]$|dt|summary", nxt.tag) else re.sub(r"^\s*A[:.]\s*", "", nxt.text)
                out.append((p, t, ans))
        return out

    def direct(self, q, ans):
        if not ans:
            return False
        s = sentences(ans)[0]
        return not FILLER.match(s) and 0 < len(s.split()) <= 35

    def c9(self):
        qs = self.questions()
        self.qs = qs
        good = [x for x in qs if self.direct(x[1], x[2])]
        bad = [x for x in qs if not self.direct(x[1], x[2])]
        if len(good) >= 3 and len(bad) * 4 <= len(qs):
            p, q, a = good[0]
            notes = ["\"%s\" still opens slowly: \"%s\"" % (b[1], short(b[2], 60)) for b in bad]
            return self.put(9, "pass", "%d questions answered up front. \"%s\" \"%s\"" % (len(good), q, short(sentences(a)[0], 90)), notes, p.path)
        if bad:
            p, q, a = bad[0]
            self.put(9, "fail", "%d of %d answers start with the answer. \"%s\" gets %s" % (len(good), len(qs), q, ("\"" + short(a, 90) + "\"") if a else "no answer in the text."), where=p.path)
        else:
            self.put(9, "fail", "Found %d customer question%s with an answer. Aim for at least 3." % (len(good), "" if len(good) == 1 else "s"))

    def reviews(self):
        out, seen = [], set()
        for p in self.pages:
            for b in p.blocks:
                if b.region == "nav" or re.match(r"h\d", b.tag):
                    continue
                marked = re.search(r"review|testimonial", b.marks)
                quoted = re.match(r"^[\"“].{30,}[\"”]", b.text)
                if (b.tag == "blockquote" or marked or quoted) and len(b.text.split()) >= 8 and not re.search(r"lorem ipsum|read (?:all|our|more) |leave us|loading|see what|what our customers|thousands of|we (?:are|have|love)", b.text, re.I) and b.text not in seen:
                    seen.add(b.text)
                    out.append((p, b.text))
        return out

    def c10(self):
        r = self.reviews()
        if len(r) >= 2:
            return self.put(10, "pass", "%d reviews in text. One reads \"%s\"" % (len(r), short(r[0][1].replace("\"", "").strip("“”"), 100)), ["Only you know if they are real and word for word. We can't check that."], r[0][0].path)
        src = [(p, x) for p in self.pages for x in p.p.frames + p.p.scripts if REVIEW_HOST.search(x)]
        img = [(p, a or i) for p in self.pages for i, a in p.p.images if re.search(r"review|testimonial|stars", (i + " " + a), re.I)]
        tail = "Only 1 review is in text. " if r else "No reviews in text. "
        if src:
            self.put(10, "fail", tail + "%s loads them from another company: %s" % (src[0][0].path, short(src[0][1], 80)), where=src[0][0].path)
        elif img:
            self.put(10, "fail", tail + "%s shows them as a picture (\"%s\")." % (img[0][0].path, short(img[0][1], 60)), where=img[0][0].path)
        else:
            self.put(10, "fail", tail.strip() if r else "No customer reviews in the text of any page we read.")

    def c11(self):
        if self.ld_bad and not self.ld:
            return self.put(11, "fail", "%s has schema that is broken and can't be read (%s)." % (self.ld_bad[0][0].path, short(self.ld_bad[0][1], 60)), where=self.ld_bad[0][0].path)
        if not self.ld:
            if any(any(t in x for t in ("LocalBusiness", "Organization")) for p in self.pages for x in p.p.microdata):
                return self.put(11, "unknown", "There is an older style of schema (microdata) here. Compare it with the page by eye.")
            return self.put(11, "fail", "No LocalBusiness or Organization schema on any page we read.")
        alltext = "\n".join(p.text for p in self.pages)
        digits = re.sub(r"\D", "", alltext)
        streets = " | ".join(self.streets)
        wrong, notes = [], []
        kind = ""
        for o, types, p in self.ld:
            if p.kind == "utility" and len(self.ld) > 1:
                continue
            kind = kind or sorted(types & (LB | ORG))[0]
            n = o.get("name")
            if isinstance(n, str) and n not in alltext and name_key(n) not in name_key(alltext):
                wrong.append("schema name \"%s\" is not on any page" % n)
            tel = re.sub(r"\D", "", str(o.get("telephone") or ""))
            if tel and tel[-10:] not in digits and tel[-9:] not in digits:
                wrong.append("schema phone %s is not on any page" % o["telephone"])
            for a in (o.get("address") if isinstance(o.get("address"), list) else [o.get("address")]):
                if isinstance(a, dict) and a.get("streetAddress") and street_key(a["streetAddress"]) not in street_key(alltext):
                    wrong.append("schema street \"%s\" is not on any page" % a["streetAddress"])
                if isinstance(a, dict) and a.get("addressLocality") and a["addressLocality"] not in alltext:
                    wrong.append("schema city \"%s\" is not on any page" % a["addressLocality"])
            ar = o.get("aggregateRating")
            if isinstance(ar, dict):
                cnt = str(ar.get("reviewCount") or ar.get("ratingCount") or "")
                if cnt and not re.search(r"\b%s\b" % re.escape(cnt), alltext):
                    wrong.append("schema claims %s ratings and no page says so" % cnt)
            if "[" in json.dumps({k: v for k, v in o.items() if isinstance(v, str)}):
                wrong.append("schema still has a [blank] in it")
            if types & LB and not (o.get("telephone") and o.get("address")):
                notes.append("%s schema on %s has no %s." % (kind, p.path, "phone" if o.get("address") else "address"))
        wrong, notes = list(dict.fromkeys(wrong)), list(dict.fromkeys(notes))
        if wrong:
            self.put(11, "fail", "Found %s schema, but the %s." % (kind, "; ".join(wrong[:3])), notes, self.ld[0][2].path)
        else:
            self.put(11, "pass", "%s schema for \"%s\" agrees with the page." % (kind, self.ld[0][0].get("name", "no name")), notes, self.ld[0][2].path)

    def c12(self):
        bits, notes = [], []
        ph = list(self.phones.values())
        if len(ph) > 1:
            bits.append("%d phone numbers: %s." % (len(ph), "; ".join("%s on %s" % (f, ", ".join(list(dict.fromkeys(w))[:3])) for f, w in ph[:3])))
            notes.append("If you use more than one number on purpose, say what each is for.")
        st = list(self.streets.values())
        if len(st) > 1:
            bits.append("%d street addresses: %s." % (len(st), "; ".join("%s on %s" % (f, w[0]) for f, w in st[:3])))
        main = name_key(self.name)
        others = [n for n in self.names if name_key(n) != main and main and set(name_key(n).split()[:1]) == set(main.split()[:1]) and "(schema)" not in self.names[n][0]]
        if others:
            bits.append("The name changes: \"%s\" and \"%s\" (%s)." % (self.name, others[0], self.names[others[0]][0]))
        if bits:
            return self.put(12, "fail", " ".join(bits), notes)
        if not ph and not st and not self.online:
            if self.email:
                return self.put(12, "unknown", "No phone or street address in text, only %s. If that is how you run things, this one is fine." % self.email)
            return self.put(12, "fail", "No phone, street address or email in the text of any page we read.")
        seen = [x for x in (self.name, st[0][0] if st else "", ph[0][0] if ph else "") if x]
        self.put(12, "pass", "One version everywhere: %s." % ", ".join(seen), notes if st else notes + ["No street address in text. Fine if you go to the customer."])

    def person(self, p):
        biz = set(re.findall(r"\w+", self.name))
        for b in p.blocks:
            if b.region in ("nav", "footer"):
                continue
            for rx in WHO:
                for m in rx.finditer(b.text):
                    w = re.findall(r"[A-Za-z'’]+", m.group(1))
                    if w and w[0] not in NOT_PERSON and not (len(w) > 1 and w[1] in NOT_PERSON) and not (set(w) <= biz) and w[0] not in (self.city or "").split():
                        return m.group(1), b.text
        return None

    def c13(self):
        about = [p for p in self.pages if p.kind == "about"]
        if not about:
            hit = self.person(self.home)
            return self.put(13, "fail", "No about page found." + (" Your homepage names %s, so you have a start." % hit[0] if hit else ""))
        for p in about:
            hit = self.person(p)
            if hit:
                i = hit[1].find(hit[0])
                return self.put(13, "pass", "%s names %s: \"%s\"" % (p.path, hit[0], short(hit[1][max(0, i - 40) if i > 60 else 0:], 100)), where=p.path)
        p = about[0]
        body = next((b.text for b in p.blocks if b.tag == "p" and b.region == "main"), p.h1)
        self.put(13, "fail", "%s never names a person. It says \"%s\"" % (p.path, short(body, 110)), where=p.path)

    def c14(self):
        stale, notes, seen = [], [], False
        for p in self.pages:
            m = re.findall(r"(?:©|\(c\)|[Cc]opyright)\D{0,12}((?:19|20)\d\d)(?:\s*[-–]\s*((?:19|20)\d\d))?", p.text)
            for a, b in m:
                seen = True
                y = int(b or a)
                if y < YEAR - 1 or (y == YEAR - 1 and MONTH > 2):
                    stale.append("the copyright line on %s says %d" % (p.path, y))
            if p.kind == "article":
                d = re.search(r"\b(?:Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec)[a-z]* \d{1,2}, (?:19|20)\d\d\b|\b20\d\d-\d\d-\d\d\b|\b\d{1,2}/\d{1,2}/(?:20)?\d\d\b", p.text) or p.p.times
                if not d:
                    stale.append("the article %s shows no date" % p.path)
                else:
                    seen = True
                continue
            for b in p.blocks:
                x = re.search(r"\b(?:(?:special|offer|sale|prices?|rates|season|schedule|hours|coming|opening|expires?|valid|ends?|until|through|book now)\b[^.!?]{0,40}?\b(20\d\d)|(20\d\d) (?:special|offer|sale|prices?|rates|season|schedule|hours|deals?|calendar))\b", b.text, re.I)
                if x and re.match(r"^(?!.*\b(since|from|reviewed|founded)\b)", x.group(0), re.I):
                    y = int(x.group(1) or x.group(2))
                    seen = True
                    if y < YEAR:
                        stale.append("%s still says \"%s\"" % (p.path, short(b.text, 70)))
                u = re.search(r"\b(?:last )?(?:updated|reviewed|checked)\b[^.!?]{0,25}?\b(20\d\d)\b", b.text, re.I)
                if u:
                    seen = True
                    if int(u.group(1)) < YEAR - 1:
                        stale.append("%s was last updated in %s" % (p.path, u.group(1)))
        uniq = []
        for s in stale:
            k = re.sub(r" on \S+", "", s) if "copyright" in s else s
            if k not in [re.sub(r" on \S+", "", z) if "copyright" in z else z for z in uniq]:
                uniq.append(s)
        if self.s.broken:
            notes.append("These links on your site do not open: %s." % ", ".join(urlsplit(u).path for u, _ in self.s.broken[:4]))
        if uniq:
            t = "; ".join(uniq[:3])
            self.put(14, "fail", t[0].upper() + t[1:] + ".", notes)
        elif seen:
            self.put(14, "pass", "No old offers, old copyright years or undated articles on the pages we read.", notes)
        else:
            self.put(14, "unknown", "No dates in text anywhere. Add \"Last updated [month year]\" to your price and service pages.", notes)

    def c15(self):
        thin = []
        for p in self.pages:
            if p.kind == "utility":
                continue
            main = sum(len(re.findall(r"\w+", b.text)) for b in p.blocks if b.region not in ("nav", "footer"))
            js = len(p.p.scripts) - len(p.p.jsonld) > 0
            shell = re.search(r'<(div|main)[^>]+id=["\'](root|app|__next|__nuxt|price\w*|content)["\'][^>]*>\s*(<!--.*?-->)?\s*</\1>', p.html, re.I | re.S) or re.search(r"javascript", p.p.noscript, re.I)
            if main < 15 or (js and (main < 40 or (shell and main < 80))):
                thin.append((p, main))
        if thin:
            p, n = thin[0]
            more = " Same on %s." % ", ".join(x.path for x, _ in thin[1:4]) if len(thin) > 1 else ""
            self.put(15, "fail", "Without JavaScript %s has only %d words on it.%s" % (p.path, n, more), where=p.path)
        else:
            self.put(15, "pass", "We read all %d pages without running JavaScript. The homepage has %d words." % (len(self.pages), self.home.words))
