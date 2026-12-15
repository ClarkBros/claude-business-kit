"""Tiny Excel writer. Python 3 standard library only, so it runs anywhere.

Cells can be: None, text, a number, a datetime.date, or a dict
{"v": value, "f": "SUM(A1:A3)", "s": "style name"}.
A formula keeps its worked-out value too, so previews show numbers.
"""
import datetime
import zipfile
from xml.sax.saxutils import escape

MONEY = '"$"#,##0.00;[Red]\\-"$"#,##0.00;"-"'
# name: (bold, color, size, fill, number format, wrap, top border)
STYLES = {
    "plain": (0, "222222", 11, None, None, 0, 0),
    "wrap": (0, "222222", 11, None, None, 1, 0),
    "title": (1, "111111", 18, None, None, 0, 0),
    "note": (0, "666666", 10, None, None, 0, 0),
    "head": (1, "FFFFFF", 11, "222222", None, 1, 0),
    "group": (1, "111111", 12, "EFEFEF", None, 0, 0),
    "money": (0, "222222", 11, None, MONEY, 0, 0),
    "total": (1, "111111", 11, None, MONEY, 0, 1),
    "totallabel": (1, "111111", 11, None, None, 0, 1),
    "strong": (1, "111111", 11, None, None, 0, 0),
    "big": (1, "111111", 13, "FBE9EA", MONEY, 0, 1),
    "biglabel": (1, "111111", 13, "FBE9EA", None, 0, 1),
    "date": (0, "222222", 11, None, "yyyy\\-mm\\-dd", 0, 0),
    "int": (0, "222222", 11, None, "0", 0, 0),
    "bold": (1, "111111", 11, None, MONEY, 0, 0),
    "headr": (1, "FFFFFF", 11, "222222", None, 1, 0),
    "pct": (0, "222222", 11, None, "0%", 0, 0),
    "flag": (1, "B0121A", 11, "FBE9EA", None, 1, 0),
    "good": (1, "1B6E3A", 11, "E7F4EC", None, 0, 0),
    "input": (0, "1F3FBF", 11, "FFFBE0", None, 1, 0),
}
NAMES = list(STYLES)


def col(n):
    out = ""
    while n:
        n, r = divmod(n - 1, 26)
        out = chr(65 + r) + out
    return out


def _clean(text):
    return "".join(c for c in str(text) if c in "\t\n" or ord(c) >= 32)


def _cell(ref, cell):
    style, formula = None, None
    if isinstance(cell, dict):
        style, formula, value = cell.get("s"), cell.get("f"), cell.get("v")
    else:
        value = cell
    if value is None and formula is None and style is None:
        return ""
    if isinstance(value, datetime.date):
        style = style or "date"
        value = (value - datetime.date(1899, 12, 30)).days
    s = ' s="%d"' % (NAMES.index(style or "plain") + 1)
    f = "<f>%s</f>" % escape(formula) if formula else ""
    if value is None:
        return '<c r="%s"%s>%s</c>' % (ref, s, f)
    if isinstance(value, (int, float)):
        return '<c r="%s"%s>%s<v>%r</v></c>' % (ref, s, f, value)
    if formula:
        return '<c r="%s"%s t="str">%s<v>%s</v></c>' % (ref, s, f, escape(_clean(value)))
    return '<c r="%s"%s t="inlineStr"><is><t xml:space="preserve">%s</t></is></c>' % (
        ref, s, escape(_clean(value)))


def _styles():
    fonts, fills, fmts, xfs = [], ['<fill><patternFill patternType="none"/></fill>',
                                  '<fill><patternFill patternType="gray125"/></fill>'], [], []
    fonts.append('<font><sz val="11"/><name val="Calibri"/></font>')
    xfs.append('<xf numFmtId="0" fontId="0" fillId="0" borderId="0" xfId="0"/>')
    for name, (bold, color, size, fill, fmt, wrap, border) in STYLES.items():
        side = {"headr": ' horizontal="right"', "int": ' horizontal="center"'}.get(name, "")
        fonts.append('<font>%s<sz val="%d"/><color rgb="FF%s"/><name val="Calibri"/></font>'
                     % ("<b/>" if bold else "", size, color))
        fill_id = 0
        if fill:
            fills.append('<fill><patternFill patternType="solid"><fgColor rgb="FF%s"/></patternFill></fill>' % fill)
            fill_id = len(fills) - 1
        fmt_id = 0
        if fmt:
            if fmt not in fmts:
                fmts.append(fmt)
            fmt_id = 164 + fmts.index(fmt)
        xfs.append('<xf numFmtId="%d" fontId="%d" fillId="%d" borderId="%d" xfId="0" applyNumberFormat="1" '
                   'applyFont="1" applyFill="1" applyBorder="1" applyAlignment="1">'
                   '<alignment vertical="top"%s%s/></xf>' % (fmt_id, len(fonts) - 1, fill_id, border, side,
                                                           ' wrapText="1"' if wrap else ""))
    return ('<?xml version="1.0" encoding="UTF-8"?><styleSheet xmlns="http://schemas.openxmlformats.org/'
            'spreadsheetml/2006/main"><numFmts count="%d">%s</numFmts><fonts count="%d">%s</fonts>'
            '<fills count="%d">%s</fills><borders count="2"><border/><border><left/><right/>'
            '<top style="thin"><color rgb="FF222222"/></top><bottom/><diagonal/></border></borders>'
            '<cellStyleXfs count="1"><xf numFmtId="0" fontId="0" fillId="0" borderId="0"/></cellStyleXfs>'
            '<cellXfs count="%d">%s</cellXfs><cellStyles count="1"><cellStyle name="Normal" xfId="0" '
            'builtinId="0"/></cellStyles></styleSheet>' % (
                len(fmts), "".join('<numFmt numFmtId="%d" formatCode="%s"/>' % (
                    164 + i, escape(x, {'"': "&quot;"})) for i, x in enumerate(fmts)),
                len(fonts), "".join(fonts), len(fills), "".join(fills), len(xfs), "".join(xfs)))


class Book:
    def __init__(self):
        self.sheets = []

    def sheet(self, name, rows, widths=(), freeze=0, filter_row=0, landscape=False, dropdown=None, onepage=False):
        """freeze: how many top rows stay put. filter_row: header row number to add filters to.
        dropdown: (cell range, source range) for a pick list."""
        self.sheets.append((name[:31], rows, widths, freeze, filter_row, landscape, dropdown, onepage))

    def save(self, path):
        ns = 'xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main"'
        rel = "http://schemas.openxmlformats.org/officeDocument/2006/relationships"
        with zipfile.ZipFile(path, "w", zipfile.ZIP_DEFLATED) as z:
            n = len(self.sheets)
            z.writestr("[Content_Types].xml", '<?xml version="1.0" encoding="UTF-8"?><Types xmlns="http://schemas.'
                       'openxmlformats.org/package/2006/content-types"><Default Extension="rels" ContentType='
                       '"application/vnd.openxmlformats-package.relationships+xml"/><Default Extension="xml" '
                       'ContentType="application/xml"/><Override PartName="/xl/workbook.xml" ContentType='
                       '"application/vnd.openxmlformats-officedocument.spreadsheetml.sheet.main+xml"/>'
                       '<Override PartName="/xl/styles.xml" ContentType="application/vnd.openxmlformats-'
                       'officedocument.spreadsheetml.styles+xml"/>' + "".join(
                           '<Override PartName="/xl/worksheets/sheet%d.xml" ContentType="application/vnd.openxml'
                           'formats-officedocument.spreadsheetml.worksheet+xml"/>' % (i + 1) for i in range(n))
                       + "</Types>")
            z.writestr("_rels/.rels", '<?xml version="1.0" encoding="UTF-8"?><Relationships xmlns="http://schemas.'
                       'openxmlformats.org/package/2006/relationships"><Relationship Id="rId1" Type="%s/'
                       'officeDocument" Target="xl/workbook.xml"/></Relationships>' % rel)
            z.writestr("xl/workbook.xml", '<?xml version="1.0" encoding="UTF-8"?><workbook %s xmlns:r="%s"><sheets>'
                       '%s</sheets><calcPr calcId="191029" fullCalcOnLoad="1"/></workbook>' % (ns, rel, "".join(
                           '<sheet name="%s" sheetId="%d" r:id="rId%d"/>' % (
                               escape(s[0], {'"': "&quot;"}), i + 1, i + 1) for i, s in enumerate(self.sheets))))
            z.writestr("xl/_rels/workbook.xml.rels", '<?xml version="1.0" encoding="UTF-8"?><Relationships xmlns='
                       '"http://schemas.openxmlformats.org/package/2006/relationships">%s<Relationship Id="rId%d" '
                       'Type="%s/styles" Target="styles.xml"/></Relationships>' % ("".join(
                           '<Relationship Id="rId%d" Type="%s/worksheet" Target="worksheets/sheet%d.xml"/>' % (
                               i + 1, rel, i + 1) for i in range(n)), n + 1, rel))
            z.writestr("xl/styles.xml", _styles())
            for i, (name, rows, widths, freeze, filt, land, drop, one) in enumerate(self.sheets):
                x = ['<?xml version="1.0" encoding="UTF-8"?><worksheet %s><sheetPr><pageSetUpPr fitToPage="1"/>'
                     '</sheetPr><sheetViews><sheetView workbookViewId="0" showGridLines="0"%s>' % (
                         ns, ' tabSelected="1"' if i == 0 else "")]
                if freeze:
                    x.append('<pane ySplit="%d" topLeftCell="A%d" activePane="bottomLeft" state="frozen"/>'
                             % (freeze, freeze + 1))
                x.append('</sheetView></sheetViews><sheetFormatPr defaultRowHeight="15"/>')
                if widths:
                    x.append("<cols>%s</cols>" % "".join('<col min="%d" max="%d" width="%s" customWidth="1"/>' % (
                        c + 1, c + 1, w) for c, w in enumerate(widths)))
                x.append("<sheetData>")
                for r, row in enumerate(rows, 1):
                    cells = "".join(_cell(col(c) + str(r), v) for c, v in enumerate(row, 1))
                    x.append('<row r="%d">%s</row>' % (r, cells))
                x.append("</sheetData>")
                if filt:
                    x.append('<autoFilter ref="A%d:%s%d"/>' % (filt, col(len(rows[filt - 1])), len(rows)))
                if drop:
                    x.append('<dataValidations count="1"><dataValidation type="list" allowBlank="1" '
                             'showErrorMessage="0" sqref="%s"><formula1>%s</formula1></dataValidation>'
                             '</dataValidations>' % (drop[0], escape(drop[1])))
                x.append('<pageSetup orientation="%s" fitToWidth="1" fitToHeight="%d"/></worksheet>'
                         % ("landscape" if land else "portrait", one))
                z.writestr("xl/worksheets/sheet%d.xml" % (i + 1), "".join(x))
