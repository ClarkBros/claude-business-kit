"""A very small Excel writer. Python 3 only, nothing to install.

write_xlsx("file.xlsx", [{"name": "Posts", "widths": [12, 40], "rows": [[...], ...],
  "header_row": 1, "freeze": 1, "dropdowns": {"H2:H31": ["To do", "Posted"]}, "landscape": True}])
A cell is text, a number, a date, or {"v": value, "s": style}. Text starting with "=" is a formula
only when the style is "formula". Styles: body, head, title, note, bold, flag, date, formula.
"""
import datetime, math, zipfile
from xml.sax.saxutils import escape

STY = {"body": 0, "head": 1, "title": 2, "note": 3, "bold": 4, "flag": 5, "date": 6, "formula": 7}
STYLES = """<?xml version="1.0" encoding="UTF-8" standalone="yes"?><styleSheet xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main"><numFmts count="1"><numFmt numFmtId="164" formatCode="ddd\\ mmm\\ d"/></numFmts>
<fonts count="5"><font><sz val="12"/><name val="Calibri"/></font><font><b/><sz val="12"/><color rgb="FFFFFFFF"/><name val="Calibri"/></font><font><b/><sz val="20"/><name val="Calibri"/></font><font><sz val="11"/><color rgb="FF5C5C5C"/><name val="Calibri"/></font><font><b/><sz val="12"/><name val="Calibri"/></font></fonts>
<fills count="4"><fill><patternFill patternType="none"/></fill><fill><patternFill patternType="gray125"/></fill><fill><patternFill patternType="solid"><fgColor rgb="FF161616"/></patternFill></fill><fill><patternFill patternType="solid"><fgColor rgb="FFFFF0A8"/></patternFill></fill></fills>
<borders count="2"><border/><border><left/><right/><top/><bottom style="thin"><color rgb="FFD9D9D9"/></bottom><diagonal/></border></borders><cellStyleXfs count="1"><xf/></cellStyleXfs>
<cellXfs count="8">%s</cellXfs><cellStyles count="1"><cellStyle name="Normal" xfId="0" builtinId="0"/></cellStyles></styleSheet>""" % "".join(
    '<xf numFmtId="%d" fontId="%d" fillId="%d" borderId="%d" applyNumberFormat="1" applyFont="1" applyFill="1" applyBorder="1" applyAlignment="1"><alignment vertical="top" horizontal="left" indent="1" wrapText="%d"/></xf>' % x
    for x in [(0,0,0,1,1),(0,1,2,0,1),(0,2,0,0,0),(0,3,0,0,0),(0,4,0,1,1),(0,0,3,1,1),(164,4,0,1,1),(0,4,0,1,1)])

def col(n):
    s = ""
    while n: n, r = divmod(n - 1, 26); s = chr(65 + r) + s
    return s

def _lines(v, width):
    return sum(max(1, math.ceil(len(p) * 1.08 / max(width - 3, 4))) for p in str(v).split("\n"))

def _sheet(sh):
    w, rows = sh["widths"], []
    for r, row in enumerate(sh["rows"], 1):
        cells, tall = [], 1
        for c, cell in enumerate(row, 1):
            if cell is None or cell == "": continue
            v, s = (cell["v"], cell.get("s", "body")) if isinstance(cell, dict) else (cell, "head" if r == sh.get("header_row") else "body")
            ref = "%s%d" % (col(c), r)
            if isinstance(v, (datetime.date, datetime.datetime)):
                n = (datetime.date(v.year, v.month, v.day) - datetime.date(1899, 12, 30)).days
                cells.append('<c r="%s" s="%d"><v>%d</v></c>' % (ref, STY["date"], n))
            elif s == "formula": cells.append('<c r="%s" s="7"><f>%s</f></c>' % (ref, escape(str(v).lstrip("="))))
            elif isinstance(v, (int, float)): cells.append('<c r="%s" s="%d"><v>%s</v></c>' % (ref, STY[s], v))
            else:
                cells.append('<c r="%s" s="%d" t="inlineStr"><is><t xml:space="preserve">%s</t></is></c>' % (ref, STY[s], escape(str(v))))
                if s not in ("title", "note"): tall = max(tall, _lines(v, w[c - 1]))
                if s == "title": tall = max(tall, 1.8)
        rows.append('<row r="%d" ht="%s" customHeight="1">%s</row>' % (r, min(409, round(tall * 16.5 + 7, 1)), "".join(cells)))
    x = '<?xml version="1.0" encoding="UTF-8" standalone="yes"?><worksheet xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main"><sheetPr><pageSetUpPr fitToPage="1"/></sheetPr><sheetViews><sheetView workbookViewId="0" showGridLines="0">'
    if sh.get("freeze"): x += '<pane ySplit="%d" topLeftCell="A%d" activePane="bottomLeft" state="frozen"/>' % (sh["freeze"], sh["freeze"] + 1)
    x += "</sheetView></sheetViews><cols>%s</cols><sheetData>%s</sheetData>" % ("".join('<col min="%d" max="%d" width="%s" customWidth="1"/>' % (i, i, n) for i, n in enumerate(w, 1)), "".join(rows))
    dd = sh.get("dropdowns") or {}
    if dd: x += '<dataValidations count="%d">%s</dataValidations>' % (len(dd), "".join('<dataValidation type="list" allowBlank="1" showErrorMessage="1" sqref="%s"><formula1>"%s"</formula1></dataValidation>' % (k, escape(",".join(v))) for k, v in dd.items()))
    return x + '<pageMargins left="0.4" right="0.4" top="0.5" bottom="0.5" header="0.3" footer="0.3"/><pageSetup orientation="%s" fitToWidth="1" fitToHeight="0"/></worksheet>' % ("landscape" if sh.get("landscape", True) else "portrait")

def write_xlsx(path, sheets):
    R = "http://schemas.openxmlformats.org/officeDocument/2006/relationships"; P = "http://schemas.openxmlformats.org/package/2006/"
    H = '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'; n = range(1, len(sheets) + 1); M = "application/vnd.openxmlformats-officedocument.spreadsheetml."
    with zipfile.ZipFile(path, "w", zipfile.ZIP_DEFLATED) as z:
        z.writestr("[Content_Types].xml", H + '<Types xmlns="%scontent-types"><Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/><Default Extension="xml" ContentType="application/xml"/><Override PartName="/xl/workbook.xml" ContentType="%ssheet.main+xml"/><Override PartName="/xl/styles.xml" ContentType="%sstyles+xml"/>%s</Types>' % (P, M, M, "".join('<Override PartName="/xl/worksheets/sheet%d.xml" ContentType="%sworksheet+xml"/>' % (i, M) for i in n)))
        z.writestr("_rels/.rels", H + '<Relationships xmlns="%srelationships"><Relationship Id="rId1" Type="%s/officeDocument" Target="xl/workbook.xml"/></Relationships>' % (P, R))
        z.writestr("xl/workbook.xml", H + '<workbook xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main" xmlns:r="%s"><sheets>%s</sheets><calcPr calcId="191029" fullCalcOnLoad="1"/></workbook>' % (R, "".join('<sheet name="%s" sheetId="%d" r:id="rId%d"/>' % (escape(s["name"][:31], {'"': "&quot;"}), i, i) for i, s in enumerate(sheets, 1))))
        z.writestr("xl/_rels/workbook.xml.rels", H + '<Relationships xmlns="%srelationships">%s<Relationship Id="rId%d" Type="%s/styles" Target="styles.xml"/></Relationships>' % (P, "".join('<Relationship Id="rId%d" Type="%s/worksheet" Target="worksheets/sheet%d.xml"/>' % (i, R, i) for i in n), len(sheets) + 1, R))
        z.writestr("xl/styles.xml", STYLES)
        for i, s in enumerate(sheets, 1): z.writestr("xl/worksheets/sheet%d.xml" % i, _sheet(s))
