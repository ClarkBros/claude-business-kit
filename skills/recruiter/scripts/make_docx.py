#!/usr/bin/env python3
"""Turn a plain text file into a clean Word document. No installs needed.

Usage:  python3 make_docx.py pack.md pack.docx [--footer "Text"] [--accent D4181F]

What it understands
  # Title          ## Section        ### Smaller heading
  - bullet         1. numbered       [] tick box
  > line           shaded box (use for messages to copy and paste)
  | a | b |        table, first row is the header, second row is |---|---|
  <!-- widths: 20,50,30 -->   on the line above a table sets column widths
  {red} {yellow} {green} {grey}   at the start of a table cell colors that cell
  ---              new page
  **bold**         bold
It prints every [blank] left in the document so nothing is missed.
"""
import argparse, re, sys, zipfile
from xml.sax.saxutils import escape

PAGE_W = 10440  # usable width on US Letter with 0.75 inch side margins
FILL = {"red": "F8D3D3", "yellow": "FCEBB6", "green": "D3ECD6", "grey": "EDEDED"}
NS = 'xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main" xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships"'


def runs(text, bold=False, color=None, size=None):
    out = []
    for i, part in enumerate(re.split(r"\*\*(.+?)\*\*", text)):
        if not part:
            continue
        b = bold or i % 2 == 1
        for piece in re.split(r"(\[[^\]\n]{2,}\])", part):
            if not piece:
                continue
            hole = piece.startswith("[") and piece.endswith("]")
            pr = ("<w:b/>" if b else "")
            if color:
                pr += f'<w:color w:val="{color}"/>'
            if size:
                pr += f'<w:sz w:val="{size}"/><w:szCs w:val="{size}"/>'
            if hole:
                pr += '<w:highlight w:val="yellow"/>'
            out.append(f'<w:r>{"<w:rPr>"+pr+"</w:rPr>" if pr else ""}<w:t xml:space="preserve">{escape(piece)}</w:t></w:r>')
    return "".join(out)


def para(text, style=None, ppr="", **kw):
    st = f'<w:pStyle w:val="{style}"/>' if style else ""
    pr = f"<w:pPr>{st}{ppr}</w:pPr>" if st or ppr else ""
    return f"<w:p>{pr}{runs(text, **kw)}</w:p>"


def table(rows, widths, accent):
    n = max(len(r) for r in rows)
    rows = [r + [""] * (n - len(r)) for r in rows]
    if not widths or len(widths) != n:
        longest = [max(min(max(len(r[c]), 6), 60) for r in rows) for c in range(n)]
        widths = [100 * x / sum(longest) for x in longest]
    tot = sum(widths)
    w = [int(PAGE_W * x / tot) for x in widths]
    w[-1] += PAGE_W - sum(w)
    line = "".join(f'<w:{s} w:val="single" w:sz="4" w:space="0" w:color="BFBFBF"/>' for s in ("top", "left", "bottom", "right", "insideH", "insideV"))
    x = [f'<w:tbl><w:tblPr><w:tblW w:w="{PAGE_W}" w:type="dxa"/><w:tblBorders>{line}</w:tblBorders><w:tblLayout w:type="fixed"/>'
         '<w:tblCellMar><w:top w:w="70" w:type="dxa"/><w:left w:w="110" w:type="dxa"/><w:bottom w:w="70" w:type="dxa"/><w:right w:w="110" w:type="dxa"/></w:tblCellMar></w:tblPr>'
         "<w:tblGrid>" + "".join(f'<w:gridCol w:w="{v}"/>' for v in w) + "</w:tblGrid>"]
    for ri, row in enumerate(rows):
        x.append("<w:tr><w:trPr><w:cantSplit/>" + ("<w:tblHeader/>" if ri == 0 else "") + "</w:trPr>")
        for c, cell in enumerate(row):
            fill = "1A1A1A" if ri == 0 else None
            m = re.match(r"\{(red|yellow|green|grey)\}\s*", cell)
            if m:
                fill, cell = FILL[m.group(1)], cell[m.end():]
            shd = f'<w:shd w:val="clear" w:color="auto" w:fill="{fill}"/>' if fill else ""
            body = "".join(para(t.strip(), "Cell", bold=ri == 0, color="FFFFFF" if ri == 0 else None) for t in cell.split("<br>"))
            x.append(f'<w:tc><w:tcPr><w:tcW w:w="{w[c]}" w:type="dxa"/>{shd}</w:tcPr>{body}</w:tc>')
        x.append("</w:tr>")
    return "".join(x) + "</w:tbl>" + '<w:p><w:pPr><w:spacing w:before="0" w:after="60" w:line="160" w:lineRule="exact"/></w:pPr></w:p>'


def convert(md, accent):
    body, lists, widths, pending_break = [], 0, None, False
    lines = md.replace("\r", "").split("\n")
    i = 0
    in_num = False

    def brk():
        nonlocal pending_break
        if pending_break:
            pending_break = False
            return "<w:pageBreakBefore/>"
        return ""
    while i < len(lines):
        s = lines[i].rstrip()
        if not re.match(r"\d+\.\s", s) and s.strip():
            in_num = False
        if not s.strip():
            i += 1
            continue
        m = re.match(r"<!--\s*widths:\s*([\d., ]+)-->", s)
        if m:
            widths = [float(v) for v in m.group(1).split(",") if v.strip()]
        elif s.startswith("<!--"):
            pass
        elif s.strip() == "---":
            pending_break = True
        elif s.startswith("### "):
            body.append(para(s[4:], "Heading2", brk()))
        elif s.startswith("## "):
            body.append(para(s[3:], "Heading1", brk()))
        elif s.startswith("# "):
            body.append(para(s[2:], "Title", brk()))
        elif s.startswith("|"):
            block = []
            while i < len(lines) and lines[i].startswith("|"):
                cells = [c.strip() for c in lines[i].strip().strip("|").split("|")]
                if not all(re.fullmatch(r":?-{2,}:?", c) for c in cells):
                    block.append(cells)
                i += 1
            if pending_break:
                body.append(f'<w:p><w:pPr>{brk()}<w:spacing w:before="0" w:after="0" w:line="20" w:lineRule="exact"/></w:pPr></w:p>')
            body.append(table(block, widths, accent))
            widths = None
            continue
        elif s.startswith(">"):
            block = []
            while i < len(lines) and lines[i].startswith(">"):
                block.append(lines[i][1:].strip())
                i += 1
            for t in block:
                body.append(para(t, "Box", brk()))
            body.append('<w:p><w:pPr><w:spacing w:before="0" w:after="0" w:line="140" w:lineRule="exact"/></w:pPr></w:p>')
            continue
        elif re.match(r"-?\s*\[\s?\]\s", s):
            body.append(para("☐  " + re.sub(r"^-?\s*\[\s?\]\s", "", s), "Tick", brk()))
        elif s.startswith("- "):
            body.append(para(s[2:], "ListBullet", brk() + '<w:numPr><w:ilvl w:val="0"/><w:numId w:val="1"/></w:numPr>'))
        elif re.match(r"\d+\.\s", s):
            if not in_num:
                lists += 1
                in_num = True
            body.append(para(re.sub(r"^\d+\.\s+", "", s), "ListNumber", brk() + f'<w:numPr><w:ilvl w:val="0"/><w:numId w:val="{lists + 1}"/></w:numPr>'))
        else:
            # a short bold lead-in like "Ask for:" stays with the line under it
            lead = "<w:keepNext/>" if re.fullmatch(r"\*\*[^*]+:\*\*", s) or re.match(r"\*\*Theirs:", s) else ""
            body.append(para(s, None, lead + brk()))
        i += 1
    return "".join(body), lists


def styles(accent):
    def st(i, name, ppr, rpr, base="Normal", nxt=None):
        return (f'<w:style w:type="paragraph" w:styleId="{i}"><w:name w:val="{name}"/><w:basedOn w:val="{base}"/>'
                + (f'<w:next w:val="{nxt}"/>' if nxt else "") + f'<w:qFormat/><w:pPr>{ppr}</w:pPr><w:rPr>{rpr}</w:rPr></w:style>')
    border = "".join(f'<w:{s} w:val="single" w:sz="4" w:space="6" w:color="DDDDDD"/>' for s in ("top", "left", "bottom", "right"))
    return ('<?xml version="1.0" encoding="UTF-8" standalone="yes"?>' f"<w:styles {NS}><w:docDefaults><w:rPrDefault><w:rPr>"
            '<w:rFonts w:ascii="Arial" w:hAnsi="Arial" w:eastAsia="Arial" w:cs="Arial"/><w:sz w:val="21"/><w:szCs w:val="21"/><w:lang w:val="en-US"/></w:rPr></w:rPrDefault>'
            '<w:pPrDefault><w:pPr><w:spacing w:before="0" w:after="110" w:line="271" w:lineRule="auto"/></w:pPr></w:pPrDefault></w:docDefaults>'
            '<w:style w:type="paragraph" w:default="1" w:styleId="Normal"><w:name w:val="Normal"/><w:qFormat/></w:style>'
            + st("Title", "Title", '<w:keepNext/><w:spacing w:before="0" w:after="120" w:line="240" w:lineRule="auto"/>', '<w:b/><w:sz w:val="44"/><w:szCs w:val="44"/>', nxt="Normal")
            + st("Heading1", "heading 1", '<w:keepNext/><w:spacing w:before="300" w:after="110" w:line="240" w:lineRule="auto"/><w:outlineLvl w:val="0"/>', f'<w:b/><w:color w:val="{accent}"/><w:sz w:val="30"/><w:szCs w:val="30"/>', nxt="Normal")
            + st("Heading2", "heading 2", '<w:keepNext/><w:spacing w:before="200" w:after="80" w:line="240" w:lineRule="auto"/><w:outlineLvl w:val="1"/>', '<w:b/><w:sz w:val="23"/><w:szCs w:val="23"/>', nxt="Normal")
            + st("ListBullet", "List Bullet", '<w:spacing w:after="60"/><w:ind w:left="400" w:hanging="280"/>', "")
            + st("ListNumber", "List Number", '<w:spacing w:after="60"/><w:ind w:left="440" w:hanging="360"/>', "")
            + st("Tick", "Tick", '<w:spacing w:after="80"/><w:ind w:left="360" w:hanging="360"/>', "")
            + st("Cell", "Cell", '<w:spacing w:before="0" w:after="20" w:line="252" w:lineRule="auto"/>', '<w:sz w:val="19"/><w:szCs w:val="19"/>')
            + st("Box", "Box", f'<w:keepLines/><w:pBdr>{border}</w:pBdr><w:shd w:val="clear" w:color="auto" w:fill="F5F5F5"/><w:spacing w:before="0" w:after="0" w:line="290" w:lineRule="auto"/><w:ind w:left="160" w:right="160"/>', "")
            + "</w:styles>")


def numbering(lists):
    def lvl(fmt, txt, left, hang):
        return f'<w:lvl w:ilvl="0"><w:start w:val="1"/><w:numFmt w:val="{fmt}"/><w:lvlText w:val="{txt}"/><w:lvlJc w:val="left"/><w:pPr><w:ind w:left="{left}" w:hanging="{hang}"/></w:pPr></w:lvl>'
    x = (f'<?xml version="1.0" encoding="UTF-8" standalone="yes"?><w:numbering {NS}>'
         f'<w:abstractNum w:abstractNumId="0">{lvl("bullet", chr(8226), 400, 280)}</w:abstractNum>'
         f'<w:abstractNum w:abstractNumId="1">{lvl("decimal", "%1.", 440, 360)}</w:abstractNum>'
         '<w:num w:numId="1"><w:abstractNumId w:val="0"/></w:num>')
    for k in range(lists):
        x += f'<w:num w:numId="{k + 2}"><w:abstractNumId w:val="1"/><w:lvlOverride w:ilvl="0"><w:startOverride w:val="1"/></w:lvlOverride></w:num>'
    return x + "</w:numbering>"


def build(md, out, footer="", accent="B3141A"):
    body, lists = convert(md, accent)
    title = next((l[2:] for l in md.split("\n") if l.startswith("# ")), "Document")
    R = "http://schemas.openxmlformats.org/officeDocument/2006/relationships"
    foot = (f'<?xml version="1.0" encoding="UTF-8" standalone="yes"?><w:ftr {NS}><w:p><w:pPr><w:tabs><w:tab w:val="right" w:pos="{PAGE_W}"/></w:tabs></w:pPr>'
            f'{runs(footer, color="666666", size=16)}<w:r><w:rPr><w:color w:val="666666"/><w:sz w:val="16"/></w:rPr><w:tab/><w:t xml:space="preserve">Page </w:t></w:r>'
            '<w:r><w:rPr><w:color w:val="666666"/><w:sz w:val="16"/></w:rPr><w:fldChar w:fldCharType="begin"/></w:r><w:r><w:rPr><w:color w:val="666666"/><w:sz w:val="16"/></w:rPr><w:instrText xml:space="preserve"> PAGE </w:instrText></w:r>'
            '<w:r><w:rPr><w:color w:val="666666"/><w:sz w:val="16"/></w:rPr><w:fldChar w:fldCharType="separate"/></w:r><w:r><w:rPr><w:color w:val="666666"/><w:sz w:val="16"/></w:rPr><w:t>1</w:t></w:r><w:r><w:fldChar w:fldCharType="end"/></w:r></w:p></w:ftr>')
    doc = (f'<?xml version="1.0" encoding="UTF-8" standalone="yes"?><w:document {NS}><w:body>{body}'
           '<w:sectPr><w:footerReference w:type="default" r:id="rId3"/><w:pgSz w:w="12240" w:h="15840"/>'
           '<w:pgMar w:top="1000" w:right="900" w:bottom="1000" w:left="900" w:header="500" w:footer="500" w:gutter="0"/></w:sectPr></w:body></w:document>')
    W = "application/vnd.openxmlformats-officedocument.wordprocessingml"
    files = {
        "[Content_Types].xml": '<?xml version="1.0" encoding="UTF-8" standalone="yes"?><Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types"><Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/><Default Extension="xml" ContentType="application/xml"/>'
        + "".join(f'<Override PartName="/word/{p}.xml" ContentType="{W}.{t}+xml"/>' for p, t in (("document", "document.main"), ("styles", "styles"), ("numbering", "numbering"), ("footer1", "footer")))
        + '<Override PartName="/docProps/core.xml" ContentType="application/vnd.openxmlformats-package.core-properties+xml"/></Types>',
        "_rels/.rels": f'<?xml version="1.0" encoding="UTF-8" standalone="yes"?><Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships"><Relationship Id="rId1" Type="{R}/officeDocument" Target="word/document.xml"/><Relationship Id="rId2" Type="http://schemas.openxmlformats.org/package/2006/relationships/metadata/core-properties" Target="docProps/core.xml"/></Relationships>',
        "docProps/core.xml": f'<?xml version="1.0" encoding="UTF-8" standalone="yes"?><cp:coreProperties xmlns:cp="http://schemas.openxmlformats.org/package/2006/metadata/core-properties" xmlns:dc="http://purl.org/dc/elements/1.1/"><dc:title>{escape(title)}</dc:title></cp:coreProperties>',
        "word/document.xml": doc, "word/styles.xml": styles(accent), "word/numbering.xml": numbering(lists), "word/footer1.xml": foot,
        "word/_rels/document.xml.rels": f'<?xml version="1.0" encoding="UTF-8" standalone="yes"?><Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships"><Relationship Id="rId1" Type="{R}/styles" Target="styles.xml"/><Relationship Id="rId2" Type="{R}/numbering" Target="numbering.xml"/><Relationship Id="rId3" Type="{R}/footer" Target="footer1.xml"/></Relationships>',
    }
    with zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED) as z:
        for k, v in files.items():
            z.writestr(k, v)


if __name__ == "__main__":
    a = argparse.ArgumentParser()
    a.add_argument("src"); a.add_argument("out")
    a.add_argument("--footer", default=""); a.add_argument("--accent", default="B3141A")
    o = a.parse_args()
    md = open(o.src, encoding="utf-8").read()
    build(md, o.out, o.footer, o.accent.lstrip("#"))
    print("Saved", o.out)
    holes = sorted(set(re.findall(r"\[[^\]\n]{2,}\]", md)))
    print(f"Blanks to fill: {len(holes)}", *holes, sep="\n  ")
    if "—" in md:
        print("WARNING: long dashes found. Swap them for commas or periods.")
