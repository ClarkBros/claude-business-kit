#!/usr/bin/env python3
"""Turn proposal.json into a Word proposal (.docx) with a good / better / best table.

  python3 make_proposal.py proposal.json --out proposal.docx
  python3 make_proposal.py --blank > proposal.json      (prints an empty one to fill in)

The script does the adding. If a price you typed does not match its parts, it stops.
Python 3 standard library only.
"""
import argparse
import json
import re
import sys
import zipfile
from decimal import Decimal
from xml.sax.saxutils import escape

BLANK = {
    "business": {"name": "", "owner": "", "phone": "", "email": "", "license_or_insurance": ""},
    "customer": "", "job_title": "", "address": "", "date": "", "good_until": "",
    "what_you_told_me": ["their problem in their own words", "what they want it to be like after"],
    "options": [
        {"name": "Good", "best_for": "", "time": "", "items": [{"what": "", "qty": 1, "each": 0}], "price": None},
        {"name": "Better", "best_for": "", "time": "", "items": [{"what": "", "qty": 1, "each": 0}], "price": None},
        {"name": "Best", "best_for": "", "time": "", "items": [{"what": "", "qty": 1, "each": 0}], "price": None}],
    "compare": [{"what": "", "values": ["yes", "yes", "yes"]}],
    "my_pick": "Better", "why_my_pick": "",
    "how_the_work_goes": ["each step, in order"],
    "not_included": [""], "timeline": [{"when": "", "what": ""}], "need_from_you": [""],
    "payment": "", "deposit_percent": 0, "sales_tax_note": "", "promise": "", "changes": "", "next_step": ""}

RED, INK, GREY, PALE = "B0121A", "222222", "666666", "F4F4F4"


def money(v):
    v = Decimal(str(v)).quantize(Decimal("0.01"))
    return "${:,.0f}".format(v) if v == v.to_integral_value() else "${:,.2f}".format(v)


def run(text, b=False, size=11, color=INK):
    """**bold** inside text works. Anything in [brackets] is marked yellow so it cannot be missed."""
    out = []
    for part in re.split(r"(\*\*.+?\*\*|\[[^\]]+\])", str(text)):
        if not part:
            continue
        bold, mark = b, ""
        if part.startswith("**"):
            part, bold = part[2:-2], True
        elif part.startswith("["):
            mark = '<w:highlight w:val="yellow"/>'
        out.append('<w:r><w:rPr>%s<w:color w:val="%s"/><w:sz w:val="%d"/>%s</w:rPr><w:t xml:space="preserve">%s</w:t></w:r>'
                   % ("<w:b/>" if bold else "", color, int(size * 2), mark, escape(part)))
    return "".join(out)


def para(text="", b=False, size=11, color=INK, after=120, before=0, align="", style="", keep=False):
    return '<w:p><w:pPr>%s%s<w:spacing w:before="%d" w:after="%d"/>%s</w:pPr>%s</w:p>' % (
        '<w:pStyle w:val="%s"/>' % style if style else "", "<w:keepNext/>" if keep else "", before, after,
        '<w:jc w:val="%s"/>' % align if align else "", run(text, b, size, color) if text else "")


def head(text):
    return para(text, True, 14, INK, 80, 260, style="Heading1", keep=True)


def bullets(items, num=1):
    return "".join('<w:p><w:pPr><w:numPr><w:ilvl w:val="0"/><w:numId w:val="%d"/></w:numPr><w:spacing w:after="60"/>'
                   '</w:pPr>%s</w:p>' % (num, run(i)) for i in items if str(i).strip())


def cell(paras, width, fill="", edge=""):
    shade = '<w:shd w:val="clear" w:color="auto" w:fill="%s"/>' % fill if fill else ""
    border = "<w:tcBorders>%s</w:tcBorders>" % "".join(
        '<w:%s w:val="single" w:sz="12" w:space="0" w:color="%s"/>' % (s, RED) for s in edge.split()) if edge else ""
    return '<w:tc><w:tcPr><w:tcW w:w="%d" w:type="dxa"/>%s%s<w:vAlign w:val="center"/></w:tcPr>%s</w:tc>' % (
        width, border, shade, paras)


def table(rows, widths, header=True):
    line = '<w:%s w:val="single" w:sz="4" w:color="CCCCCC"/>'
    x = ['<w:tbl><w:tblPr><w:tblW w:w="%d" w:type="dxa"/><w:tblBorders>%s</w:tblBorders><w:tblLayout w:type="fixed"/>'
         '<w:tblCellMar><w:top w:w="70" w:type="dxa"/><w:left w:w="110" w:type="dxa"/><w:bottom w:w="70" w:type="dxa"/>'
         '<w:right w:w="110" w:type="dxa"/></w:tblCellMar></w:tblPr><w:tblGrid>%s</w:tblGrid>' % (
             sum(widths), line % "top" + line % "bottom" + line % "insideH",
             "".join('<w:gridCol w:w="%d"/>' % w for w in widths))]
    for i, r in enumerate(rows):
        x.append('<w:tr><w:trPr><w:cantSplit/>%s</w:trPr>%s</w:tr>' % (
            "<w:tblHeader/>" if header and i == 0 else "", "".join(r)))
    return "".join(x) + "</w:tbl>" + para(after=60, size=4)


def check(d):
    stop, warn = [], []
    if not 2 <= len(d.get("options", [])) <= 3:
        stop.append("Give 2 or 3 options.")
    totals = []
    for o in d.get("options", []):
        t = sum(Decimal(str(i.get("qty", 1))) * Decimal(str(i["each"])) for i in o["items"])
        if o.get("price") not in (None, "") and Decimal(str(o["price"])) != t:
            stop.append("%s: the parts add up to %s but the price says %s." % (o["name"], money(t), money(o["price"])))
        if t <= 0:
            stop.append("%s has no price. Ask the owner. Never make one up." % o["name"])
        totals.append(t)
    if totals != sorted(totals) or len(set(totals)) != len(totals):
        stop.append("Each option should cost more than the one before it: " + ", ".join(money(t) for t in totals))
    elif len(totals) == 3 and totals[0] and totals[2] / totals[0] > 4:
        warn.append("Best is more than 4 times Good. They may look like different jobs.")
    for r in d.get("compare", []):
        if len(r["values"]) != len(totals):
            stop.append("Compare row %r needs %d values." % (r["what"], len(totals)))
    if d.get("my_pick") not in [o["name"] for o in d.get("options", [])]:
        stop.append("my_pick has to be one of the option names.")
    for k in ("customer", "what_you_told_me", "not_included", "timeline", "next_step", "good_until", "payment"):
        v = d.get(k)
        if not v or v == [""]:
            stop.append("'%s' is empty. Fill it in, or put the missing fact in [brackets]." % k)
    return totals, stop, warn


def build(d, totals):
    b = d["business"]
    W = 10080
    n = len(totals)
    first = 3120 if n == 3 else 3780
    w = [first] + [(W - first) // n] * n
    pick = [o["name"] for o in d["options"]].index(d["my_pick"])
    edge = lambda i: "left right" if i == pick else "left" if i == pick + 1 else ""
    body = [para(b["name"], True, 12, RED, 0), para(d["job_title"], True, 24, INK, 60, 40, style="Title")]
    body.append(para("For %s%s" % (d["customer"], ". " + d["address"] if d.get("address") else ""), size=12, after=0))
    body.append(para("%s. Good until %s." % (d["date"], d["good_until"]), size=10, color=GREY, after=160))
    body += [head("What you told me"), bullets(d["what_you_told_me"]), head("Your options")]
    rows = [[cell(para("", after=0), w[0])] + [cell(
        (para("MY PICK", True, 8, RED, 0, align="center") if i == pick else "") +
        para(o["name"], True, 14, INK, 0, align="center") + para(money(totals[i]), True, 16, INK, 0, align="center") +
        para(o.get("best_for", ""), False, 9, GREY, 0, align="center"), w[i + 1], "FBE9EA" if i == pick else PALE, edge(i)) for i, o in enumerate(d["options"])]]
    for r in d["compare"]:
        vals = []
        for i, v in enumerate(r["values"]):
            low = str(v).lower()
            t, c, bold = ("Yes", INK, True) if low == "yes" else ("No", "999999", False) if low == "no" else (v, INK, False)
            vals.append(cell(para(t, bold, 10, c, 0, align="center"), w[i + 1], edge=edge(i)))
        rows.append([cell(para(r["what"], size=10, after=0), w[0])] + vals)
    if any(o.get("time") for o in d["options"]):
        rows.append([cell(para("How long it takes", size=10, after=0), w[0])] + [cell(
            para(o.get("time", ""), size=10, after=0, align="center"), w[i + 1], edge=edge(i))
            for i, o in enumerate(d["options"])])
    body.append(table(rows, w))
    body.append(para("**I'd go with %s.** %s" % (d["my_pick"], d["why_my_pick"])))
    body.append(head("What makes up each price"))
    names = [o["name"] for o in d["options"]]
    mw = [10080 - 2300 - 1250 * n, 2300] + [1250] * n
    rows = [[cell(para(t, True, 10, "FFFFFF", 0, align="right" if c > 1 else ""), mw[c], INK)
             for c, t in enumerate(["What", "How it adds up"] + names)]]
    seen = []
    for o in d["options"]:
        for i in o["items"]:
            k = (i["what"], Decimal(str(i.get("qty", 1))), Decimal(str(i["each"])))
            if k not in seen:
                seen.append(k)
    for k in seen:
        row = [k[0], "%s x %s" % (k[1], money(k[2])) if k[1] != 1 else "one price"]
        for o in d["options"]:
            has = sum(1 for i in o["items"] if (i["what"], Decimal(str(i.get("qty", 1))), Decimal(str(i["each"]))) == k)
            row.append(money(k[1] * k[2] * has) if has else "-")
        rows.append([cell(para(v, size=10, after=0, align="right" if c > 1 else ""), mw[c]) for c, v in enumerate(row)])
    rows.append([cell(para(v, True, 11, INK, 0, align="right" if c > 1 else ""), mw[c], PALE)
                 for c, v in enumerate(["Total", ""] + [money(t) for t in totals])])
    body.append(table(rows, mw))
    if d.get("sales_tax_note"):
        body.append(para(d["sales_tax_note"], size=10, color=GREY))
    if d.get("how_the_work_goes"):
        body += [head("How the work goes"), bullets(d["how_the_work_goes"], 2)]
    body += [head("What's not included"), bullets(d["not_included"]), head("Timeline")]
    body.append(table([[cell(para(t["when"], True, 10, INK, 0), 2700), cell(para(t["what"], size=10, after=0), 7380)]
                       for t in d["timeline"]], [2700, 7380], header=False))
    if [x for x in d.get("need_from_you", []) if x]:
        body += [head("What I need from you"), bullets(d["need_from_you"])]
    body += [head("Paying"), para(d["payment"])]
    dep = Decimal(str(d.get("deposit_percent") or 0))
    if dep:
        body.append(para("Deposit to hold the date (%s%%): " % dep + ", ".join("%s %s" % (
            o["name"], money((t * dep / 100).quantize(Decimal("0.01")))) for o, t in zip(d["options"], totals)) + "."))
    for k, t in (("promise", "My promise"), ("changes", "If something changes")):
        if d.get(k):
            body += [head(t), para(d[k])]
    body += [head("Next step"), para(d["next_step"], True, 12)]
    body.append(para("I'm going with:   " + "      ".join("☐ %s, %s" % (o["name"], money(t)) for o, t in zip(
        d["options"], totals)), before=160, after=240, keep=True))
    body.append(para("Name ______________________________     Signed ______________________________     Date ______________",
                     size=9, after=200, keep=True))
    body.append(para("  |  ".join(x for x in (b.get("owner"), b["name"], b.get("phone"), b.get("email"),
                                              b.get("license_or_insurance")) if x), size=9, color=GREY, after=0))
    return "".join(body)


def save(path, body, title):
    W = 'xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main"'
    R = "http://schemas.openxmlformats.org/officeDocument/2006/relationships"
    X = '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
    P = "application/vnd.openxmlformats-officedocument.wordprocessingml."
    lvl = ('<w:abstractNum w:abstractNumId="%d"><w:multiLevelType w:val="singleLevel"/><w:lvl w:ilvl="0"><w:start w:val="1"/>'
           '<w:numFmt w:val="%s"/><w:lvlText w:val="%s"/><w:lvlJc w:val="left"/><w:pPr><w:ind w:left="400" w:hanging="280"/>'
           '</w:pPr></w:lvl></w:abstractNum>')
    with zipfile.ZipFile(path, "w", zipfile.ZIP_DEFLATED) as z:
        z.writestr("[Content_Types].xml", X + '<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">'
                   '<Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/>'
                   '<Default Extension="xml" ContentType="application/xml"/>' + "".join(
                       '<Override PartName="/word/%s.xml" ContentType="%s%s+xml"/>' % (f, P, t) for f, t in (
                           ("document", "document.main"), ("styles", "styles"), ("numbering", "numbering"),
                           ("footer1", "footer"))) + '<Override PartName="/docProps/core.xml" ContentType='
                   '"application/vnd.openxmlformats-package.core-properties+xml"/></Types>')
        z.writestr("_rels/.rels", X + '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
                   '<Relationship Id="rId1" Type="%s/officeDocument" Target="word/document.xml"/><Relationship Id="rId2" '
                   'Type="http://schemas.openxmlformats.org/package/2006/relationships/metadata/core-properties" '
                   'Target="docProps/core.xml"/></Relationships>' % R)
        z.writestr("docProps/core.xml", X + '<cp:coreProperties xmlns:cp="http://schemas.openxmlformats.org/package/2006/'
                   'metadata/core-properties" xmlns:dc="http://purl.org/dc/elements/1.1/"><dc:title>%s</dc:title>'
                   '</cp:coreProperties>' % escape(title))
        z.writestr("word/_rels/document.xml.rels", X + '<Relationships xmlns="http://schemas.openxmlformats.org/package/'
                   '2006/relationships">' + "".join('<Relationship Id="rId%d" Type="%s/%s" Target="%s.xml"/>' % (
                       i, R, t, f) for i, (t, f) in enumerate((("styles", "styles"), ("numbering", "numbering"),
                                                               ("footer", "footer1")), 1)) + "</Relationships>")
        z.writestr("word/numbering.xml", X + "<w:numbering %s>%s%s" % (W, lvl % (1, "bullet", "•"),
                   lvl % (2, "decimal", "%1.")) + '<w:num w:numId="1"><w:abstractNumId w:val="1"/></w:num>'
                   '<w:num w:numId="2"><w:abstractNumId w:val="2"/></w:num></w:numbering>')
        z.writestr("word/styles.xml", X + '<w:styles %s><w:docDefaults><w:rPrDefault><w:rPr><w:rFonts w:ascii="Calibri" '
                   'w:hAnsi="Calibri" w:cs="Calibri"/><w:sz w:val="22"/></w:rPr></w:rPrDefault></w:docDefaults>'
                   '<w:style w:type="paragraph" w:default="1" w:styleId="Normal"><w:name w:val="Normal"/></w:style>'
                   '<w:style w:type="paragraph" w:styleId="Title"><w:name w:val="Title"/><w:basedOn w:val="Normal"/></w:style>'
                   '<w:style w:type="paragraph" w:styleId="Heading1"><w:name w:val="heading 1"/><w:basedOn w:val="Normal"/>'
                   '<w:pPr><w:outlineLvl w:val="0"/></w:pPr></w:style></w:styles>' % W)
        z.writestr("word/footer1.xml", X + '<w:ftr %s><w:p><w:pPr><w:jc w:val="right"/></w:pPr>%s<w:r><w:rPr><w:sz w:val="16"/>'
                   '</w:rPr><w:fldChar w:fldCharType="begin"/></w:r><w:r><w:rPr><w:sz w:val="16"/></w:rPr><w:instrText>PAGE'
                   '</w:instrText></w:r><w:r><w:fldChar w:fldCharType="end"/></w:r></w:p></w:ftr>' % (
                       W, run("Page ", size=8, color=GREY)))
        z.writestr("word/document.xml", X + '<w:document %s xmlns:r="%s"><w:body>%s<w:sectPr><w:footerReference '
                   'w:type="default" r:id="rId3"/><w:pgSz w:w="12240" w:h="15840"/><w:pgMar w:top="1000" w:right="1080" '
                   'w:bottom="900" w:left="1080" w:header="500" w:footer="500" w:gutter="0"/></w:sectPr></w:body>'
                   '</w:document>' % (W, R, body))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("json", nargs="?")
    ap.add_argument("--out", default="proposal.docx")
    ap.add_argument("--blank", action="store_true")
    a = ap.parse_args()
    if a.blank or not a.json:
        print(json.dumps(BLANK, indent=2))
        return
    with open(a.json, encoding="utf-8") as f:
        d = json.load(f)
    totals, stop, warn = check(d)
    if stop:
        sys.exit("STOP. Fix these first:\n- " + "\n- ".join(stop))
    save(a.out, build(d, totals), d["job_title"])
    print("Saved", a.out)
    for o, t in zip(d["options"], totals):
        print("  %s: %s" % (o["name"], money(t)))
    for x in warn:
        print("LOOK:", x)
    left = sorted(set(re.findall(r"\[[^\]]+\]", json.dumps(
        {k: v for k, v in d.items()}, ensure_ascii=False)[1:-1].replace('["', '"').replace('"]', '"'))))
    left = [x for x in left if '"' not in x]
    print("Still to fill in (yellow in the file):", ", ".join(left) if left else "nothing")


if __name__ == "__main__":
    main()
