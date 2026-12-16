#!/usr/bin/env python3
"""Checks the leads you found and builds the call sheet. Plain Python, nothing to install.

  python3 make_leads.py leads.json who-to-call.xlsx      check, then build
  python3 make_leads.py leads.json --check               check only

It won't build if a lead has no source link, a phone that can't be real, a phone with no page behind it,
the same business twice, or words missing from the page that show why they fit. Fix the research, not the check.
See example/leads-example.json for the format.
"""
import datetime, json, re, sys, textwrap, zipfile
from xml.sax.saxutils import escape

STATUS = ["Not called", "No answer", "Left message", "Call back", "Interested", "Booked", "Not interested", "Do not call"]
SIZES = {"one location": "One location", "few locations": "A few locations", "franchise": "Franchise", "chain": "Chain"}
DIRECTORIES = ("yelp.", "angi.", "thumbtack.", "yellowpages.", "bbb.org", "facebook.", "maps.google.", "google.com", "mapquest.", "superpages.", "nextdoor.",
               "homeadvisor.", "houzz.", "threebestrated.", "birdeye.", "linkedin.", "instagram.", "manta.", "buildzoom.", "healthgrades.", "zocdoc.", "tripadvisor.")
TOLL_FREE = ("800", "833", "844", "855", "866", "877", "888")
PRIVATE = ("home_address", "home_phone", "cell", "cell_phone", "personal_phone", "personal_email", "age", "family")
FREE_MAIL = ("gmail.com", "yahoo.com", "hotmail.com", "outlook.com", "aol.com", "icloud.com")


def host(u):
    m = re.match(r"https?://([^/?#:]+)", (u or "").strip().lower())
    return re.sub(r"^www\.", "", m.group(1)) if m else ""


def phone(raw, country, pretend):
    """returns (pretty, key, problem, note)"""
    s = str(raw).strip()
    ext = re.search(r"\s*(?:ext\.?|x|#)\s*(\d{1,6})$", s, re.I)
    core = s[:ext.start()] if ext else s
    if re.search(r"[A-Za-z]", core):
        return s, "", "has letters in it. Write the digits", ""
    d = re.sub(r"\D", "", core)
    tail = f" ext. {ext.group(1)}" if ext else ""
    if country in ("US", "CA"):
        if len(d) == 11 and d[0] == "1":
            d = d[1:]
        if len(d) != 10:
            return s, d, f"has {len(d)} digits, needs 10", ""
        if d[0] in "01" or d[3] in "01" or len(set(d)) == 1 or d[3:6] == "911" or d[1:3] == "11":
            return s, d, "can't be a real number", ""
        made_up = d[3:8] == "55501"
        if made_up and not pretend:
            return s, d, "is a made-up 555-01xx number", ""
        if pretend and not made_up:
            return s, d, "looks real, but this file is marked made_up. Use 555-0100 to 555-0199", ""
        return f"({d[:3]}) {d[3:6]}-{d[6:]}{tail}", d, "", "Toll-free number, may ring a head office" if d[:3] in TOLL_FREE else ""
    if not 7 <= len(d) <= 15:
        return s, d, f"has {len(d)} digits, that can't be right", ""
    return s, d, "", ""


def listing(u):
    h = host(u)
    return h != "sites.google.com" and any(x in h for x in DIRECTORIES)


def same_name(n):
    n = re.sub(r"&", " and ", n.lower())
    n = re.sub(r"[^\w\s]", "", n)
    return " ".join(w for w in n.split() if w not in ("llc", "inc", "co", "company", "corp", "ltd", "the", "pllc", "pc", "dds", "dmd"))


def check(d):
    """returns (problems that stop the build, things worth knowing)"""
    bad, know = [], []
    for k in ("city", "industry", "selling", "date", "leads"):
        if not d.get(k):
            bad.append(f"Top of the file: missing {k}")
    try:
        today = datetime.date.fromisoformat(str(d.get("date")))
    except ValueError:
        return bad + ["Top of the file: date has to look like 2026-03-09"], know
    if not isinstance(d.get("leads"), list):
        return bad, know
    country, pretend = d.get("country", "US").upper(), bool(d.get("made_up"))
    lines = {}
    for i, l in enumerate(d["leads"], 1):
        w = f'Lead {i} ({l.get("business") or "no name"})'
        l["_flags"] = []
        for k in ("business", "does", "source", "why_fit", "seen", "opening_line", "checked", "size", "need", "page"):
            if not str(l.get(k) or "").strip():
                bad.append(f"{w}: missing {k}")
        for k in PRIVATE:
            if l.get(k):
                bad.append(f"{w}: take out {k}. Business contact details only")
        for k in ("source", "website", "phone_source", "email_source", "contact_source"):
            if l.get(k) and not host(l[k]):
                bad.append(f"{w}: {k} has to be a full web address, https and all")
        if l.get("size") and l["size"] not in SIZES:
            bad.append(f"{w}: size must be one of {', '.join(SIZES)}")
        if l.get("need") and l["need"] not in ("clear", "maybe", "guess"):
            bad.append(f"{w}: need must be clear, maybe or guess")
        if l.get("page") and l["page"] not in ("opened", "search only"):
            bad.append(f'{w}: page must be "opened" or "search only"')
        l["_phone"], l["_key"] = "", ""
        if l.get("phone"):
            l["_phone"], l["_key"], wrong, note = phone(l["phone"], country, pretend)
            if wrong:
                bad.append(f'{w}: phone {l["phone"]} {wrong}')
            if note:
                l["_flags"].append(note)
            if not l.get("phone_source"):
                bad.append(f"{w}: phone has no phone_source. Which page showed it?")
            elif listing(l["phone_source"]) or l.get("phone_from") == "listing":
                l["_flags"].append("Phone is from a listing, not their own site. It may forward through a lead service")
        else:
            l["_flags"].append("No phone found")
        if l.get("email"):
            if not re.fullmatch(r"[\w.+'-]+@[\w-]+(\.[\w-]+)+", l["email"]):
                bad.append(f'{w}: {l["email"]} is not an email address')
            if not l.get("email_source"):
                bad.append(f"{w}: email has no email_source. Never guess one like info@")
            if l["email"].split("@")[-1].lower() in FREE_MAIL:
                l["_flags"].append("Free email account. Only use it if they show it as the business email")
        if l.get("contact") and not l.get("contact_source"):
            bad.append(f"{w}: the name {l['contact']} has no contact_source")
        if l.get("other_phones"):
            l["_flags"].append("Other numbers seen: " + ", ".join(l["other_phones"]))
        if l.get("size") in ("chain", "franchise"):
            l["_flags"].append(SIZES[l["size"]] + ". Ask who decides for this location")
        if l.get("page") == "search only":
            l["_flags"].append("Seen in search, page not opened. Open the link before you call")
        try:
            c = datetime.date.fromisoformat(str(l.get("checked")))
            if c > today:
                bad.append(f"{w}: checked date is after the sheet's date")
            elif (today - c).days > 60:
                l["_flags"].append(f"Checked {(today - c).days} days ago. Look again")
        except ValueError:
            if l.get("checked"):
                bad.append(f"{w}: checked has to look like 2026-03-09")
        o = " ".join(str(l.get("opening_line") or "").lower().split())
        if re.search(r"\[[^\]]+\]", o):
            bad.append(f"{w}: the opening line still has a [blank] in it")
        # same line with only the business name swapped counts as the same line
        o2 = o.replace(str(l.get("business") or "").lower(), "").replace(str(l.get("contact") or "\0").lower().split()[0], "")
        if o2 and o2 in lines:
            bad.append(f"{w}: same opening line as lead {lines[o2]}. Say something you saw on their page")
        lines.setdefault(o2, i)
        n = len(o.split())
        if n > 45:
            know.append(f"{w}: opening line is {n} words. People hang up. Aim for under 35")
    L = d["leads"]
    for a in range(len(L)):
        for b in range(a + 1, len(L)):
            x, y = L[a], L[b]
            ph = x["_key"] and x["_key"] == y["_key"]
            hx, hy = host(x.get("website")), host(y.get("website"))
            web = hx and hx == hy and not listing(x["website"])
            name = same_name(x.get("business") or "") == same_name(y.get("business") or "") != ""
            if name and (ph or web or not (x["_key"] and y["_key"])):
                bad.append(f'Leads {a + 1} and {b + 1} are the same business ({x["business"]}). Keep one')
            elif ph or web or name:
                what = "phone" if ph else "website" if web else "name"
                x["_flags"].append(f'Same {what} as {y["business"]}. Call once')
                y["_flags"].append(f'Same {what} as {x["business"]}. Call once')
                know.append(f'Leads {a + 1} and {b + 1} share a {what}. Flagged on the sheet')
    for i, x in enumerate(d.get("left_out", []), 1):
        if not x.get("why") or not host(x.get("url")):
            bad.append(f"Left out {i}: needs why and a full link")
    return bad, know


def score(l):
    """0 to 100. Every point is something you can see on the sheet."""
    p, why = 0, []
    def add(n, t):
        nonlocal p
        p += n
        why.append(f"{'+' if n > 0 else ''}{n} {t}")
    add(*{"clear": (45, "their page shows they need this"), "maybe": (25, "their page hints they need this"), "guess": (5, "right kind of business, no sign yet")}[l["need"]])
    if l["size"] == "one location": add(20, "one location, owner likely decides")
    elif l["size"] == "few locations": add(12, "a few locations")
    else: add(-15, "big company, slow to decide")
    if l.get("contact"): add(15, "you have a name to ask for")
    if l["_key"]:
        own = not listing(l["phone_source"]) and l.get("phone_from") != "listing"
        add(*((15, "phone is on their own site") if own else (7, "phone is from a listing")))
    if l.get("email"): add(5, "business email shown")
    if l["page"] == "search only": add(-15, "page not opened yet")
    if not l["_key"]: why.append("no phone, so it sits at the bottom")
    return max(0, min(100, p)), ". ".join(why)


# ---- small xlsx writer ----
INK, LINE = "FF1A1A1A", "FFD0D0D0"
FONTS = [(11, 0, INK), (11, 1, "FFFFFFFF"), (18, 1, INK), (11, 0, "FF0B57D0"), (12, 1, INK), (10, 0, "FF666666"), (13, 1, "FFB3141A")]
FILLS = [None, None, "FF1A1A1A", "FFD3ECD6", "FFFCEBB6", "FFF5F5F5"]
# name: font, fill, border, wrap, align, number format
ST = {"text": (0, 0, 1, 1, "left", 0), "head": (1, 2, 1, 1, "left", 0), "title": (2, 0, 0, 0, "left", 0), "link": (3, 0, 1, 1, "left", 0), "bold": (4, 0, 1, 1, "left", 0),
      "note": (5, 0, 0, 1, "left", 0), "h2": (6, 0, 0, 0, "left", 0), "plain": (0, 0, 0, 1, "left", 0), "hint": (5, 0, 0, 0, "left", 0), "high": (4, 3, 1, 1, "center", 0), "mid": (4, 4, 1, 1, "center", 0),
      "low": (4, 5, 1, 1, "center", 0), "fill": (0, 4, 1, 1, "left", 0), "day": (0, 4, 1, 1, "left", 14), "num": (4, 0, 1, 0, "left", 0)}
IDX = {k: i for i, k in enumerate(ST)}


def col(n):
    s = ""
    while n:
        n, r = divmod(n - 1, 26)
        s = chr(65 + r) + s
    return s


def styles():
    f = "".join(f'<font>{"<b/>" if b else ""}<sz val="{z}"/><color rgb="{c}"/><name val="Arial"/></font>' for z, b, c in FONTS)
    fl = '<fill><patternFill patternType="none"/></fill><fill><patternFill patternType="gray125"/></fill>' + "".join(
        f'<fill><patternFill patternType="solid"><fgColor rgb="{c}"/><bgColor indexed="64"/></patternFill></fill>' for c in FILLS[2:])
    b = "".join(f'<{s} style="thin"><color rgb="{LINE}"/></{s}>' for s in ("left", "right", "top", "bottom"))
    xf = "".join(f'<xf numFmtId="{v[5]}" fontId="{v[0]}" fillId="{v[1]}" borderId="{v[2]}" xfId="0" applyNumberFormat="1" applyFont="1" applyFill="1" applyBorder="1" applyAlignment="1">'
                 f'<alignment vertical="top" horizontal="{v[4]}"{" wrapText=" + chr(34) + "1" + chr(34) if v[3] else ""}{" indent=" + chr(34) + "1" + chr(34) if v[2] and v[4] == "left" else ""}/></xf>' for v in ST.values())
    dx = "".join(f'<dxf><font><color rgb="{a}"/></font><fill><patternFill patternType="solid"><fgColor rgb="{c}"/><bgColor rgb="{c}"/></patternFill></fill></dxf>'
                 for a, c in (("FF7A1017", "FFF8D3D3"), ("FF14532D", "FFD3ECD6"), ("FF666666", "FFE8E8E8")))
    return ('<?xml version="1.0" encoding="UTF-8" standalone="yes"?><styleSheet xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main">'
            f'<fonts count="{len(FONTS)}">{f}</fonts><fills count="{len(FILLS)}">{fl}</fills><borders count="2"><border><left/><right/><top/><bottom/><diagonal/></border><border>{b}<diagonal/></border></borders>'
            '<cellStyleXfs count="1"><xf numFmtId="0" fontId="0" fillId="0" borderId="0"/></cellStyleXfs>'
            f'<cellXfs count="{len(ST)}">{xf}</cellXfs><cellStyles count="1"><cellStyle name="Normal" xfId="0" builtinId="0"/></cellStyles><dxfs count="3">{dx}</dxfs></styleSheet>')


class Sheet:
    def __init__(self, name, widths, freeze=None, filt=False):
        self.name, self.widths, self.freeze, self.filt = name, widths, freeze, filt
        self.rows, self.links, self.extra, self.cond = [], [], "", ""

    def add(self, cells, h=None):
        """a cell is text, (value, style), (text, "link", address) or ("=formula", style, shown value)"""
        self.rows.append(([c if isinstance(c, tuple) else (c, "text") for c in cells], h))
        return len(self.rows)

    def xml(self):
        x = ['<?xml version="1.0" encoding="UTF-8" standalone="yes"?><worksheet xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main" xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships">'
             '<sheetPr><pageSetUpPr fitToPage="1"/></sheetPr><sheetViews><sheetView showGridLines="0" workbookViewId="0">']
        if self.freeze:
            c, r = self.freeze
            xs = f'xSplit="{c}" ' if c else ""
            x.append(f'<pane {xs}ySplit="{r}" topLeftCell="{col(c + 1)}{r + 1}" activePane="{"bottomRight" if c else "bottomLeft"}" state="frozen"/>')
        x.append("</sheetView></sheetViews><cols>" + "".join(f'<col min="{i}" max="{i}" width="{w}" customWidth="1"/>' for i, w in enumerate(self.widths, 1)) + "</cols><sheetData>")
        for r, (cells, h) in enumerate(self.rows, 1):
            if h is None:
                n = max([sum(len(textwrap.wrap(t, max(4, int(((sum(self.widths) if len(cells) == 1 else self.widths[i]) - 3.5) * (0.86 if c[1] in ("bold", "head") else 0.98))))) or 1 for t in str(c[0]).split("\n"))
                         for i, c in enumerate(cells) if c[0] and not str(c[0]).startswith("=") and c[1] not in ("title", "h2", "hint")] or [1])
                h = min(400, 7 + 14.6 * n)
            x.append(f'<row r="{r}" ht="{h:g}" customHeight="1">')
            for i, c in enumerate(cells, 1):
                v, s, ref = c[0], IDX[c[1]], f"{col(i)}{r}"
                if isinstance(v, str) and v.startswith("=") and len(c) == 3 and c[1] != "link":
                    x.append(f'<c r="{ref}" s="{s}"><f>{escape(v[1:])}</f><v>{c[2]}</v></c>')
                elif v in (None, ""):
                    x.append(f'<c r="{ref}" s="{s}"/>')
                elif isinstance(v, (int, float)):
                    x.append(f'<c r="{ref}" s="{s}"><v>{v}</v></c>')
                else:
                    if c[1] == "link" and len(c) == 3:
                        self.links.append((ref, c[2]))
                    v = re.sub(r"[\x00-\x08\x0b\x0c\x0e-\x1f]", "", str(v))
                    x.append(f'<c r="{ref}" s="{s}" t="inlineStr"><is><t xml:space="preserve">{escape(v)}</t></is></c>')
            x.append("</row>")
        x.append("</sheetData>")
        if self.filt:
            x.append(f'<autoFilter ref="{self.area()}"/>')
        x.append(self.cond + self.extra)
        if self.links:
            x.append("<hyperlinks>" + "".join(f'<hyperlink ref="{a}" r:id="rId{i}"/>' for i, (a, _) in enumerate(self.links, 1)) + "</hyperlinks>")
        x.append('<pageMargins left="0.4" right="0.4" top="0.5" bottom="0.5" header="0.3" footer="0.3"/><pageSetup orientation="landscape" fitToWidth="1" fitToHeight="0"/></worksheet>')
        return "".join(x)

    def area(self):
        return f"A{self.freeze[1]}:{col(len(self.widths))}{len(self.rows)}"


def save(sheets, path):
    R = "http://schemas.openxmlformats.org/officeDocument/2006/relationships"
    P, H = "http://schemas.openxmlformats.org/package/2006", '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
    S = "application/vnd.openxmlformats-officedocument.spreadsheetml"
    with zipfile.ZipFile(path, "w", zipfile.ZIP_DEFLATED) as z:
        z.writestr("[Content_Types].xml", f'{H}<Types xmlns="{P}/content-types"><Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/><Default Extension="xml" ContentType="application/xml"/>'
                   f'<Override PartName="/xl/workbook.xml" ContentType="{S}.sheet.main+xml"/><Override PartName="/xl/styles.xml" ContentType="{S}.styles+xml"/>'
                   + "".join(f'<Override PartName="/xl/worksheets/sheet{i}.xml" ContentType="{S}.worksheet+xml"/>' for i in range(1, len(sheets) + 1)) + "</Types>")
        z.writestr("_rels/.rels", f'{H}<Relationships xmlns="{P}/relationships"><Relationship Id="rId1" Type="{R}/officeDocument" Target="xl/workbook.xml"/></Relationships>')
        names = "".join(f'<definedName name="_xlnm._FilterDatabase" localSheetId="{i}" hidden="1">\'{s.name}\'!$A${s.freeze[1]}:${col(len(s.widths))}${len(s.rows)}</definedName>' for i, s in enumerate(sheets) if s.filt)
        s = sheets[0]  # print only the calling columns, with the heads on every page
        names += f'<definedName name="_xlnm.Print_Area" localSheetId="0">\'{s.name}\'!$A$1:$G${len(s.rows)}</definedName><definedName name="_xlnm.Print_Titles" localSheetId="0">\'{s.name}\'!$3:$3</definedName>'
        z.writestr("xl/workbook.xml", f'{H}<workbook xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main" xmlns:r="{R}"><sheets>'
                   + "".join(f'<sheet name="{escape(s.name)}" sheetId="{i}" r:id="rId{i}"/>' for i, s in enumerate(sheets, 1)) + f'</sheets><definedNames>{names}</definedNames><calcPr calcId="191029" fullCalcOnLoad="1"/></workbook>')
        z.writestr("xl/_rels/workbook.xml.rels", f'{H}<Relationships xmlns="{P}/relationships">' + "".join(f'<Relationship Id="rId{i}" Type="{R}/worksheet" Target="worksheets/sheet{i}.xml"/>' for i in range(1, len(sheets) + 1))
                   + f'<Relationship Id="rId{len(sheets) + 1}" Type="{R}/styles" Target="styles.xml"/></Relationships>')
        z.writestr("xl/styles.xml", styles())
        for i, s in enumerate(sheets, 1):
            z.writestr(f"xl/worksheets/sheet{i}.xml", s.xml())
            if s.links:
                z.writestr(f"xl/worksheets/_rels/sheet{i}.xml.rels", f'{H}<Relationships xmlns="{P}/relationships">' + "".join(
                    f'<Relationship Id="rId{k}" Type="{R}/hyperlink" Target="{escape(u, {chr(34): "&quot;"})}" TargetMode="External"/>' for k, (_, u) in enumerate(s.links, 1)) + "</Relationships>")


def link(u, words=None):
    return (words or host(u), "link", u.strip()) if u else ""


def build(d, out):
    for l in d["leads"]:
        l["_score"], l["_why"] = score(l)
    leads = sorted(d["leads"], key=lambda l: (not l["_key"], -l["_score"], l["business"].lower()))
    n = len(leads)
    main = Sheet("Who to call", [8, 25, 18, 46, 15, 14, 30, 42, 30, 20, 27, 23, 8, 34, 38, 24, 24, 12], (2, 3), True)
    main.add([(f'{d["industry"]} in {d["city"]}: who to call first', "title")], 30)
    main.add([("Tap a phone to call. Yellow columns are yours. Scroll right for where everything came from.", "hint")], 20)
    heads = ["Call order", "Business", "Phone", "What to say first", "Call status", "Next call", "Notes", "Why they fit", "What they do", "Owner or manager", "Business email", "Website", "Score", "Why this score",
             "Check this", "Where I found it", "Where the phone was", "Date checked"]
    main.add([(h, "head") for h in heads], 34)
    for i, l in enumerate(leads, 1):
        s = l["_score"]
        tel = re.sub(r"[^\d+]", "", l["_phone"].split(" ext")[0])
        if tel and d.get("country", "US").upper() in ("US", "CA"):
            tel = "+1" + tel
        main.add([(i, "num"), (l["business"], "bold"), (l["_phone"], "link", "tel:" + tel) if tel else "", l["opening_line"], ("Not called", "fill"), ("", "day"), ("", "fill"),
                  f'{l["why_fit"]}\nTheir page says: "{l["seen"]}"', l["does"], (l.get("contact") or "") + (f', {l["contact_role"]}' if l.get("contact") and l.get("contact_role") else ""),
                  link("mailto:" + l["email"], l["email"]) if l.get("email") else "", link(l.get("website")), (s, "high" if s >= 70 else "mid" if s >= 45 else "low"), l["_why"],
                  ". ".join(l["_flags"]), link(l["source"]), link(l.get("phone_source")), l["checked"]])
    a, b = 4, n + 3
    main.extra = (f'<dataValidations count="2"><dataValidation type="list" allowBlank="1" showErrorMessage="1" errorTitle="Pick one" error="Pick a status from the list." sqref="E{a}:E{b}"><formula1>"{",".join(STATUS)}"</formula1></dataValidation>'
                  f'<dataValidation type="date" operator="greaterThan" allowBlank="1" showErrorMessage="1" errorTitle="Date" error="Type a date, like 3/9/2027." sqref="F{a}:F{b}"><formula1>40000</formula1></dataValidation></dataValidations>')
    main.cond = f'<conditionalFormatting sqref="E{a}:E{b}">' + "".join(
        f'<cfRule type="expression" dxfId="{x}" priority="{p}"><formula>{escape(f)}</formula></cfRule>' for p, (x, f) in enumerate(
            ((0, f'$E{a}="Do not call"'), (1, f'OR($E{a}="Interested",$E{a}="Booked")'), (2, f'$E{a}="Not interested"')), 1)) + "</conditionalFormatting>"
    start = Sheet("Start here", [34, 16, 62])
    start.add([(f'{d["industry"]} in {d["city"]}', "title")], 30)
    start.add([((d.get("label", "") + " " if d.get("label") else "") + f'Checked {d["date"]}.', "plain")], 34 if d.get("label") else 20)
    start.add([("How it's going", "h2")], 24)
    start.add([("", "head"), ("How many", "head"), ("What to do", "head")], 20)
    todo = {"Not called": "Start with call order 1.", "No answer": "Try twice more, at a different time of day. Then stop.", "Left message": "Wait two working days, then call once more.", "Call back": "Put the day in Next call. Call when you said you would.",
            "Interested": "Send what you promised today, while they remember you.", "Booked": "Add it to your calendar.", "Not interested": "Thank them and leave it.", "Do not call": "Never call or email them again. Keep the row so nobody else does."}
    for s in STATUS:
        start.add([(s, "bold"), (f"=COUNTIF('Who to call'!$E${a}:$E${b},\"{s}\")", "num", n if s == "Not called" else 0), todo[s]])
    start.add([("Before you dial", "h2")], 30)
    facts = [f'{n} businesses. {sum(1 for l in leads if l["_key"])} have a phone, {sum(1 for l in leads if l.get("contact"))} have a name, {sum(1 for l in leads if l.get("email"))} have a business email. Blank means I did not find it.',
             f'{sum(1 for l in leads if l["page"] == "opened")} pages opened and read. {sum(1 for l in leads if l["page"] != "opened")} only seen in search results.',
             "Say who you are and why you are calling in the first ten seconds. If they say stop, mark Do not call.",
             "Rules on sales calls, texts and emails change by country and state. Read calling-rules.md, or ask someone local who knows."] + d.get("watch", [])
    for f in facts:
        start.add([(f, "plain")])
    lo = Sheet("Left out", [36, 78, 32], (0, 3))
    lo.add([("Looked at and left out, and why", "title")], 30)
    lo.add([("So you don't waste a call on them.", "note")], 18)
    lo.add([(h, "head") for h in ("Business", "Why", "Link")], 20)
    for x in d.get("left_out", []):
        lo.add([(x["business"], "bold"), x["why"], link(x["url"])])
    # the long lines on Start here run across all three columns
    first = len(start.rows) - len(facts) + 1
    start.cond = f'<mergeCells count="{len(facts) + 1}"><mergeCell ref="A2:C2"/>' + "".join(f'<mergeCell ref="A{r}:C{r}"/>' for r in range(first, len(start.rows) + 1)) + "</mergeCells>"
    save([main, start, lo], out)
    return leads


def main(src, out):
    d = json.load(open(src, encoding="utf-8"))
    bad, know = check(d)
    for k in know:
        print("  note  " + k)
    if bad:
        print(f"NOT BUILT. {len(bad)} to fix:")
        for b in bad:
            print("  fix   " + b)
        return 1
    if out == "--check":
        print(f'OK. {len(d["leads"])} leads pass.')
        return 0
    leads = build(d, out)
    print(f"Saved {out}: {len(leads)} leads.")
    for i, l in enumerate(leads, 1):
        print(f'  {i}. {l["business"]} ({l["_score"]}) {l["_phone"] or "no phone"}{"  ! " + ". ".join(l["_flags"]) if l["_flags"] else ""}')
    return 0


if __name__ == "__main__":
    if len(sys.argv) != 3:
        sys.exit(__doc__)
    sys.exit(main(*sys.argv[1:]))
