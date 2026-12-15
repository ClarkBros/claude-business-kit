"""A small Excel writer using only the standard library. Live formulas, frozen headers, filters."""
import re, zipfile
from datetime import date
from xml.sax.saxutils import escape
def col(i):
    s = ""
    while True:
        s = chr(65 + i % 26) + s; i = i // 26 - 1
        if i < 0: return s
def t(s): return escape(re.sub(r"[\x00-\x08\x0b\x0c\x0e-\x1f]", "", str(s)), {'"': "&quot;"})
# styles: 0 text, 1 header, 2 money, 3 date, 4 big, 5 wrap, 6 spare, 7 bold money, 8 bold
STYLES = """<styleSheet xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main"><numFmts count="2"><numFmt numFmtId="164" formatCode="&quot;$&quot;#,##0.00;[Red]-&quot;$&quot;#,##0.00"/><numFmt numFmtId="165" formatCode="mmm d, yyyy"/></numFmts>
<fonts count="4"><font><sz val="11"/><name val="Arial"/></font><font><b/><sz val="11"/><color rgb="FFFFFFFF"/><name val="Arial"/></font><font><b/><sz val="18"/><name val="Arial"/></font><font><b/><sz val="11"/><name val="Arial"/></font></fonts>
<fills count="3"><fill><patternFill patternType="none"/></fill><fill><patternFill patternType="gray125"/></fill><fill><patternFill patternType="solid"><fgColor rgb="FFD4181F"/></patternFill></fill></fills>
<borders count="2"><border><left/><right/><top/><bottom/><diagonal/></border><border><left/><right/><top/><bottom style="thin"><color rgb="FFDDDDDD"/></bottom><diagonal/></border></borders><cellStyleXfs count="1"><xf numFmtId="0" fontId="0" fillId="0" borderId="0"/></cellStyleXfs><cellXfs count="9">
<xf numFmtId="0" fontId="0" fillId="0" borderId="1" xfId="0" applyAlignment="1"><alignment vertical="top"/></xf><xf numFmtId="0" fontId="1" fillId="2" borderId="0" xfId="0" applyFont="1" applyFill="1" applyAlignment="1"><alignment vertical="center" wrapText="1"/></xf>
<xf numFmtId="164" fontId="0" fillId="0" borderId="1" xfId="0" applyNumberFormat="1" applyAlignment="1"><alignment vertical="top"/></xf><xf numFmtId="165" fontId="0" fillId="0" borderId="1" xfId="0" applyNumberFormat="1" applyAlignment="1"><alignment horizontal="left" vertical="top"/></xf><xf numFmtId="0" fontId="2" fillId="0" borderId="0" xfId="0" applyFont="1"/>
<xf numFmtId="0" fontId="0" fillId="0" borderId="1" xfId="0" applyAlignment="1"><alignment vertical="top" wrapText="1"/></xf><xf numFmtId="0" fontId="0" fillId="0" borderId="0" xfId="0"/><xf numFmtId="164" fontId="3" fillId="0" borderId="1" xfId="0" applyNumberFormat="1" applyFont="1"/><xf numFmtId="0" fontId="3" fillId="0" borderId="0" xfId="0" applyFont="1"/></cellXfs><cellStyles count="1"><cellStyle name="Normal" xfId="0" builtinId="0"/></cellStyles></styleSheet>"""
def cell(r, c, v):
    ref = "%s%d" % (col(c), r); st = 0; f = None
    if isinstance(v, tuple): v, st = v
    if isinstance(v, dict): f, v = v["f"], v["v"]
    if v is None or v == "": return ""
    if isinstance(v, date): return '<c r="%s" s="3"><v>%d</v></c>' % (ref, (v - date(1899, 12, 30)).days)
    if isinstance(v, (int, float)): return '<c r="%s" s="%d">%s<v>%s</v></c>' % (ref, st, "<f>%s</f>" % t(f) if f else "", round(v, 6))
    return '<c r="%s" s="%d" t="inlineStr"><is><t xml:space="preserve">%s</t></is></c>' % (ref, st, t(v))
def save(path, sheets):
    """sheets: list of (name, widths, rows, header row number or 0)"""
    ns = 'xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main"'; head = '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'; n = len(sheets)
    pk = "http://schemas.openxmlformats.org/package/2006/"; od = "http://schemas.openxmlformats.org/officeDocument/2006/relationships"; ct = "application/vnd.openxmlformats-officedocument.spreadsheetml."
    with zipfile.ZipFile(path, "w", zipfile.ZIP_DEFLATED) as z:
        z.writestr("[Content_Types].xml", head + '<Types xmlns="%scontent-types"><Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/><Default Extension="xml" ContentType="application/xml"/><Override PartName="/xl/workbook.xml" ContentType="%ssheet.main+xml"/><Override PartName="/xl/styles.xml" ContentType="%sstyles+xml"/>' % (pk, ct, ct) + "".join('<Override PartName="/xl/worksheets/sheet%d.xml" ContentType="%sworksheet+xml"/>' % (i + 1, ct) for i in range(n)) + "</Types>")
        z.writestr("_rels/.rels", head + '<Relationships xmlns="%srelationships"><Relationship Id="rId1" Type="%s/officeDocument" Target="xl/workbook.xml"/></Relationships>' % (pk, od))
        names = "".join('<definedName name="_xlnm._FilterDatabase" localSheetId="%d" hidden="1">\'%s\'!$A$%d:$%s$%d</definedName>' % (i, t(s[0]), s[3], col(len(s[1]) - 1), len(s[2])) for i, s in enumerate(sheets) if s[3])
        z.writestr("xl/workbook.xml", head + '<workbook %s xmlns:r="%s"><sheets>' % (ns, od) + "".join('<sheet name="%s" sheetId="%d" r:id="rId%d"/>' % (t(s[0]), i + 1, i + 1) for i, s in enumerate(sheets)) + '</sheets><definedNames>%s</definedNames><calcPr calcId="191029" fullCalcOnLoad="1"/></workbook>' % names)
        z.writestr("xl/_rels/workbook.xml.rels", head + '<Relationships xmlns="%srelationships">' % pk + "".join('<Relationship Id="rId%d" Type="%s/worksheet" Target="worksheets/sheet%d.xml"/>' % (i + 1, od, i + 1) for i in range(n)) + '<Relationship Id="rId%d" Type="%s/styles" Target="styles.xml"/></Relationships>' % (n + 1, od))
        z.writestr("xl/styles.xml", head + STYLES)
        for i, (name, widths, rows, hdr) in enumerate(sheets):
            pane = '<pane ySplit="%d" topLeftCell="A%d" activePane="bottomLeft" state="frozen"/>' % (hdr, hdr + 1) if hdr else ""
            z.writestr("xl/worksheets/sheet%d.xml" % (i + 1), head + '<worksheet %s><sheetViews><sheetView showGridLines="0" workbookViewId="0"%s>%s</sheetView></sheetViews><cols>' % (ns, ' tabSelected="1"' if i == 0 else "", pane) + "".join('<col min="%d" max="%d" width="%s" customWidth="1"/>' % (j + 1, j + 1, w) for j, w in enumerate(widths)) + "</cols><sheetData>" + "".join('<row r="%d">%s</row>' % (k + 1, "".join(cell(k + 1, j, v) for j, v in enumerate(row))) for k, row in enumerate(rows)) + "</sheetData>" + ('<autoFilter ref="A%d:%s%d"/>' % (hdr, col(len(widths) - 1), max(len(rows), hdr)) if hdr else "") + '<pageSetup orientation="landscape"/></worksheet>')

CHECKS = {1: "Subscriptions", 2: "Probably forgotten", 3: "Charged twice", 4: "Price went up", 5: "Trial became paid", 6: "Two doing one job", 7: "Yearly renewal coming", 8: "Bank fees", 9: "Interest and late fees", 10: "Refund owed", 11: "Personal and business mixed", 12: "Income that stopped", 14: "Due in 14 days"}
def workbook(path, r):
    from finder import nice
    H = lambda *a: [(x, 1) for x in a]; F = r["findings"]; m = lambda v: (v, 2); fx = lambda f, v, s=2: ({"f": f, "v": v}, s)
    tx = [H("Date", "What the bank wrote", "What it is", "Category", "Business or personal", "Money in", "Money out", "Marked as")]
    for x in r["rows"]: tx.append([x["date"], x["desc"], x["name"], x["category"], x["side"], m(x["amount"]) if x["amount"] > 0 else "", m(-x["amount"]) if x["amount"] < 0 else "", ", ".join(x["flags"])])
    end = len(tx); S = "'Every transaction'!"; o, b = {}, {}
    for x in r["rows"]: d = o if x["amount"] < 0 else b; d[x["category"]] = round(d.get(x["category"], 0) + abs(x["amount"]), 2)
    ct = [H("Category", "Money out", "Money back", "Net", "Per month")]
    for i, c in enumerate(sorted({*o, *b} - {""}, key=lambda c: -o.get(c, 0)), 2):
        u, v = o.get(c, 0), b.get(c, 0); ct.append([c, fx("SUMIFS(%sG$2:G$%d,%sD$2:D$%d,A%d)" % (S, end, S, end, i), u), fx("SUMIFS(%sF$2:F$%d,%sD$2:D$%d,A%d)" % (S, end, S, end, i), v), fx("B%d-C%d" % (i, i), round(u - v, 2)), fx("D%d/%s" % (i, r["months"]), round((u - v) / r["months"], 2))])
    ct += [[], ["Change a category on the Every transaction sheet and these totals follow."], ["Money in and Moved between accounts are listed so nothing is hidden. They are not spending."]]
    sb = [H("Subscription", "How it shows on your statement", "Last charged", "Amount", "How often", "Cost a year", "How sure", "Keep or cancel?", "How to cancel")]
    for f in F[1]: sb.append([f["name"], f["billed_as"], f["date"], m(f["amount"]), f["per"], m(f["year"]) if f["year"] else "", f["sure"], "", (f["cancel"], 5)])
    if len(sb) > 1: sb.append([("Total", 8), "", "", "", "", fx("SUM(F2:F%d)" % len(sb), r["subs_total"], 7)])
    fi = [H("Check", "Name", "Date", "Amount", "A year", "How sure", "What we saw", "How it shows on your statement")]
    for n, name in CHECKS.items():
        for f in F[n]: fi.append(["%d. %s" % (n, name), f["name"], f["date"], m(f["amount"]), m(f["year"]) if f.get("year") else "", f["sure"], (f.get("note", ""), 5), f.get("billed_as", "")])
    st = [[("Money finder", 4)], [("%s to %s, %d lines" % (nice(r["start"]), nice(r["end"]), r["count"]), 6)], []]
    for head, cl, items, total, last in (("What could stop leaking", "A year", r["tally"], r["year"], "Up to, a year"), ("Money to ask for back, once", "Amount", r["once"], r["back"], "Ask for back")):
        st.append(H(head, cl)); a = len(st) + 1; st += [[k, m(v)] for k, v in items] or [["Nothing found", m(0)]]; st.append([(last, 8), fx("SUM(B%d:B%d)" % (a, len(st)), total, 7)]); st.append([])
    st += [["Money in", m(r["total_in"])], ["Money out, after refunds", m(r["total_out"])], [], [("This is a sorting tool, not tax or financial advice. Anything marked Check this needs your eyes.", 6)]]
    save(path, [("Start here", [44, 18], st, 0), ("Every transaction", [14, 48, 30, 26, 18, 14, 14, 30], tx, 1), ("Subscriptions", [30, 40, 14, 12, 15, 14, 12, 16, 60], sb, 1), ("Findings", [28, 32, 14, 12, 12, 12, 70, 44], fi, 1), ("Where it goes", [30, 16, 14, 16, 14], ct, 1)])
