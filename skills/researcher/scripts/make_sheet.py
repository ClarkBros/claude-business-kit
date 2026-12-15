#!/usr/bin/env python3
"""Builds the competitor sheet from research.json. Plain Python, no installs.

python3 make_sheet.py research.json competitor-sheet.xlsx

It refuses to build if any price has no link, no date, or if the number isn't in the words copied from the page.
That's on purpose. See example/research-example.json for the format.
"""
import json, re, sys, textwrap, zipfile
from xml.sax.saxutils import escape

KINDS = {"fixed": "Set price", "starting": "Starts at", "range": "Range", "deal": "Coupon or sale", "rough": "Rough guide on their page"}


def num(v):
    return f"{v:g}" if v is not None else ""


def check(d):
    bad = []
    for i, p in enumerate(d["prices"], 1):
        w = f'Price {i} ({p.get("business", "?")}, {p.get("service", "?")})'
        for k in ("service", "business", "place", "low", "unit", "kind", "quote", "url", "read"):
            if p.get(k) in (None, ""):
                bad.append(f"{w}: missing {k}")
        if not str(p.get("url", "")).startswith("http"):
            bad.append(f"{w}: the link has to be a full web address")
        if p.get("kind") not in KINDS:
            bad.append(f"{w}: kind must be one of {', '.join(KINDS)}")
        found = [float(x.replace(",", "")) for x in re.findall(r"\d[\d,]*(?:\.\d+)?", p.get("quote", ""))]
        cents = [x / 100 for x in found] if re.search(r"cent|¢", p.get("quote", ""), re.I) else []
        for k in ("low", "high"):
            if p.get(k) is not None and not any(abs(float(p[k]) - f) < 0.001 for f in found + cents):
                bad.append(f'{w}: {k} price {num(p[k])} is not in the copied words "{p.get("quote")}"')
        if p.get("same_job") is False and not p.get("why_not"):
            bad.append(f"{w}: say why it isn't the same job (why_not)")
    for r in d.get("offers", {}).get("rows", []):
        if not str(r.get("url", "")).startswith("http"):
            bad.append(f'Offer row {r.get("business")}: no link')
    for g in d.get("gaps", []):
        if not g.get("checked"):
            bad.append(f'Gap "{g.get("gap")}": say how many pages you checked')
    return bad


# ---- tiny xlsx writer ----
FONT = ['<font><sz val="11"/><color rgb="FF1A1A1A"/><name val="Arial"/></font>', '<font><b/><sz val="11"/><color rgb="FFFFFFFF"/><name val="Arial"/></font>',
        '<font><b/><sz val="18"/><color rgb="FF1A1A1A"/><name val="Arial"/></font>', '<font><u/><sz val="11"/><color rgb="FF0B57D0"/><name val="Arial"/></font>',
        '<font><b/><sz val="11"/><color rgb="FF1A1A1A"/><name val="Arial"/></font>', '<font><sz val="10"/><color rgb="FF666666"/><name val="Arial"/></font>',
        '<font><b/><sz val="13"/><color rgb="FFB3141A"/><name val="Arial"/></font>']
FILLS = ["none", "gray125", "FF1A1A1A", "FFD3ECD6", "FFF8D3D3", "FFFCEBB6", "FFF5F5F5"]
# name: (font, fill, border, numfmt, wrap)
ST = {"text": (0, 0, 1, 0), "head": (1, 2, 1, 0), "title": (2, 0, 0, 0), "link": (3, 0, 1, 0), "bold": (4, 0, 1, 0), "note": (5, 0, 0, 0), "h2": (6, 0, 0, 0),
      "money": (0, 0, 1, 164), "green": (4, 3, 1, 0), "red": (4, 4, 1, 0), "yellow": (4, 5, 1, 0), "plain": (0, 0, 0, 0), "grey": (0, 6, 1, 0), "num": (0, 0, 1, 1), "cents": (0, 0, 1, 165)}
IDX = {k: i for i, k in enumerate(ST)}


def col(n):
    s = ""
    while n:
        n, r = divmod(n - 1, 26)
        s = chr(65 + r) + s
    return s


def styles():
    xf = "".join(f'<xf numFmtId="{v[3]}" fontId="{v[0]}" fillId="{v[1]}" borderId="{v[2]}" xfId="0" applyNumberFormat="1" applyFont="1" applyFill="1" applyBorder="1" applyAlignment="1">'
                 f'<alignment vertical="top"{"" if k in ("title", "h2", "note", "plain", "money", "cents", "num") else " indent=" + chr(34) + "1" + chr(34) + " horizontal=" + chr(34) + "left" + chr(34)}{"" if k in ("title", "h2", "money", "cents", "num") else " wrapText=" + chr(34) + "1" + chr(34)}/></xf>' for k, v in ST.items())
    fills = "".join(f'<fill><patternFill patternType="{f}"/></fill>' if len(f) < 8 else f'<fill><patternFill patternType="solid"><fgColor rgb="{f}"/><bgColor indexed="64"/></patternFill></fill>' for f in FILLS)
    b = "".join(f'<{s} style="thin"><color rgb="FFD0D0D0"/></{s}>' for s in ("left", "right", "top", "bottom"))
    return ('<?xml version="1.0" encoding="UTF-8" standalone="yes"?><styleSheet xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main">'
            '<numFmts count="2"><numFmt numFmtId="164" formatCode="&quot;$&quot;#,##0"/><numFmt numFmtId="165" formatCode="&quot;$&quot;#,##0.00"/></numFmts>'
            f'<fonts count="{len(FONT)}">{"".join(FONT)}</fonts><fills count="{len(FILLS)}">{fills}</fills>'
            f'<borders count="2"><border><left/><right/><top/><bottom/><diagonal/></border><border>{b}<diagonal/></border></borders>'
            '<cellStyleXfs count="1"><xf numFmtId="0" fontId="0" fillId="0" borderId="0"/></cellStyleXfs>'
            f'<cellXfs count="{len(ST)}">{xf}</cellXfs><cellStyles count="1"><cellStyle name="Normal" xfId="0" builtinId="0"/></cellStyles></styleSheet>')


class Sheet:
    def __init__(self, name, widths, freeze=None, filt=False):
        self.name, self.widths, self.rows, self.links, self.merges, self.freeze, self.filt = name, widths, [], [], [], freeze, filt

    def add(self, cells, h=None, merge=False):
        """cells: list of (value, style) or value. A value starting with '=' is (formula, cached result)."""
        self.rows.append((cells, h))
        if merge:
            self.merges.append(f"A{len(self.rows)}:{col(len(self.widths))}{len(self.rows)}")
        return len(self.rows)

    def xml(self):
        x = ['<?xml version="1.0" encoding="UTF-8" standalone="yes"?><worksheet xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main" xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships">'
             '<sheetPr><pageSetUpPr fitToPage="1"/></sheetPr><sheetViews><sheetView showGridLines="0" workbookViewId="0">'
             + (f'<pane ySplit="{self.freeze}" topLeftCell="A{self.freeze + 1}" activePane="bottomLeft" state="frozen"/>' if self.freeze else "") + "</sheetView></sheetViews><cols>"
             + "".join(f'<col min="{i}" max="{i}" width="{w}" customWidth="1"/>' for i, w in enumerate(self.widths, 1)) + "</cols><sheetData>"]
        for r, (cells, h) in enumerate(self.rows, 1):
            if h is None:  # row height from the longest wrapped cell
                n = 1
                for c, v in enumerate(cells):
                    val = v[0] if isinstance(v, tuple) else v
                    if isinstance(val, str):
                        if isinstance(v, tuple) and v[1] == "link":
                            continue
                        w = sum(self.widths) * 1.05 if len(cells) == 1 else self.widths[c] - 2.5
                        n = max(n, sum(len(textwrap.wrap(t, max(4, int(w)))) or 1 for t in val.split("\n")))
                h = 6 + 14.5 * n
            x.append(f'<row r="{r}" ht="{h:g}" customHeight="1">')
            for c, v in enumerate(cells, 1):
                val, st = v if isinstance(v, tuple) else (v, "text")
                ref, s = f"{col(c)}{r}", IDX[st]
                if isinstance(val, list):
                    f, cached = val
                    t = ' t="str"' if isinstance(cached, str) else ""
                    x.append(f'<c r="{ref}" s="{s}"{t}><f>{escape(f)}</f><v>{escape(str(cached))}</v></c>')
                elif val is None or val == "":
                    x.append(f'<c r="{ref}" s="{s}"/>')
                elif isinstance(val, (int, float)):
                    x.append(f'<c r="{ref}" s="{s}"><v>{val}</v></c>')
                else:
                    if st == "link":
                        self.links.append((ref, val))
                        val = "Open: " + re.sub(r"^https?://(www\.)?", "", val).split("/")[0]
                    x.append(f'<c r="{ref}" s="{s}" t="inlineStr"><is><t xml:space="preserve">{escape(val)}</t></is></c>')
            x.append("</row>")
        x.append("</sheetData>")
        if self.filt:
            x.append(f'<autoFilter ref="A{self.freeze}:{col(len(self.widths))}{len(self.rows)}"/>')
        if self.merges:
            x.append(f'<mergeCells count="{len(self.merges)}">' + "".join(f'<mergeCell ref="{m}"/>' for m in self.merges) + "</mergeCells>")
        if self.links:
            x.append("<hyperlinks>" + "".join(f'<hyperlink ref="{a}" r:id="rId{i}"/>' for i, (a, _) in enumerate(self.links, 1)) + "</hyperlinks>")
        x.append('<pageMargins left="0.4" right="0.4" top="0.5" bottom="0.5" header="0.3" footer="0.3"/><pageSetup orientation="landscape" fitToWidth="1" fitToHeight="0"/></worksheet>')
        return "".join(x)


def save(sheets, path):
    R = "http://schemas.openxmlformats.org/officeDocument/2006/relationships"
    P = "http://schemas.openxmlformats.org/package/2006"
    H = '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
    with zipfile.ZipFile(path, "w", zipfile.ZIP_DEFLATED) as z:
        S = "application/vnd.openxmlformats-officedocument.spreadsheetml"
        z.writestr("[Content_Types].xml", f'{H}<Types xmlns="{P}/content-types"><Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/><Default Extension="xml" ContentType="application/xml"/>'
                   f'<Override PartName="/xl/workbook.xml" ContentType="{S}.sheet.main+xml"/><Override PartName="/xl/styles.xml" ContentType="{S}.styles+xml"/>'
                   + "".join(f'<Override PartName="/xl/worksheets/sheet{i}.xml" ContentType="{S}.worksheet+xml"/>' for i in range(1, len(sheets) + 1)) + "</Types>")
        z.writestr("_rels/.rels", f'{H}<Relationships xmlns="{P}/relationships"><Relationship Id="rId1" Type="{R}/officeDocument" Target="xl/workbook.xml"/></Relationships>')
        names = "".join(f'<definedName name="_xlnm._FilterDatabase" localSheetId="{i}" hidden="1">\'{s.name}\'!$A${s.freeze}:${col(len(s.widths))}${len(s.rows)}</definedName>' for i, s in enumerate(sheets) if s.filt)
        z.writestr("xl/workbook.xml", f'{H}<workbook xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main" xmlns:r="{R}"><sheets>'
                   + "".join(f'<sheet name="{escape(s.name)}" sheetId="{i}" r:id="rId{i}"/>' for i, s in enumerate(sheets, 1)) + "</sheets>" + (f"<definedNames>{names}</definedNames>" if names else "") + '<calcPr calcId="191029" fullCalcOnLoad="1"/></workbook>')
        z.writestr("xl/_rels/workbook.xml.rels", f'{H}<Relationships xmlns="{P}/relationships">' + "".join(f'<Relationship Id="rId{i}" Type="{R}/worksheet" Target="worksheets/sheet{i}.xml"/>' for i in range(1, len(sheets) + 1))
                   + f'<Relationship Id="rId{len(sheets) + 1}" Type="{R}/styles" Target="styles.xml"/></Relationships>')
        z.writestr("xl/styles.xml", styles())
        for i, s in enumerate(sheets, 1):
            z.writestr(f"xl/worksheets/sheet{i}.xml", s.xml())
            if s.links:
                z.writestr(f"xl/worksheets/_rels/sheet{i}.xml.rels", f'{H}<Relationships xmlns="{P}/relationships">' + "".join(
                    f'<Relationship Id="rId{k}" Type="{R}/hyperlink" Target="{escape(u, {chr(34): "&quot;"})}" TargetMode="External"/>' for k, (_, u) in enumerate(s.links, 1)) + "</Relationships>")


def main(src, out):
    d = json.load(open(src, encoding="utf-8"))
    bad = check(d)
    if bad:
        print("NOT BUILT. Fix these first:"); [print(" -", b) for b in bad]; return 1
    yours = d["yours"]
    order = [y["service"] for y in yours]
    prices = sorted(d["prices"], key=lambda p: (order.index(p["service"]) if p["service"] in order else 99, p.get("same_job") is False, p["low"]))
    # every price
    ep = Sheet("Every price", [25, 27, 20, 10, 10, 14, 14, 48, 30, 22, 30], freeze=3, filt=True)
    ep.add([("Every price, with the words from their page", "title")], 28)
    ep.add([("Nothing here is estimated. If a price isn't on this sheet, I didn't find it posted.", "note")], 18, merge=True)
    ep.add([(h, "head") for h in ("Service", "Business", "Place", "Low", "High", "Per", "Kind of price", "What their page says", "Link", "Date read", "Same job as yours?")], 34)
    at = {}
    for p in prices:
        same = p.get("same_job", True)
        st = "cents" if p["low"] % 1 else "money"
        r = ep.add([(p["service"], "bold"), p["business"], p["place"], (p["low"], st), (p.get("high"), "cents" if (p.get("high") or 0) % 1 else "money"), p["unit"], KINDS[p["kind"]],
                    f'"{p["quote"]}"', (p["url"], "link"), p["read"] + ("\n" + p["fresh"] if p.get("fresh") else ""),
                    ("Yes", "green") if same else (f'No. {p["why_not"]}', "grey")])
        at[id(p)] = r
    # you vs them
    vs = Sheet("You vs them", [27, 13, 13, 13, 11, 30, 58], freeze=3)
    vs.add([("Where you're cheap and where you're expensive", "title")], 28)
    vs.add([("Only set prices, 'starts at' prices and ranges for the same job are compared. Coupons are listed on the next tab but not counted.", "note")], 18, merge=True)
    vs.add([(h, "head") for h in ("Service", "Your price", "Lowest posted", "Highest posted", "How many", "Where you are", "What it means")], 34)
    out_rows = []
    for y in yours:
        rows = [p for p in prices if p["service"] == y["service"] and p.get("same_job", True) and p["kind"] in ("fixed", "starting", "range")]
        if rows:
            refs = [f"'Every price'!{c}{at[id(p)]}" for p in rows for c in ("D", "E") if p.get("low" if c == "D" else "high") is not None]
            lo = min(p["low"] for p in rows); hi = max(p.get("high") or p["low"] for p in rows)
        me, n = y.get("price"), len(set(p["business"] for p in rows))
        them = "all of them" if n > 1 else "the only one I found"
        if not rows:
            pos, st = "No matching price found", "grey"
        elif me is None:
            pos, st = "You have no price for this", "yellow"
        elif me < lo:
            pos, st = f"CHEAPER than {them}", "green"
        elif me > hi:
            pos, st = f"HIGHER than {them}", "red"
        elif lo == hi:
            pos, st = "Same", "yellow"
        else:
            pos, st = "In their range", "yellow"
        r = len(vs.rows) + 1
        f = f'IF(B{r}="","You have no price for this",IF(B{r}<C{r},"CHEAPER than {them}",IF(B{r}>D{r},"HIGHER than {them}",IF(C{r}=D{r},"Same","In their range"))))'
        vs.add([(y["service"], "bold"), (me, "money"), ([f"MIN({','.join(refs)})", lo], "money") if rows else ("", "text"), ([f"MAX({','.join(refs)})", hi], "money") if rows else ("", "text"),
                (n, "num"), ([f, pos], st) if rows else (pos, st), y.get("note", "")])
        out_rows.append((y["service"], me, pos, n))
    unit = [p for p in prices if p.get("match_unit")]
    if unit:
        vs.add([""] * 0, 10)
        vs.add([("Same-price point: they charge by the piece, you charge by the job", "h2")], 22)
        vs.add([(h, "head") for h in ("Service", "Your price", "Their price", "Per", "", "Same price at", "What it means")], 20)
        for p in unit:
            me = next((y["price"] for y in yours if y["service"] == p["service"]), None)
            if not me:
                continue
            v = p.get("high") or p["low"]
            c = "E" if p.get("high") else "D"
            r = len(vs.rows) + 1
            q = me / v
            vs.add([(p["service"], "bold"), (me, "money"), ([f"'Every price'!{c}{at[id(p)]}", v], "cents"), p["unit"], "", ([f"ROUND(B{r}/C{r},0)", round(q)], "num"),
                    f'{p["business"]}: bigger than {round(q):,} {p["match_unit"]} and you\'re cheaper. Smaller and they are.'])
    # offers
    of = d.get("offers", {"features": [], "rows": []})
    os_ = Sheet("What they offer", [28] + [19] * len(of["features"]) + [30], freeze=3)
    os_.add([("What each one says they offer", "title")], 28)
    os_.add([("Blank means I didn't see it on the page I read. It doesn't mean they don't do it.", "note")], 18, merge=True)
    os_.add([(h, "head") for h in ["Business"] + of["features"] + ["Link"]], 48)
    if d.get("your_offers"):
        os_.add([(d["business"] + " (you)", "bold")] + [(d["your_offers"].get(k, ""), "yellow" if d["your_offers"].get(k) else "text") for k in of["features"]] + [""])
    for r in of["rows"]:
        os_.add([(r["business"], "bold")] + [(r.get("says", {}).get(k, ""), "text") for k in of["features"]] + [(r["url"], "link")])
    # gaps
    g = Sheet("Gaps", [34, 50, 46, 14], freeze=3)
    g.add([("What nobody posts", "title")], 28)
    g.add([("A gap is only a gap on the pages I read. Ask three customers before you build anything around it.", "note")], 18, merge=True)
    g.add([(h, "head") for h in ("The gap", "How I know", "What you could try", "How sure")], 20)
    for x in d.get("gaps", []):
        g.add([(x["gap"], "bold"), x["evidence"] + f' Pages checked: {x["checked"]}.', x["try"], x["sure"]])
    lo_ = Sheet("Left out", [36, 80, 32], freeze=3)
    lo_.add([("Pages I read and didn't count, and why", "title")], 28)
    lo_.add([("These are the ones that would have made this sheet wrong.", "note")], 18, merge=True)
    lo_.add([(h, "head") for h in ("Business", "Why it's out", "Link")], 20)
    for x in d.get("left_out", []):
        lo_.add([(x["business"], "bold"), x["why"], (x["url"], "link")])
    s = Sheet("Start here", [110])
    s.add([(f'{d["business"]}: what competitors charge', "title")], 30)
    s.add([(d.get("label", "") + (" " if d.get("label") else "") + f'{d["place"]}. Read {d["date"]}.', "note")])
    links = len({p["url"] for p in prices})
    s.add([(f'{len(prices)} posted prices from {len({p["business"] for p in prices})} businesses on {links} pages. Every one has a link. {len(d.get("left_out", []))} pages were read and left out.', "plain")])
    for head, items in (("What I found", d["findings"]), ("Do these, in this order", d["moves"]), ("Check before you rely on it", d["watch"])):
        s.add([("", "plain")], 8)
        s.add([(head, "h2")], 22)
        for i, t in enumerate(items, 1):
            s.add([(f"{i}. {t}", "plain")])
    save([s, vs, ep, os_, g, lo_], out)
    print(f"Saved {out}: {len(prices)} prices, every one linked.")
    for a in out_rows:
        print(f'  {a[0]}: {"$" + num(a[1]) if a[1] else "no price"} -> {a[2]} ({a[3]} compared)')
    return 0


if __name__ == "__main__":
    if len(sys.argv) != 3:
        sys.exit(__doc__)
    sys.exit(main(*sys.argv[1:]))
