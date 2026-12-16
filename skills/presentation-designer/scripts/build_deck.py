#!/usr/bin/env python3
"""Builds a PowerPoint from deck.json and checks it.

python3 build_deck.py deck.json deck.pptx [--notes notes.txt] [--pictures folder]

--notes     the owner's own notes or data. Every number on a slide has to be in there, or explained in that slide's "math" line.
--pictures  also saves a picture of each slide, if LibreOffice is on this computer.
Needs python-pptx (pip install python-pptx). Without it you get deck.html instead: same slides, opens in any browser, prints to PDF.
The format of deck.json is in references/deck-format.md.
"""
import argparse, html, json, os, re, shutil, subprocess, sys, tempfile

# letter widths for Arial, thousandths of the type size, for characters 32 to 126
W = [[278, 278, 355, 556, 556, 889, 667, 191, 333, 333, 389, 584, 278, 333, 278, 278, 556, 556, 556, 556, 556, 556, 556, 556, 556, 556, 278, 278, 584, 584, 584, 556, 1015, 667, 667, 722, 722, 667, 611, 778, 722, 278, 500, 667, 556, 833, 722, 778, 667, 778, 722, 667, 611, 722, 667, 944, 667, 667, 611, 278, 278, 278, 469, 556, 333, 556, 556, 500, 556, 556, 278, 556, 556, 222, 222, 500, 222, 833, 556, 556, 556, 556, 333, 500, 278, 556, 500, 722, 500, 500, 500, 334, 260, 334, 584],
     [278, 333, 474, 556, 556, 889, 722, 238, 333, 333, 389, 584, 278, 333, 278, 278, 556, 556, 556, 556, 556, 556, 556, 556, 556, 556, 333, 333, 584, 584, 584, 611, 975, 722, 722, 722, 722, 667, 611, 778, 722, 278, 556, 722, 611, 833, 722, 778, 667, 778, 722, 667, 611, 722, 667, 944, 667, 667, 611, 333, 278, 333, 584, 556, 333, 556, 611, 556, 611, 556, 333, 611, 611, 278, 278, 556, 278, 889, 611, 611, 611, 611, 389, 556, 333, 611, 556, 778, 556, 556, 500, 389, 280, 389, 584]]
SW, SH, MX = 13.333, 7.5, 0.75           # slide size and side margin, inches
CW = SW - 2 * MX
INK, MUTE, GRID, PALE = "1A1A1A", "5C5C5C", "E3E3E3", "F4F4F4"
TOPIC = {"overview", "agenda", "introduction", "background", "summary", "conclusion", "next steps", "results", "the problem", "the solution", "pricing", "our team", "questions", "thank you", "financials", "market", "data"}


# ---------- measuring ----------
def width(t, size, bold=False):
    w = W[1 if bold else 0]
    return sum(w[ord(c) - 32] if 32 <= ord(c) < 127 else 600 for c in t) / 1000 * size / 72


def lines(t, size, box, bold=False):
    n = 0
    for para in str(t).split("\n"):
        cur, n = "", n + 1
        for word in para.split(" "):
            nxt = (cur + " " + word).strip()
            if width(nxt, size, bold) > box * 0.97 and cur:
                n, cur = n + 1, word
            else:
                cur = nxt
    return n


def height(t, size, box, bold=False, gap=0):
    return lines(t, size, box, bold) * size * 1.19 / 72 + gap


# ---------- layout: every slide becomes a list of boxes, used for the pptx, the html and the checks ----------
def T(x, y, w, h, text, size, bold=False, color=INK, **k):
    return dict(kind="text", x=x, y=y, w=w, h=h, text=text, size=size, bold=bold, color=color, **k)


def R(x, y, w, h, fill, **k):
    return dict(kind="rect", x=x, y=y, w=w, h=h, fill=fill, **k)


def points(x, y, w, items, size=20, color=INK, room=4.4):
    """stacked lines with space between, shrinks to 16 at the smallest"""
    while size > 16 and sum(height(t, size, w, gap=0.2) for t in items) > room:
        size -= 1
    out = []
    for t in items:
        h = height(t, size, w)
        out.append(T(x, y, w, h + 0.04, t, size, color=color))
        y += h + 0.24
    return out


def layout(s, accent):
    k, b = s["type"], []
    dark = k in ("title", "close")
    if k == "title":
        size = 54
        while size > 36 and height(s["title"], size, CW, True) > 3.2:
            size -= 2
        h = height(s["title"], size, CW, True)
        top = 5.0 - h
        b += [dict(T(MX, top, CW, h + 0.1, s["title"], size, True, "FFFFFF"), title=True), T(MX, 5.35, CW, 0.9, s.get("subtitle", ""), 20, color="C9C9C9")]
        return b, dark
    if k == "close":
        size = 40
        while size > 32 and lines(s["title"], size, CW, True) > 2:
            size -= 2
        h = height(s["title"], size, CW, True)
        b.append(dict(T(MX, 0.8, CW, h + 0.1, s["title"], size, True, "FFFFFF"), title=True))
        y = 0.8 + h + 0.55
        ah = height(s["ask"], 26, CW - 0.8, True) + 0.6
        b += [R(MX, y, CW, ah, accent, round=True), T(MX + 0.4, y + 0.3, CW - 0.8, ah - 0.6, s["ask"], 26, True, "FFFFFF", on=True)]
        b += points(MX, y + ah + 0.45, CW, s.get("points", []), 20, "EDEDED", 6.7 - y - ah - 0.45)
        return b, dark
    b.append(dict(T(MX, 0.55, CW, TOP[0] - 0.85, s["title"], TITLE[0], True), title=True))
    top, bottom = TOP[0], 6.65
    if s.get("source"):
        b.append(T(MX, 6.85, CW - 1, 0.28, s["source"], 12, color=MUTE, small=True))
    if k == "chart":
        side = s.get("side", [])
        cw = 8.0 if side else CW
        b.append(dict(kind="chart", x=MX, y=top, w=cw, h=bottom - top, chart=s["chart"]))
        if side:
            b += points(MX + cw + 0.45, top + 0.25, CW - cw - 0.45, side, 20)
    elif k == "number":
        size = 130
        while size > 60 and width(s["number"], size, True) > 4.7:
            size -= 4
        hh = size * 1.19 / 72
        b += [T(MX, top + 0.15, 4.9, hh + 0.05, s["number"], size, True, accent), T(MX, top + 0.25 + hh, 4.7, 1.3, s["label"], 22, color=MUTE)]
        b += points(6.5, top + 0.45, SW - MX - 6.5, s.get("points", []), 22)
    elif k == "compare":
        w = (CW - 0.4) / 2
        size = 20
        need = lambda side, z: height(side["head"], 22, w - 0.8, True) + 0.3 + sum(height(t, z, w - 0.8) + 0.24 for t in side["points"])
        while size > 16 and max(need(s[n], size) for n in ("left", "right")) > bottom - top - 0.6:
            size -= 1
        ch = min(bottom - top, max(need(s[n], size) for n in ("left", "right")) + 0.6)
        for i, n in enumerate(("left", "right")):
            x, on = MX + i * (w + 0.4), n == "right"
            b.append(R(x, top, w, ch, INK if on else PALE, round=True))
            col = "FFFFFF" if on else INK
            hh = height(s[n]["head"], 22, w - 0.8, True)
            b.append(T(x + 0.4, top + 0.32, w - 0.8, hh + 0.04, s[n]["head"], 22, True, col, on=True))
            b += [dict(q, on=True) for q in points(x + 0.4, top + 0.32 + hh + 0.3, w - 0.8, s[n]["points"], size, col, 99)]
    elif k == "steps":
        st = s["steps"]
        n = len(st)
        g = 0.35
        w = (CW - g * (n - 1)) / n
        hs = 20 if n > 3 else 22
        hh = max(height(q["head"], hs, w - 0.6, True) for q in st)
        th = max(height(q.get("text", " "), 18, w - 0.6) for q in st)
        ch = 1.15 + hh + 0.2 + th + 0.35
        y = top + max(0, (bottom - top - ch) / 2 - 0.3)
        for i, q in enumerate(st):
            x = MX + i * (w + g)
            b += [R(x, y, w, ch, PALE, round=True), R(x + 0.3, y + 0.32, 0.56, 0.56, accent if i == 0 else INK, oval=True, on=True, label=str(i + 1)),
                  T(x + 0.3, y + 1.1, w - 0.6, hh + 0.04, q["head"], hs, True, on=True), T(x + 0.3, y + 1.1 + hh + 0.2, w - 0.6, th + 0.04, q.get("text", ""), 18, color="333333", on=True)]
    elif k == "table":
        b.append(dict(kind="table", x=MX, y=top, w=CW, h=bottom - top, rows=s["rows"], widths=s.get("widths"), highlight=s.get("highlight")))
    return b, dark


def table_plan(t):
    n = len(t["rows"][0])
    ws = t["widths"] or [1] * n
    ws = [t["w"] * v / sum(ws) for v in ws]
    size = 18
    while True:
        hs = [max(height(str(c), size, w - 0.3, i == 0) for c, w in zip(r, ws)) + 0.24 for i, r in enumerate(t["rows"])]
        if sum(hs) <= t["h"] or size <= 14:
            return ws, hs, size
        size -= 1


TITLE, TOP = [32], [2.0]


def stray(t, size):
    """a single short word alone on the last line of a title"""
    cur = []
    for word in t.split():
        if cur and width(" ".join(cur + [word]), size, True) > CW * 0.97:
            cur = [word]
        else:
            cur.append(word)
    return lines(t, size, CW, True) > 1 and width(" ".join(cur), size, True) < CW * 0.2


def pick_title_size(deck):
    """one size for every content slide, so titles don't jump around"""
    ts = [s.get("title", "") for s in deck["slides"] if s["type"] not in ("title", "close")]
    TITLE[0] = min((32, 30, 28), key=lambda z: (sum(stray(t, z) for t in ts), -z))
    TOP[0] = 2.0 if any(lines(t, TITLE[0], CW, True) > 1 for t in ts) else 1.6


# ---------- checks ----------
def check(deck, notes):
    bad, tips, titles = [], [], []
    src = set()
    if notes:
        src = {v for v in figures(notes)}
    for i, s in enumerate(deck["slides"], 1):
        say = lambda m: bad.append(f"Slide {i}: {m}")
        t = s.get("title", "")
        if s["type"] not in ("title", "close", "chart", "number", "compare", "steps", "table"):
            say(f'unknown type "{s["type"]}"'); continue
        if t.lower().strip(" .") in TOPIC or len(t.split()) < 4:
            say(f'the title "{t}" is a label. Say the point in a sentence.')
        if t.endswith("."):
            say("no period at the end of a title.")
        if t.lower() in titles:
            say("same title as another slide.")
        titles.append(t.lower())
        if len(s.get("notes", "").split()) < 25:
            say("speaker notes are missing or under 25 words.")
        b, _ = layout(s, "D4181F")
        tmax = [q for q in b if q.get("title")][0]
        if lines(t, tmax["size"], tmax["w"], True) > (3 if s["type"] == "title" else 2):
            say("title runs past two lines. Cut it.")
        words = 0
        for q in b:
            if q["kind"] == "text" and q["text"]:
                words += len(q["text"].split())
                need = height(q["text"], q["size"], q["w"], q["bold"])
                if need > q["h"] + 0.08:
                    say(f'text doesn\'t fit: "{q["text"][:45]}" needs {need:.1f} in, has {q["h"]:.1f}.')
                longest = max(q["text"].split(), key=len, default="")
                if width(longest, q["size"], q["bold"]) > q["w"]:
                    say(f'the word "{longest}" is wider than its box.')
                if q["size"] < 16 and not q.get("small"):
                    say("type under 16 point.")
            if q["x"] < -0.01 or q["y"] < -0.01 or q["x"] + q["w"] > SW + 0.01 or q["y"] + q["h"] > SH - 0.3 + (0.2 if q.get("small") else 0):
                say(f'something runs off the slide: "{str(q.get("text", q["kind"]))[:40]}"')
        free = [q for q in b if not q.get("on") and (q["kind"] != "text" or q["text"])]
        for m in range(len(free)):
            for n in range(m + 1, len(free)):
                p, q = free[m], free[n]
                if p["x"] < q["x"] + q["w"] - .02 and q["x"] < p["x"] + p["w"] - .02 and p["y"] < q["y"] + q["h"] - .02 and q["y"] < p["y"] + p["h"] - .02:
                    say(f'two things overlap: "{str(p.get("text", p["kind"]))[:30]}" and "{str(q.get("text", q["kind"]))[:30]}"')
        if words > 75 and s["type"] != "table":
            say(f"{words} words. Keep it under 75 and move the rest to the notes.")
        if s["type"] == "chart":
            c = s["chart"]
            if c.get("kind") not in ("bar", "column", "line"):
                say("chart kind has to be bar, column or line.")
            for z in c["series"]:
                if len(z["values"]) != len(c["labels"]):
                    say(f'chart "{z["name"]}" has {len(z["values"])} numbers for {len(c["labels"])} labels.')
            if c.get("highlight") and c["highlight"] not in c["labels"]:
                say(f'highlight "{c["highlight"]}" isn\'t one of the labels.')
            if len(c["labels"]) > 12 and c["kind"] != "line":
                say("more than 12 bars. Group the small ones.")
            if len(c["series"]) > 3:
                say("more than 3 sets of numbers on one chart. Split it.")
        if s["type"] == "steps" and not 2 <= len(s["steps"]) <= 5:
            say("use 2 to 5 steps.")
        if s["type"] == "table":
            q = b[-1] if b[-1]["kind"] == "table" else [z for z in b if z["kind"] == "table"][0]
            if len({len(r) for r in s["rows"]}) > 1:
                say("table rows have different numbers of columns.")
            elif sum(table_plan(q)[1]) > q["h"]:
                say("table is too long. Split it.")
        if notes:
            shown = [z["text"] for z in b if z["kind"] == "text" and not z.get("small")]
            if s["type"] == "chart":
                shown += [f"{v:g}" for z in s["chart"]["series"] for v in z["values"]]
            if s["type"] == "table":
                shown += [str(c) for r in s["rows"] for c in r]
            okay = src | figures(s.get("math", ""))
            lost = sorted({f for f in figures("\n".join(shown)) if f not in okay and not (f.isdigit() and int(f) < 10)})
            if lost:
                say(f"these numbers aren't in the notes: {', '.join(lost)}. Fix them, or show the working in \"math\".")
        holes = [h for h in re.findall(r"\[[a-zA-Z][^\]\"]+\]", " ".join(q["text"] for q in b if q["kind"] == "text") + s.get("notes", ""))]
        tips += [f"Slide {i}: fill in {h}" for h in holes]
        if "—" in json.dumps(s, ensure_ascii=False):
            say("long dash found. Use a comma or a period.")
    if deck["slides"][0]["type"] != "title":
        bad.append("Start with a title slide.")
    if deck["slides"][-1]["type"] != "close":
        bad.append("End with a close slide that asks for something.")
    return bad, tips


def figures(t):
    out = set()
    for m in re.findall(r"\d[\d,]*(?:\.\d+)?", str(t)):
        v = m.replace(",", "").rstrip(".")
        out.add(f"{float(v):g}" if float(v) < 1e6 else str(int(float(v))))
    return out


def fmt(v, f):
    if "%" in f:
        return f"{v * 100:.0f}%"
    d = 2 if ".00" in f else 0
    return ("$" if "$" in f else "") + (f"{v:,.{d}f}" if d or float(v).is_integer() else f"{v:,.1f}")


def alt(c):
    f = c.get("format", "#,##0")
    return f'{c["kind"]} chart. ' + " ".join(z["name"] + ": " + ", ".join(f"{a} {fmt(v, f)}" for a, v in zip(c["labels"], z["values"])) + "." for z in c["series"])


# ---------- PowerPoint ----------
def to_pptx(deck, out, accent):
    from pptx import Presentation
    from pptx.chart.data import CategoryChartData
    from pptx.dml.color import RGBColor
    from pptx.enum.chart import XL_CHART_TYPE as CT, XL_LABEL_POSITION as LP, XL_LEGEND_POSITION as LG, XL_TICK_MARK as TM
    from pptx.enum.shapes import MSO_SHAPE as SHP
    from pptx.enum.text import MSO_ANCHOR, PP_ALIGN
    from pptx.util import Inches as I, Pt
    C = RGBColor.from_string
    P = Presentation()
    P.slide_width, P.slide_height = I(SW), I(SH)
    P.core_properties.title = deck["slides"][0]["title"]
    P.core_properties.author = deck.get("author", "")
    for rel in P.slide_masters[0].part.rels.values():     # fonts and colors live in the theme, so the owner can change them in one place
        if rel.reltype.endswith("/theme"):
            x = rel.target_part._blob.decode("utf8")
            x = re.sub(r'(<a:(?:major|minor)Font>\s*<a:latin typeface=")[^"]*', r"\1Arial", x)
            for n, v in (("accent1", accent), ("accent2", "4A4A4A"), ("accent3", "B5B5B5"), ("dk2", INK)):
                x = re.sub(rf"(<a:{n}>).*?(</a:{n}>)", rf'\1<a:srgbClr val="{v}"/>\2', x, flags=re.S)
            rel.target_part._blob = x.encode("utf8")
    lay = P.slide_layouts[5]                              # Title Only
    for ph in list(lay.placeholders):
        if ph.placeholder_format.type == 1 or ph.placeholder_format.idx == 0:
            ph.left, ph.top, ph.width, ph.height = I(MX), I(0.55), I(CW), I(1.15)
        else:
            ph._element.getparent().remove(ph._element)
    ids = P.slide_masters[0].slide_layouts                # keep one clean layout
    for l in [l for l in ids if l != lay]:
        ids.remove(l)
    for ph in P.slide_masters[0].placeholders:
        k = SW / 10
        ph.left, ph.width = int(ph.left * k), int(ph.width * k)

    def put(tf, text, size, bold, color):
        tf.word_wrap = True
        tf.margin_left = tf.margin_right = tf.margin_top = tf.margin_bottom = 0
        tf.vertical_anchor = MSO_ANCHOR.TOP
        for j, t in enumerate(str(text).split("\n")):
            p = tf.paragraphs[0] if j == 0 else tf.add_paragraph()
            p.alignment = PP_ALIGN.LEFT
            r = p.add_run(); r.text = t
            r.font.size, r.font.bold, r.font.color.rgb = Pt(size), bold, C(color)

    for num, s in enumerate(deck["slides"], 1):
        sl = P.slides.add_slide(lay)
        b, dark = layout(s, accent)
        if dark:
            sl.background.fill.solid(); sl.background.fill.fore_color.rgb = C(INK)
        for q in b:
            x, y, w, h = (I(q[n]) for n in "xywh")
            if q["kind"] == "text" and not q["text"]:
                continue
            if q.get("title"):
                t = sl.shapes.title
                t.left, t.top, t.width, t.height = x, y, w, h
                put(t.text_frame, q["text"], q["size"], True, q["color"])
            elif q["kind"] == "text":
                put(sl.shapes.add_textbox(x, y, w, h).text_frame, q["text"], q["size"], q["bold"], q["color"])
            elif q["kind"] == "rect":
                sh = sl.shapes.add_shape(SHP.OVAL if q.get("oval") else SHP.ROUNDED_RECTANGLE, x, y, w, h)
                if not q.get("oval"):
                    sh.adjustments[0] = min(0.5, 0.12 / min(q["w"], q["h"]))
                sh.fill.solid(); sh.fill.fore_color.rgb = C(q["fill"]); sh.line.fill.background(); sh.shadow.inherit = False
                if q.get("label"):
                    put(sh.text_frame, q["label"], 18, True, "FFFFFF")
                    sh.text_frame.vertical_anchor = MSO_ANCHOR.MIDDLE; sh.text_frame.paragraphs[0].alignment = PP_ALIGN.CENTER
            elif q["kind"] == "chart":
                c = q["chart"]
                d = CategoryChartData(number_format=c.get("format", "#,##0")); d.categories = c["labels"]
                for z in c["series"]:
                    d.add_series(z["name"], z["values"])
                g = sl.shapes.add_chart({"bar": CT.BAR_CLUSTERED, "column": CT.COLUMN_CLUSTERED, "line": CT.LINE_MARKERS}[c["kind"]], x, y, w, h, d)
                g._element.nvGraphicFramePr.cNvPr.set("descr", alt(c)); g.name = "Chart: " + s["title"][:60]
                ch = g.chart
                ch.font.size, ch.font.color.rgb = Pt(16), C("333333")
                ch.has_title = False
                many = len(c["series"]) > 1
                ch.has_legend = many
                if many:
                    ch.legend.position, ch.legend.include_in_layout = LG.TOP, False; ch.legend.font.size = Pt(16)
                va, ca = ch.value_axis, ch.category_axis
                va.has_major_gridlines = va.visible = False
                if c["kind"] != "line":
                    va.minimum_scale = min(0, min(v for z in c["series"] for v in z["values"]))
                ca.major_tick_mark = TM.NONE; ca.format.line.color.rgb = C("BDBDBD"); ca.tick_labels.font.size = Pt(16)
                if c["kind"] == "bar":
                    ca.reverse_order = True
                tones = [accent, "8A8A8A", "1A1A1A"] if c["kind"] == "line" else (["B5B5B5", "4A4A4A", "1A1A1A"] if many else ["4A4A4A"])
                pl = ch.plots[0]
                if c["kind"] != "line":
                    pl.gap_width, pl.overlap = (60 if not many else 70), (0 if not many else -5)
                for j, z in enumerate(pl.series):
                    if c["kind"] == "line":
                        z.format.line.color.rgb = C(tones[j]); z.format.line.width = Pt(3); z.smooth = False
                        z.marker.format.fill.solid(); z.marker.format.fill.fore_color.rgb = C(tones[j]); z.marker.format.line.color.rgb = C(tones[j]); z.marker.size = 8
                    else:
                        z.format.fill.solid(); z.format.fill.fore_color.rgb = C(tones[j]); z.invert_if_negative = False
                        if c.get("highlight") and j == len(c["series"]) - 1:
                            pt = z.points[c["labels"].index(c["highlight"])]
                            pt.format.fill.solid(); pt.format.fill.fore_color.rgb = C(accent)
                    vals = c["series"][j]["values"]
                    if c["kind"] == "line" and len(vals) > 5:   # label the ends, the top and the bottom. The rest is noise.
                        for m in {0, len(vals) - 1, vals.index(max(vals)), vals.index(min(vals))}:
                            q1 = z.points[m].data_label
                            q1.position = LP.BELOW if vals[m] == min(vals) else LP.ABOVE
                            rr = q1.text_frame.paragraphs[0].add_run(); rr.text = fmt(vals[m], c.get("format", "#,##0"))
                            rr.font.size, rr.font.bold, rr.font.color.rgb = Pt(16), True, C(INK)
                        continue
                    dl = z.data_labels
                    dl.show_value = True; dl.number_format, dl.number_format_is_linked = c.get("format", "#,##0"), False
                    dl.font.size, dl.font.bold, dl.font.color.rgb = Pt(16), True, C(INK)
                    dl.position = LP.ABOVE if c["kind"] == "line" else LP.OUTSIDE_END
            elif q["kind"] == "table":
                ws, hs, size = table_plan(q)
                g = sl.shapes.add_table(len(q["rows"]), len(ws), x, y, w, I(sum(hs)))
                tb = g.table
                tb.horz_banding = False
                for j, v in enumerate(ws):
                    tb.columns[j].width = I(v)
                for r, row in enumerate(q["rows"]):
                    tb.rows[r].height = I(hs[r])
                    hot = q["highlight"] and str(row[0]) == q["highlight"]
                    for j, v in enumerate(row):
                        cell = tb.cell(r, j)
                        put(cell.text_frame, v, size, r == 0 or bool(hot), "FFFFFF" if r == 0 or hot else INK)
                        cell.margin_left = cell.margin_right = I(0.15); cell.margin_top = cell.margin_bottom = I(0.08)
                        cell.vertical_anchor = MSO_ANCHOR.MIDDLE
                        cell.fill.solid(); cell.fill.fore_color.rgb = C(INK if r == 0 else accent if hot else "FFFFFF" if r % 2 else PALE)
                        if r and re.fullmatch(r"[$+\-]?[\d,.]+%?", str(v)) or (r == 0 and j and re.fullmatch(r"[$+\-]?[\d,.]+%?", str(q["rows"][1][j]))):
                            cell.text_frame.paragraphs[0].alignment = PP_ALIGN.RIGHT
        if num > 1:                                       # slide number that updates itself
            tb = sl.shapes.add_textbox(I(SW - MX - 0.8), I(6.85), I(0.8), I(0.28))
            put(tb.text_frame, "", 12, False, "9A9A9A" if dark else MUTE)
            from lxml import etree
            p = tb.text_frame.paragraphs[0]; p.alignment = PP_ALIGN.RIGHT
            for r in list(p._p):
                if r.tag.endswith("}r"):
                    p._p.remove(r)
            p._p.append(etree.fromstring('<a:fld xmlns:a="http://schemas.openxmlformats.org/drawingml/2006/main" id="{B6F15528-21DE-4FAA-801E-634DDDAF4B2B}" type="slidenum"><a:rPr lang="en-US" sz="1200"><a:solidFill><a:srgbClr val="%s"/></a:solidFill></a:rPr><a:t>%d</a:t></a:fld>' % ("B5B5B5" if dark else MUTE, num)))
        n = s.get("notes", "") + (("\n\nWhere the numbers come from: " + s["math"]) if s.get("math") else "")
        sl.notes_slide.notes_text_frame.text = n
    P.save(out)


def reopen(out, n):
    """Open the saved file again and make sure what we meant is really in it."""
    from pptx import Presentation
    P, bad = Presentation(out), []
    if len(P.slides) != n:
        bad.append(f"The file has {len(P.slides)} slides, expected {n}.")
    for i, s in enumerate(P.slides, 1):
        if not (s.shapes.title and s.shapes.title.text_frame.text.strip()):
            bad.append(f"Slide {i}: no title in the saved file.")
        if not s.notes_slide.notes_text_frame.text.strip():
            bad.append(f"Slide {i}: no notes in the saved file.")
        for q in s.shapes:
            if q.left < 0 or q.top < 0 or q.left + q.width > P.slide_width + 9000 or q.top + q.height > P.slide_height + 9000:
                bad.append(f'Slide {i}: "{q.name}" is off the slide.')
            if q.is_placeholder and q.has_text_frame and not q.text_frame.text.strip():
                bad.append(f'Slide {i}: empty "{q.name}" box left behind.')
    return bad


# ---------- fallback ----------
def to_html(deck, out, accent):
    e = html.escape
    o = [f'<!doctype html><html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>{e(deck["slides"][0]["title"])}</title><style>body{{margin:0;background:#ddd;font-family:Arial,Helvetica,sans-serif}}'
         '.s{width:min(100vw,1280px);margin:0 auto 18px;background:#fff;display:block}details{max-width:1240px;margin:-8px auto 30px;padding:0 20px;font-size:17px;line-height:1.5}@page{size:13.333in 7.5in;margin:0}@media print{details{display:none}.s{width:100%;margin:0;break-after:page}}</style>']

    def txt(x, y, t, size, w, bold, color, right=False):
        cur, ls = "", []
        for para in str(t).split("\n"):
            cur = ""
            for word in para.split(" "):
                nx = (cur + " " + word).strip()
                if width(nx, size, bold) > w * 0.97 and cur:
                    ls.append(cur); cur = word
                else:
                    cur = nx
            ls.append(cur)
        return "".join(f'<text x="{x * 72 + (w * 72 if right else 0):.1f}" y="{y * 72 + size * (0.93 + 1.19 * j):.1f}" font-size="{size}" fill="#{color}"{" font-weight=" + chr(34) + "700" + chr(34) if bold else ""}{" text-anchor=" + chr(34) + "end" + chr(34) if right else ""}>{e(l)}</text>' for j, l in enumerate(ls))
    for i, s in enumerate(deck["slides"], 1):
        b, dark = layout(s, accent)
        o.append(f'<svg class="s" viewBox="0 0 960 540" role="img" aria-label="{e("Slide %d: %s" % (i, s["title"]))}"><rect width="960" height="540" fill="#{INK if dark else "FFFFFF"}"/>')
        for q in b:
            if q["kind"] == "text":
                o.append(txt(q["x"], q["y"], q["text"], q["size"], q["w"], q["bold"], q["color"]))
            elif q["kind"] == "rect":
                r = q["w"] * 36 if q.get("oval") else 8
                o.append(f'<rect x="{q["x"] * 72:.1f}" y="{q["y"] * 72:.1f}" width="{q["w"] * 72:.1f}" height="{q["h"] * 72:.1f}" rx="{r:.1f}" fill="#{q["fill"]}"/>' + (txt(q["x"] + 0.2, q["y"] + 0.12, q["label"], 18, 1, True, "FFFFFF") if q.get("label") else ""))
            elif q["kind"] == "table":
                ws, hs, size = table_plan(q); y = q["y"]
                for r, row in enumerate(q["rows"]):
                    hot = q["highlight"] and str(row[0]) == q["highlight"]; x = q["x"]
                    o.append(f'<rect x="{x * 72:.1f}" y="{y * 72:.1f}" width="{q["w"] * 72:.1f}" height="{hs[r] * 72:.1f}" fill="#{INK if r == 0 else accent if hot else "FFFFFF" if r % 2 else PALE}"/>')
                    for c, w in zip(row, ws):
                        o.append(txt(x + 0.15, y + 0.12, c, size, w - 0.3, r == 0 or bool(hot), "FFFFFF" if r == 0 or hot else INK)); x += w
                    y += hs[r]
            elif q["kind"] == "chart":                    # bars drawn sideways for every kind: easy to read and nothing to install
                c = q["chart"]; f = c.get("format", "#,##0"); ns = len(c["series"])
                top = max(max(z["values"]) for z in c["series"]) or 1
                head = 0.45 if ns > 1 else 0
                step = (q["h"] - head) / len(c["labels"]); bh = min(0.5, step * 0.75 / ns); lw = 2.1
                tones = ["B5B5B5", "4A4A4A", "1A1A1A"] if ns > 1 else ["4A4A4A"]
                for j, z in enumerate(c["series"]):
                    if ns > 1:
                        o.append(f'<rect x="{(q["x"] + lw + j * 2.4) * 72:.1f}" y="{(q["y"] + 0.05) * 72:.1f}" width="13" height="13" fill="#{tones[j]}"/>' + txt(q["x"] + lw + j * 2.4 + 0.28, q["y"] + 0.02, z["name"], 14, 2.1, False, "333333"))
                    for a, (l, v) in enumerate(zip(c["labels"], z["values"])):
                        y = q["y"] + head + a * step + (step - bh * ns) / 2 + j * bh
                        w = max(0.03, (q["w"] - lw - 1.1) * max(v, 0) / top)
                        hot = l == c.get("highlight") and j == ns - 1
                        o.append(f'<rect x="{(q["x"] + lw) * 72:.1f}" y="{y * 72:.1f}" width="{w * 72:.1f}" height="{bh * 72 - 2:.1f}" rx="3" fill="#{accent if hot else tones[j]}"/>' + txt(q["x"] + lw + w + 0.1, y + bh / 2 - 0.13, fmt(v, f), 16, 2, True, INK))
                        if j == 0:
                            o.append(txt(q["x"], q["y"] + head + a * step + step / 2 - 0.13, l, 16, lw - 0.12, False, "333333", True))
        o.append(f'</svg><details><summary>What to say on slide {i}</summary><p>{e(s.get("notes", ""))}</p><p>{e(s.get("math", ""))}</p></details>')
    open(out, "w", encoding="utf-8").write("".join(o) + "</html>")


def main():
    a = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    a.add_argument("deck"); a.add_argument("out"); a.add_argument("--notes"); a.add_argument("--pictures"); a.add_argument("--html", action="store_true", help="make the browser version on purpose")
    a = a.parse_args()
    with open(a.deck, encoding="utf-8") as f:
        deck = json.load(f)
    accent = deck.get("accent", "D4181F").lstrip("#").upper()
    notes = open(a.notes, encoding="utf-8").read() if a.notes else ""
    pick_title_size(deck)
    bad, tips = check(deck, notes)
    if bad:
        print("NOT BUILT. Fix these first:"); print(*(" - " + b for b in bad), sep="\n"); return 1
    out = a.out
    try:
        if a.html:
            raise ImportError
        import pptx  # noqa
        to_pptx(deck, out, accent)
        bad = reopen(out, len(deck["slides"]))
    except ImportError:
        out = os.path.splitext(a.out)[0] + ".html"
        to_html(deck, out, accent)
        if not a.html:
            print("python-pptx isn't on this computer, so I made a browser version. For PowerPoint: pip install python-pptx, then run this again.")
    print(f'Saved {out}: {len(deck["slides"])} slides, notes on every one.')
    print("Checks: fit, overlap, edges, titles, notes, charts" + (", numbers against your notes" if notes else " (no --notes file, so numbers weren't checked)") + (": FAILED" if bad else ": all passed"))
    print(*(" - " + t for t in bad + tips), sep="\n") if bad or tips else None
    if a.pictures and out.endswith(".pptx"):
        exe = shutil.which("soffice") or shutil.which("libreoffice") or ("/Applications/LibreOffice.app/Contents/MacOS/soffice" if os.path.exists("/Applications/LibreOffice.app") else None)
        if not exe or not shutil.which("pdftoppm"):
            print("No pictures: LibreOffice or pdftoppm isn't here. Open the deck and look at every slide.")
        else:
            os.makedirs(a.pictures, exist_ok=True)
            with tempfile.TemporaryDirectory() as t:
                subprocess.run([exe, "--headless", f"-env:UserInstallation=file://{t}/p", "--convert-to", "pdf", "--outdir", t, out], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=180)
                subprocess.run(["pdftoppm", "-r", "80", "-png", os.path.join(t, os.path.splitext(os.path.basename(out))[0] + ".pdf"), os.path.join(a.pictures, "slide")])
            print("Pictures in", a.pictures)
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
