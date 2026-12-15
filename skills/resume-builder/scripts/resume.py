#!/usr/bin/env python3
"""Make the Word files and check nothing was made up. Standard library only.

  python3 resume.py job.json --source my-facts.txt --out folder

Writes resume.docx, cover-note.docx and prep-sheet.docx.
Stops if a number, employer, job title, school or quote in the resume isn't in the facts file.
Uses LibreOffice, if it is there, to count pages. It tightens spacing until the resume fits.
--pages 2 allows two pages. --loose turns the stop into a warning (only after you checked each one by hand)."""
import argparse, json, os, re, shutil, subprocess, sys, tempfile, zipfile
from xml.sax.saxutils import escape

NS = 'xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main" xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships"'
INK, RED, GREY = "1B1F27", "D4181F", "5B616C"
WORDNUM = dict(zip("one two three four five six seven eight nine ten eleven twelve".split(), range(1, 13)))


def run(t, b=False, i=False, size=None, color=None):
    p = ("<w:b/>" if b else "") + ("<w:i/>" if i else "") + (f'<w:color w:val="{color}"/>' if color else "") + (f'<w:sz w:val="{int(size * 2)}"/>' if size else "")
    parts = "<w:tab/>".join(f'<w:t xml:space="preserve">{escape(x)}</w:t>' for x in str(t).split("\t"))
    return f"<w:r><w:rPr>{p}</w:rPr>{parts}</w:r>"


def para(runs, style=None, before=0, after=0, line=None, bullet=False, tabs=None, keep=False, rule=False):
    runs = runs if isinstance(runs, str) and runs.startswith("<w:r") else run(runs)
    p = (f'<w:pStyle w:val="{style}"/>' if style else "") + ("<w:keepNext/>" if keep else "")
    p += '<w:numPr><w:ilvl w:val="0"/><w:numId w:val="1"/></w:numPr>' if bullet else ""
    p += f'<w:pBdr><w:bottom w:val="single" w:sz="6" w:space="1" w:color="B9BDC5"/></w:pBdr>' if rule else ""
    p += f'<w:tabs><w:tab w:val="right" w:pos="{tabs}"/></w:tabs>' if tabs else ""
    p += f'<w:spacing w:before="{int(before * 20)}" w:after="{int(after * 20)}"' + (f' w:line="{int(line * 240)}" w:lineRule="auto"' if line else "") + "/>"
    return f"<w:p><w:pPr>{p}</w:pPr>{runs}</w:p>"


def table(rows, widths, head=True):
    out = f'<w:tbl><w:tblPr><w:tblW w:w="{sum(widths)}" w:type="dxa"/><w:tblLayout w:type="fixed"/><w:tblCellMar><w:top w:w="70" w:type="dxa"/><w:left w:w="100" w:type="dxa"/><w:bottom w:w="70" w:type="dxa"/><w:right w:w="100" w:type="dxa"/></w:tblCellMar></w:tblPr><w:tblGrid>'
    out += "".join(f'<w:gridCol w:w="{w}"/>' for w in widths) + "</w:tblGrid>"
    for n, r in enumerate(rows):
        h = head and n == 0
        out += "<w:tr><w:trPr><w:cantSplit/>" + ("<w:tblHeader/>" if h else "") + "</w:trPr>"
        for c, w in zip(r, widths):
            col = {"Yes": "1E7A46", "Partly": "9A6400", "Not yet": RED}.get(c)
            out += f'<w:tc><w:tcPr><w:tcW w:w="{w}" w:type="dxa"/><w:tcBorders><w:bottom w:val="single" w:sz="4" w:color="D5D8DE"/></w:tcBorders>' + (f'<w:shd w:val="clear" w:fill="{INK}"/>' if h else "") + "</w:tcPr>"
            out += para(run(c, b=h or bool(col), color="FFFFFF" if h else col, size=10)) + "</w:tc>"
        out += "</w:tr>"
    return out + "</w:tbl>"


def save(path, body, margin, size, title):
    styles = f'''<w:styles {NS}><w:docDefaults><w:rPrDefault><w:rPr><w:rFonts w:ascii="Calibri" w:hAnsi="Calibri" w:cs="Calibri" w:eastAsia="Calibri"/><w:color w:val="{INK}"/><w:sz w:val="{int(size * 2)}"/><w:lang w:val="en-US"/></w:rPr></w:rPrDefault></w:docDefaults>
<w:style w:type="paragraph" w:default="1" w:styleId="Normal"><w:name w:val="Normal"/></w:style>
<w:style w:type="paragraph" w:styleId="Title"><w:name w:val="Title"/><w:basedOn w:val="Normal"/><w:rPr><w:b/><w:sz w:val="52"/></w:rPr></w:style>
<w:style w:type="paragraph" w:styleId="Heading1"><w:name w:val="heading 1"/><w:basedOn w:val="Normal"/><w:next w:val="Normal"/><w:pPr><w:keepNext/><w:outlineLvl w:val="0"/></w:pPr><w:rPr><w:b/><w:color w:val="{INK}"/><w:sz w:val="26"/></w:rPr></w:style></w:styles>'''
    num = f'''<w:numbering {NS}><w:abstractNum w:abstractNumId="0"><w:lvl w:ilvl="0"><w:numFmt w:val="bullet"/><w:lvlText w:val="&#8226;"/><w:lvlJc w:val="left"/><w:pPr><w:ind w:left="260" w:hanging="200"/></w:pPr></w:lvl></w:abstractNum><w:num w:numId="1"><w:abstractNumId w:val="0"/></w:num></w:numbering>'''
    m = int(margin * 1440)
    doc = f'<?xml version="1.0" encoding="UTF-8" standalone="yes"?><w:document {NS}><w:body>{body}<w:sectPr><w:pgSz w:w="12240" w:h="15840"/><w:pgMar w:top="{m}" w:right="{m}" w:bottom="{m}" w:left="{m}" w:header="400" w:footer="400" w:gutter="0"/></w:sectPr></w:body></w:document>'
    X = '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
    with zipfile.ZipFile(path, "w", zipfile.ZIP_DEFLATED) as z:
        z.writestr("[Content_Types].xml", X + '<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types"><Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/><Default Extension="xml" ContentType="application/xml"/><Override PartName="/word/document.xml" ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.document.main+xml"/><Override PartName="/word/styles.xml" ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.styles+xml"/><Override PartName="/word/numbering.xml" ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.numbering+xml"/><Override PartName="/docProps/core.xml" ContentType="application/vnd.openxmlformats-package.core-properties+xml"/></Types>')
        z.writestr("_rels/.rels", X + '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships"><Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/officeDocument" Target="word/document.xml"/><Relationship Id="rId2" Type="http://schemas.openxmlformats.org/package/2006/relationships/metadata/core-properties" Target="docProps/core.xml"/></Relationships>')
        z.writestr("word/_rels/document.xml.rels", X + '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships"><Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/styles" Target="styles.xml"/><Relationship Id="rId2" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/numbering" Target="numbering.xml"/></Relationships>')
        z.writestr("word/document.xml", doc)
        z.writestr("word/styles.xml", X + styles)
        z.writestr("word/numbering.xml", X + num)
        z.writestr("docProps/core.xml", X + f'<cp:coreProperties xmlns:cp="http://schemas.openxmlformats.org/package/2006/metadata/core-properties" xmlns:dc="http://purl.org/dc/elements/1.1/"><dc:title>{escape(title)}</dc:title></cp:coreProperties>')


def resume_body(r, size, gap, margin):
    W = int((8.5 - 2 * margin) * 1440)
    b = [para(run(r["name"]), "Title", after=1), para(run("  |  ".join(r["contact"]), color=GREY), after=gap)]
    if r.get("summary"):
        b.append(para(run(r["summary"]), after=gap * .6, line=1.08))

    def head(t):
        b.append(para(run(t, b=True, size=size + 2), "Heading1", before=gap, after=gap * .5, rule=True))
    if r.get("skills"):
        head("Skills")
        for s in r["skills"]:
            b.append(para(run(s["group"] + ": ", b=True) + run(", ".join(s["items"])) if s.get("group") else run(", ".join(s["items"])), after=1.5))
    head("Experience")
    for j in r["jobs"]:
        b.append(para(run(j["title"], b=True) + run("\t" + j["dates"], color=GREY), before=gap * .55, tabs=W, keep=True))
        b.append(para(run(", ".join(x for x in (j["company"], j.get("place")) if x), i=True), after=1.5, keep=bool(j.get("bullets"))))
        for x in j.get("bullets", []):
            b.append(para(x, bullet=True, after=gap * .25, line=1.05))
    if r.get("education"):
        head("Education and certificates")
        for e in r["education"]:
            b.append(para(run(e["what"], b=True) + run((", " + e["where"]) if e.get("where") else "") + run("\t" + e.get("when", ""), color=GREY), after=1.5, tabs=W))
    if r.get("more"):
        head(r.get("more_title", "Also"))
        for x in r["more"]:
            b.append(para(x, bullet=True, after=gap * .25))
    return "".join(b)


def pages(path):
    exe = shutil.which("soffice") or shutil.which("libreoffice") or ("/Applications/LibreOffice.app/Contents/MacOS/soffice" if os.path.exists("/Applications/LibreOffice.app/Contents/MacOS/soffice") else None)
    if not exe:
        return None
    t = tempfile.mkdtemp()
    try:
        subprocess.run([exe, f"-env:UserInstallation=file://{t}/p", "--headless", "--convert-to", "pdf", "--outdir", t, path], capture_output=True, timeout=120)
        f = os.path.join(t, os.path.basename(path)[:-5] + ".pdf")
        if not os.path.exists(f):
            return None
        return len(re.findall(rb"/Type\s*/Page(?![s\w])", open(f, "rb").read())) or None
    finally:
        shutil.rmtree(t, ignore_errors=True)


def norm(s):
    s = s.lower().replace("\u2019", "'").replace("\u2013", "-").replace("\u2014", "-")
    return re.sub(r"\s+", " ", re.sub(r"[^\w\s$%+.#'-]", " ", s)).strip()


def numbers(s):
    n = {x.replace(",", "").rstrip(".") for x in re.findall(r"\d[\d,]*\.?\d*", s)}
    return n | {str(v) for w, v in WORDNUM.items() if v > 1 and re.search(rf"\b{w}\b", s.lower())}


def truth(d, src):
    """Every fact has to be in the person's own facts file."""
    r, S, probs = d["resume"], norm(src), []
    have = numbers(src)
    texts = [r.get("summary", "")] + r["contact"] + [x for j in r["jobs"] for x in [j["title"], j["company"], j.get("place", ""), j["dates"]] + j.get("bullets", [])]
    texts += [x for s in r.get("skills", []) for x in s["items"]] + [" ".join(map(str, e.values())) for e in r.get("education", [])] + r.get("more", [])
    texts += d.get("cover", []) if isinstance(d.get("cover"), list) else [d.get("cover", "")]
    lines = [norm(x) for x in re.split(r"[.\n!?]", src) if x.strip()]

    def said_no(keys):
        hit = [x for x in lines if all(k in x for k in keys)]
        return bool(hit) and all(re.search(r"\b(not|never|no|don't|haven't|isn't|can't|without)\b", x) for x in hit)
    job = numbers(json.dumps(d.get("job", {})))
    for t in texts:
        for n in numbers(t) - have - (job if t in d.get("cover", []) else set()):
            probs.append(f'the number {n} isn\'t in the facts: "{t[:70]}"')
    for j in r["jobs"]:
        for k in ("title", "company"):
            if norm(j[k]) not in S:
                probs.append(f'{k} "{j[k]}" isn\'t in the facts')
    for e in r.get("education", []):
        for k in ("what", "where"):
            if e.get(k) and norm(e[k]) not in S:
                probs.append(f'education "{e[k]}" isn\'t in the facts')
    for s in r.get("skills", []):
        for x in s["items"]:
            keys = [w[:4] if len(w) < 6 else w[:5] for w in norm(x).split() if len(w) > 3 or w.upper() in x.split()]
            miss = [w for w in keys if not re.search(r"\b" + re.escape(w), S)]
            if keys and not miss and said_no(keys):
                probs.append(f'skill "{x}": the facts say they do NOT have this')
            if miss:
                probs.append(f'skill "{x}" isn\'t backed by the facts ({", ".join(miss)})')
    for m in d.get("match", []):
        if m["have"] not in ("Yes", "Partly", "Not yet"):
            probs.append(f'match "{m["need"]}" must say Yes, Partly or Not yet')
        q = m.get("quote", "")
        if m["have"] != "Not yet" and (not q or norm(q) not in S):
            probs.append(f'the proof for "{m["need"]}" isn\'t the person\'s own words: "{q}"')
        elif m["have"] == "Yes" and said_no([norm(q).strip(". ")]):
            probs.append(f'the proof for "{m["need"]}" comes from a line where they said no: "{q}"')
    blob = json.dumps(d["resume"], ensure_ascii=False)
    if re.search(r"\[[A-Za-z][^\]\"]*\]", " ".join(t for t in texts)):
        probs.append("there's still a [blank] in the resume")
    for w in ("results-driven", "detail-oriented", "team player", "self-starter", "dynamic", "synergy", "proven track record", "passionate", "leverag", "spearhead", "utiliz", "\u2014"):
        if w in blob.lower():
            probs.append(f'reads like filler: "{w}". Say what they did instead')
    return probs


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("job")
    ap.add_argument("--source", required=True)
    ap.add_argument("--out", default=".")
    ap.add_argument("--pages", type=int, default=1)
    ap.add_argument("--loose", action="store_true")
    a = ap.parse_args()
    d = json.load(open(a.job, encoding="utf-8"))
    src = open(a.source, encoding="utf-8-sig").read()
    probs = truth(d, src)
    for p in probs:
        print("CHECK:", p)
    if probs and not a.loose:
        sys.exit("STOPPED: nothing was written. Fix the line, or ask the person and add their answer to the facts file.")
    os.makedirs(a.out, exist_ok=True)
    r, f = d["resume"], lambda n: os.path.join(a.out, n)
    n = None
    for size, gap, margin in ((11, 11, .85), (11, 8, .75), (10.5, 7, .7), (10.5, 5, .6), (10, 4, .55)):
        save(f("resume.docx"), resume_body(r, size, gap, margin), margin, size, r["name"] + " resume")
        n = pages(f("resume.docx"))
        if n is None or n <= a.pages:
            break
    if n is None:
        words = len(re.findall(r"\w+", resume_body(r, 11, 8, .75).replace("w:", "")))
        print("resume.docx written. No LibreOffice here, so the page count wasn't checked. Open it and look.")
    elif n > a.pages:
        sys.exit(f"STOPPED: the resume is {n} pages even with tight spacing. Cut the oldest job to one line and drop the weakest bullets.")
    else:
        print(f"resume.docx: {n} page{'s' if n > 1 else ''}, {size} point type")
    if d.get("cover"):
        j = d.get("job", {})
        b = [para(run(r["name"], b=True, size=16)), para(run("  |  ".join(r["contact"]), color=GREY), after=22)]
        b += [para(x, after=10, line=1.15) for x in d["cover"]] + [para(r["name"], before=6)]
        save(f("cover-note.docx"), "".join(b), 1, 11.5, "Cover note")
        w = sum(len(x.split()) for x in d["cover"])
        print(f"cover-note.docx: {w} words" + ("  CHECK: over 220 words, cut it" if w > 220 else ""))
    if d.get("match"):
        j = d.get("job", {})
        b = [para(run("Before you apply", b=True, size=20)), para(run(" at ".join(x for x in (j.get("title"), j.get("company")) if x), color=GREY), after=10)]
        c = [sum(m["have"] == k for m in d["match"]) for k in ("Yes", "Partly", "Not yet")]
        b += [para(run("What they asked for, and what you have", b=True, size=14), "Heading1", after=3),
              para(run(f"{len(d['match'])} things asked for: {c[0]} yes, {c[1]} partly, {c[2]} not yet. " + d.get("verdict", "")), after=6),
              table([["They want", "Have it?", "Your proof, in your words", "What to do about it"]] + [[m["need"], m["have"], m.get("quote", ""), m.get("do", "")] for m in d["match"]], [2500, 950, 3150, 3480])]
        if d.get("questions"):
            b.append(para(run("Questions you'll probably get", b=True, size=14), "Heading1", before=16, after=3))
            for q in d["questions"]:
                b.append(para(run(q["q"], b=True), before=8, after=1, keep=True))
                b.append(para(run("Why they ask: ", color=GREY) + run(q["why"], color=GREY), after=1, keep=True))
                b.append(para(run("Use this: ", b=True) + run(q["use"]), after=2, line=1.08))
        if d.get("ask_them"):
            b.append(para(run("Ask them", b=True, size=14), "Heading1", before=14, after=3))
            b += [para(x, bullet=True, after=2) for x in d["ask_them"]]
        if d.get("todo"):
            b.append(para(run("Fill these in or check them", b=True, size=14), "Heading1", before=14, after=3))
            b += [para(x, bullet=True, after=2) for x in d["todo"]]
        save(f("prep-sheet.docx"), "".join(b), .75, 11, "Prep sheet")
        print(f"prep-sheet.docx: {len(d['match'])} requirements, {len(d.get('questions', []))} questions")
    print("Truth check passed: every number, title, employer, school and proof is in the facts file." if not probs else "Written with the CHECK lines above still open.")


if __name__ == "__main__":
    main()
