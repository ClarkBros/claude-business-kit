#!/usr/bin/env python3
"""Show what changed between two versions, and catch facts that moved. Standard library only.

  python3 changes.py before.txt after.txt
  python3 changes.py before.txt after.txt --html changes.html   a page with cuts in red and adds in green
  python3 changes.py before.txt after.txt --level light         light, normal or heavy: how much may change

Warns when a number, date, link, email, name or quoted line is different, when "not" goes
missing, and when so much changed that it may not sound like them any more."""
import argparse, difflib, html, re, sys
from collections import Counter

LIMIT = {"light": .18, "normal": .40, "heavy": 1.0}
STIFF = ["i hope this email finds you well", "i hope this finds you well", "please do not hesitate", "utilize", "leverage", "delve", "seamless", "robust", "in order to", "at this point in time", "furthermore", "moreover", "i wanted to reach out", "touch base", "circle back", "as per", "kindly", "\u2014"]


def words(t):
    return re.findall(r"\n+|[^\s]+", t.strip())


def facts(t):
    f = {"number": re.findall(r"[$\u20ac\u00a3]?\d[\d,.:/]*\d%?|[$\u20ac\u00a3]?\d%?", t),
         "link or email": re.findall(r"https?://\S+|www\.\S+|[\w.+-]+@[\w-]+\.[\w.]+", t),
         "quote": [re.sub(r"\W+", " ", q.lower()).strip() for q in re.findall(r"[\"\u201c]([^\"\u201d]{4,})[\"\u201d]", t)]}
    names = []
    for s in re.split(r"(?<=[.!?:])\s+|\n+", t):
        w = re.findall(r"[A-Za-z][\w'\u2019-]*", s)
        names += [re.sub(r"['\u2019]s$", "", x) for i, x in enumerate(w) if i > 0 and x[0].isupper() and not re.match(r"I(['\u2019]|$)", x)]
    f["name"] = names
    f["no or not"] = re.findall(r"\b(?:not|never|no|nobody|nothing|cannot|without)\b|n['\u2019]t\b|'nt\b|\b(?:ca|do|wo|is|are|does|did|was|were|should|could|would|have|has|ai)nt\b", t, re.I)
    f["no or not"] = ["not"] * len(f["no or not"])
    return f


def key(k, x):
    return x.lower().rstrip(".,:;)") if k != "number" else x.rstrip(".,:/").replace(",", "")


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("before")
    ap.add_argument("after")
    ap.add_argument("--html")
    ap.add_argument("--level", choices=LIMIT, default="normal")
    a = ap.parse_args()
    x, y = (open(p, encoding="utf-8-sig").read() for p in (a.before, a.after))
    px, py = ([q for q in re.split(r"\n\s*\n", t.strip())] for t in (x, y))
    if len(px) != len(py):
        px, py = [x.strip()], [y.strip()]
    md, ht, n, touched, real, total = [], [], 0, 0, 0, 0
    for u, v in zip(px, py):
        A, B = words(u), words(v)
        real += sum(w.strip() != "" for w in A)
        total += sum(w.strip() != "" for w in B)
        ops = []
        for op, i, j, k, l in difflib.SequenceMatcher(None, A, B, autojunk=False).get_opcodes():
            ops.append([op != "equal", A[i:j], B[k:l]])
        # one lonely kept word between two changes reads as noise, so fold it in
        z = 1
        while z < len(ops) - 1:
            if not ops[z][0] and len(ops[z][1]) == 1 and ops[z - 1][0] and ops[z + 1][0] and "\n" not in ops[z][1][0]:
                ops[z - 1] = [True, ops[z - 1][1] + ops[z][1] + ops[z + 1][1], ops[z - 1][2] + ops[z][2] + ops[z + 1][2]]
                del ops[z:z + 2]
            else:
                z += 1
        m, h = [], []
        for changed, old, new in ops:
            o, w = " ".join(old), " ".join(new)
            if not changed:
                m.append(w)
                h.append(html.escape(w))
                continue
            n += 1
            touched += sum(q.strip() != "" for q in old)
            if o.strip():
                m.append(f"~~{o.strip()}~~")
                h.append(f"<del>{html.escape(o.strip())}</del>")
            if w.strip():
                m.append(f"**{w.strip()}**")
                h.append(f"<ins>{html.escape(w.strip())}</ins>")
        md.append(re.sub(r" *(\n+) *", r"\1", " ".join(m)))
        ht.append("<p>" + re.sub(r"\s*\n+\s*", "<br>", " ".join(h)) + "</p>")
    share = touched / max(1, real)
    print("\n\n".join(md))
    print(f"\n{n} changes. {share:.0%} of your words were touched. {real} words before, {total} after.")
    warn = []
    f, g = facts(x), facts(y)
    for k in f:
        p, q = Counter(key(k, v) for v in f[k]), Counter(key(k, v) for v in g[k])
        if k == "no or not":
            if p != q:
                warn.append(f'"no" and "not" words went from {sum(p.values())} to {sum(q.values())}. Make sure no sentence flipped its meaning.')
            continue
        low = y.lower() if k == "name" else None
        was = x.lower()
        for v in p - q:
            if k == "name" and re.search(rf"\b{re.escape(v)}", low):
                continue
            warn.append(f"{k} gone or changed: {v}")
        for v in q - p:
            if k == "name" and re.search(rf"\b{re.escape(v)}", was):
                continue
            warn.append(f"{k} that wasn't there before: {v}")
    for s in STIFF:
        if s in y.lower() and s not in x.lower():
            warn.append(f'stiff words they didn\'t write: "{s.replace(chr(8212), "long dash")}"')
    if share > LIMIT[a.level]:
        warn.append(f"{share:.0%} touched is a lot for a {a.level} fix. Put back every change that was only taste.")
    for w in warn:
        print("CHECK:", w)
    if not warn:
        print("Names, numbers, links and quotes are the same as before.")
    if a.html:
        body = "".join(ht)
        open(a.html, "w", encoding="utf-8").write(f"""<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>What changed</title><style>
body{{font:19px/1.65 Georgia,"Times New Roman",serif;color:#1d1d1f;background:#fff;margin:0}}main{{max-width:680px;margin:0 auto;padding:32px 20px 60px}}h1{{font:700 30px/1.15 system-ui,sans-serif;letter-spacing:-.02em;margin:0 0 6px}}.s{{font:16px/1.5 system-ui,sans-serif;color:#55585e;margin:0 0 26px}}p{{margin:0 0 1.1em}}
del{{color:#a3141b;background:#fde8e8;text-decoration:line-through;text-decoration-thickness:1.5px;padding:1px 3px}}ins{{color:#12572f;background:#dff3e5;text-decoration:none;font-weight:600;padding:1px 3px}}h2{{font:700 20px/1.2 system-ui,sans-serif;margin:34px 0 10px;border-top:3px solid #1d1d1f;padding-top:16px}}.c{{white-space:pre-wrap}}button{{font:600 16px system-ui,sans-serif;min-height:46px;padding:0 20px;border:0;border-radius:8px;background:#1d1d1f;color:#fff;cursor:pointer}}button:focus-visible{{outline:3px solid #4c8dff;outline-offset:2px}}</style></head><body><main>
<h1>What changed</h1><p class="s">{n} changes. {share:.0%} of your words were touched. Red is out, green is in.</p>{body}<h2>Clean copy</h2><p class="c" id="c">{html.escape(y.strip())}</p><button type="button" id="b">Copy it</button>
<script>document.getElementById('b').onclick=function(){{var t=document.getElementById('c'),b=this;function ok(){{b.textContent='Copied'}}function sel(){{var r=document.createRange();r.selectNodeContents(t);var s=getSelection();s.removeAllRanges();s.addRange(r);try{{document.execCommand('copy');ok()}}catch(e){{b.textContent='Selected. Press copy'}}}}if(navigator.clipboard)navigator.clipboard.writeText(t.textContent).then(ok,sel);else sel()}}</script></main></body></html>""")
        print("Saved", a.html)


if __name__ == "__main__":
    main()
