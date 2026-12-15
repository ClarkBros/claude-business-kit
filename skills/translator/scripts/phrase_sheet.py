#!/usr/bin/env python3
"""Make a phrase sheet for a trip: one page for the phone and the printer. Standard library only.
  python3 phrase_sheet.py phrases.json --out phrases.html
Tap any phrase and it fills the screen so you can hold it up. See example/made-up-japan.json for the shape."""
import argparse, html, json, sys

CSS = """*{box-sizing:border-box;margin:0}body{font:17px/1.45 "Avenir Next",Avenir,"Segoe UI",Roboto,Helvetica,Arial,sans-serif;color:#191a1f;background:#fff;-webkit-print-color-adjust:exact;print-color-adjust:exact}
main{max-width:1000px;margin:0 auto;padding:26px 20px 60px}h1{font-size:40px;line-height:1.05;letter-spacing:-.025em}.sub{color:#555964;margin:8px 0 22px;max-width:62ch}
.big{background:#191a1f;color:#fff;border:0;width:100%;text-align:left;padding:20px 22px;font:inherit;cursor:pointer;margin:0 0 14px;display:block}.big .l{font-size:27px;line-height:1.5;font-weight:600;display:block}.big .e{color:#c9ccd4;font-size:15px;display:block;margin-top:10px}.big i{font-style:normal;color:#ffd54a;font-size:15px;display:block;margin-bottom:6px;font-weight:600}
.cols{columns:2;column-gap:36px}section{margin-bottom:26px}h2{font-size:21px;letter-spacing:-.01em;border-bottom:4px solid #191a1f;padding-bottom:5px;break-after:avoid}
.p{display:block;width:100%;text-align:left;background:none;border:0;border-bottom:1px solid #d9dbe0;font:inherit;color:inherit;padding:10px 0;cursor:pointer;break-inside:avoid;min-height:44px}.p:hover{background:#f5f5f2}.p .e{display:block;color:#555964;font-size:15px}.p .l{display:block;font-size:22px;font-weight:650;line-height:1.35}.p .s{display:block;color:#b0301c;font-size:16px}.p .n{display:block;color:#555964;font-size:14px}
button:focus-visible{outline:3px solid #2f6fed;outline-offset:2px}table{border-collapse:collapse;width:100%}td{padding:7px 8px 7px 0;border-bottom:1px solid #d9dbe0;vertical-align:top}td.l{font-size:20px;font-weight:650;white-space:nowrap}.nb{display:flex;flex-wrap:wrap;gap:0;margin-top:4px}.nb div{width:20%;padding:7px 0;border-bottom:1px solid #d9dbe0}.nb b{font-size:20px;display:block;line-height:1.2}.nb small{color:#b0301c;font-size:14px}
ul{padding-left:18px;margin-top:8px}li{margin-bottom:6px}.made{color:#555964;font-size:14px;margin-top:20px}
#show{position:fixed;inset:0;background:#191a1f;color:#fff;display:none;flex-direction:column;justify-content:center;padding:28px;z-index:5}#show.on{display:flex}#show .l{font-size:clamp(30px,9vw,92px);font-weight:700;line-height:1.3;overflow-wrap:anywhere}#show.long .l{font-size:clamp(24px,5.6vw,52px)}#show .s{color:#ffd54a;font-size:22px;margin-top:20px}#show .e{color:#c9ccd4;font-size:18px;margin-top:8px}#show div.b{display:flex;gap:12px;margin-top:34px}#show button{font:600 18px system-ui,sans-serif;min-height:52px;padding:0 24px;border:2px solid #fff;background:none;color:#fff;border-radius:8px;cursor:pointer}
@media(max-width:640px){.cols{columns:1}h1{font-size:33px}}
@page{size:letter;margin:.45in}@media print{#show{display:none!important}main{max-width:none;padding:0}body{font-size:11px;line-height:1.3}h1{font-size:25px}.sub{margin:3px 0 9px}.big{padding:10px 14px;margin-bottom:8px}.big .l{font-size:15px}.big .e,.big i{font-size:10px;margin-top:3px}.cols{columns:3;column-gap:20px}section{margin-bottom:11px}h2{font-size:13.5px;border-bottom-width:2px;padding-bottom:2px}.p{padding:4px 0;min-height:0}.p .e,.p .n{font-size:9.5px}.p .l{font-size:13.5px}.p .s{font-size:10.5px}td{padding:3px 5px 3px 0}td.l{font-size:12.5px}.nb div{padding:3px 0}.nb b{font-size:13px}.nb small{font-size:9.5px}li{margin-bottom:2px}.made{font-size:9px;margin-top:6px}}"""


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("data")
    ap.add_argument("--out", default="phrases.html")
    a = ap.parse_args()
    d = json.load(open(a.data, encoding="utf-8"))
    e = lambda s: html.escape(str(s or ""))
    bad = [f'"{p.get("en", "?")}" has no {k}' for s in d["sections"] for p in s["phrases"] for k in ("local", "say") if not p.get(k)]
    bad += [f'card "{c.get("title")}" has no back translation' for c in d.get("cards", []) if not c.get("back")]
    if bad:
        sys.exit("STOPPED: " + "; ".join(bad))
    L = f'lang="{e(d["lang"])}" dir="{"rtl" if d["lang"].split("-")[0] in ("ar", "he", "fa", "ur") else "ltr"}"'
    o = [f'<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>{e(d["title"])}</title><style>{CSS}</style></head><body><main><h1>{e(d["title"])}</h1><p class="sub">{e(d.get("note"))} Tap a phrase and it fills the screen, so you can hold it up.</p>']
    for c in d.get("cards", []):
        o.append(f'<button class="big" type="button" data-l="{e(c["local"])}" data-e="{e(c["back"])}"><i>{e(c["title"])}</i><span class="l" {L}>{e(c["local"])}</span><span class="e">It says: {e(c["back"])}</span></button>')
    o.append('<div class="cols">')
    for s in d["sections"]:
        o.append(f'<section><h2>{e(s["name"])}</h2>')
        for p in s["phrases"]:
            o.append(f'<button class="p" type="button" data-l="{e(p["local"])}" data-s="{e(p["say"])}" data-e="{e(p["en"])}"><span class="e">{e(p["en"])}</span><span class="l" {L}>{e(p["local"])}</span><span class="s">{e(p["say"])}</span>' + (f'<span class="n">{e(p["note"])}</span>' if p.get("note") else "") + "</button>")
        o.append("</section>")
    if d.get("numbers"):
        o.append('<section><h2>Numbers</h2><div class="nb">' + "".join(f'<div><b>{e(n["n"])}</b><small>{e(n["say"])}</small></div>' for n in d["numbers"]) + "</div></section>")
    if d.get("signs"):
        o.append('<section><h2>Signs you\'ll see</h2><table>' + "".join(f'<tr><td class="l" {L}>{e(x["local"])}</td><td>{e(x["en"])}</td></tr>' for x in d["signs"]) + "</table></section>")
    if d.get("manners"):
        o.append("<section><h2>Manners</h2><ul>" + "".join(f"<li>{e(m)}</li>" for m in d["manners"]) + "</ul></section>")
    o.append(f'</div><p class="made">{e(d.get("footer", "Made with Claude. Ask a local to check the important ones."))}</p></main><div id="show" role="dialog" aria-modal="true" aria-label="Phrase"><div class="l" {L}></div><div class="s"></div><div class="e"></div><div class="b"><button type="button" id="hear" hidden>Hear it</button><button type="button" id="shut">Close</button></div></div>')
    o.append("<script>(function(){var s=document.getElementById('show'),q=function(c){return s.querySelector(c)},hear=document.getElementById('hear'),shut=document.getElementById('shut'),from,lang=" + json.dumps(d["lang"]) + ";"
             "function voice(){if(!window.speechSynthesis)return null;return speechSynthesis.getVoices().filter(function(v){return v.lang.replace('_','-').toLowerCase().indexOf(lang.split('-')[0].toLowerCase())===0})[0]}"
             "function close(){s.classList.remove('on');if(window.speechSynthesis)speechSynthesis.cancel();if(from)from.focus()}"
             "document.querySelectorAll('[data-l]').forEach(function(b){b.onclick=function(){from=b;q('.l').textContent=b.dataset.l;q('.s').textContent=b.dataset.s||'';q('.e').textContent=b.dataset.e;s.classList.toggle('long',b.dataset.l.length>34);s.classList.add('on');hear.hidden=!voice();shut.focus()}});"
             "hear.onclick=function(){var v=voice(),u=new SpeechSynthesisUtterance(q('.l').textContent);u.lang=lang;if(v)u.voice=v;u.rate=.85;speechSynthesis.cancel();speechSynthesis.speak(u)};"
             "shut.onclick=close;s.onclick=function(e){if(e.target===s)close()};addEventListener('keydown',function(e){if(e.key==='Escape'&&s.classList.contains('on'))close()})})()</script></body></html>")
    open(a.out, "w", encoding="utf-8").write("".join(o))
    print(f"Saved {a.out}: {sum(len(s['phrases']) for s in d['sections'])} phrases, {len(d.get('cards', []))} cards, {len(d.get('signs', []))} signs")


if __name__ == "__main__":
    main()
