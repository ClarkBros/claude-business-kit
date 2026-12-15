#!/usr/bin/env python3
"""Overflow check and PNG export. Needs Playwright (pip install playwright, then playwright install chromium).
  python3 check.py design.html [design.png]
Looks for: text cut off or outside the page, text on top of text, type too small to read,
weak contrast, empty [brackets], missing pictures, and story text under the app's buttons."""
import os, sys

JS = r"""
() => {
 const out=[], art=document.getElementById('art'), A=art.getBoundingClientRect(), size=document.body.dataset.size;
 const small={square:24,portrait:24,story:30,wide:20,letter:19,a4:19}[size]||20;
 const say=(e,t)=>out.push('"'+e.textContent.trim().replace(/\s+/g,' ').slice(0,40)+'" '+t);
 const vis=e=>{for(let n=e;n&&n!==document.body;n=n.parentElement){const s=getComputedStyle(n);if(s.display==='none'||s.visibility==='hidden'||+s.opacity===0)return false}return true};
 const leaves=[...art.querySelectorAll('*')].filter(e=>!e.closest('svg')&&[...e.childNodes].some(n=>n.nodeType===3&&n.textContent.trim())&&vis(e));
 const tight=e=>{const r=document.createRange(),b=[];for(const n of e.childNodes)if(n.nodeType===3&&n.textContent.trim()){r.selectNodeContents(n);b.push(...r.getClientRects())}return b.filter(x=>x.width>1)};
 const parse=c=>{const m=c.match(/[\d.]+/g);return m?m.map(Number):[0,0,0,0]};
 const lum=c=>{const v=c.slice(0,3).map(x=>{x/=255;return x<=.03928?x/12.92:((x+.055)/1.055)**2.4});return .2126*v[0]+.7152*v[1]+.0722*v[2]};
 const boxes=[];
 for(const e of leaves){
  const s=getComputedStyle(e),fs=parseFloat(s.fontSize),b=tight(e);
  if(!b.length)continue;
  if(fs<small&&!e.closest('[data-small]'))say(e,'is too small to read ('+Math.round(fs)+'px, needs '+small+'). Cut words.');
  const L=Math.min(...b.map(x=>x.left)),R=Math.max(...b.map(x=>x.right)),T=Math.min(...b.map(x=>x.top+x.height*.16)),B=Math.max(...b.map(x=>x.bottom-x.height*.16));
  const turn=e.closest('[data-turn]')?40:0;if(L+turn<A.left+12||R-turn>A.right-12||T<A.top+12||B>A.bottom-12)if(!e.closest('[data-bleed]'))say(e,'runs off the page or touches the edge.');
  for(let n=e;n&&n!==art;n=n.parentElement){const o=getComputedStyle(n),r=n.getBoundingClientRect();
   if(o.overflow!=='visible'&&(R>r.right+3||B>r.bottom+3||L<r.left-3||T<r.top-3)&&!e.closest('[data-bleed]')){say(e,'is cut off by its box.');break}
   const k=n.firstElementChild||n;if(n.dataset.fit!==undefined&&(k.offsetHeight>n.clientHeight+4||k.scrollWidth>n.clientWidth+4)){say(n,'has too many words for its space.');break}}
  if(size==='story'&&(T<A.top+250||B>A.bottom-320))say(e,'sits where a story covers it (top 250px or bottom 320px).');
  let bg=null,photo=false;
  for(let n=e;n;n=n.parentElement){const o=getComputedStyle(n);if(n.dataset.onphoto!==undefined){photo=true;break}const c=parse(o.backgroundColor);if(c.length<4||c[3]>.95){if(c.length>=3&&o.backgroundColor!=='rgba(0, 0, 0, 0)'){bg=c;break}}}
  if(bg&&!photo){const a=lum(parse(s.color)),q=lum(bg),k=(Math.max(a,q)+.05)/(Math.min(a,q)+.05);const need=fs>=40?3:4.5;if(k<need-.05)say(e,'is hard to read on its background (contrast '+k.toFixed(1)+', needs '+need+').')}
  if(/\[[^\]]+\]/.test(e.textContent))say(e,'still has a blank to fill in.');
  for(const x of b)boxes.push({e,x:{l:x.left,r:x.right,t:x.top+x.height*.24,b:x.bottom-x.height*.24}});
 }
 for(const n of art.querySelectorAll('[data-box]')){const s=getComputedStyle(n),r=n.getBoundingClientRect(),k=[...n.children].filter(c=>getComputedStyle(c).position!=='absolute').map(c=>c.getBoundingClientRect());
  const low=Math.max(...k.map(x=>x.bottom)),side=Math.max(...k.map(x=>x.right)),top=Math.min(...k.map(x=>x.top));
  if(low>r.bottom-parseFloat(s.paddingBottom)+6||side>Math.max(r.right,A.right)+6||top<r.top-6)say(n,'is too full for its space. Cut words or lines.')}
 const hit=new Set();
 for(let i=0;i<boxes.length;i++)for(let j=i+1;j<boxes.length;j++){const p=boxes[i],q=boxes[j];if(p.e===q.e||p.e.contains(q.e)||q.e.contains(p.e))continue;
  if(Math.min(p.x.r,q.x.r)-Math.max(p.x.l,q.x.l)>4&&Math.min(p.x.b,q.x.b)-Math.max(p.x.t,q.x.t)>4){const k=p.e.textContent+q.e.textContent;if(!hit.has(k)){hit.add(k);say(p.e,'is on top of "'+q.e.textContent.trim().slice(0,30)+'".')}}}
 for(const i of art.querySelectorAll('img')){if(!i.naturalWidth)out.push('A picture did not load.');
  else{const r=i.getBoundingClientRect();if(!i.src.startsWith('data:image/svg')&&Math.max(r.width/i.naturalWidth,r.height/i.naturalHeight)>1.6&&!i.classList.contains('logo'))out.push('A photo is too small for its spot and will look blurry ('+i.naturalWidth+' x '+i.naturalHeight+'). Use a bigger one.')}}
 return [...new Set(out)];
}"""


def run(path, png=None, W=None, H=None, scale=1, pdf=None):
    from playwright.sync_api import sync_playwright
    with sync_playwright() as p:
        try:
            b = p.chromium.launch()
        except Exception:
            try:
                b = p.chromium.launch(channel="chrome")
            except Exception:
                raise ImportError("no browser for playwright")
        pg = b.new_page(viewport={"width": W or 1080, "height": H or 1350}, device_scale_factor=scale)
        errs = []
        pg.on("pageerror", lambda e: errs.append("Page error: " + str(e)))
        pg.goto("file://" + os.path.abspath(path) + "#export")
        pg.wait_for_function("window.ready===true", timeout=15000)
        probs = pg.evaluate(JS) + errs
        if png:
            pg.locator("#art").screenshot(path=png)
        if pdf:
            pg.pdf(path=pdf, prefer_css_page_size=True, print_background=True)
        b.close()
    return probs


if __name__ == "__main__":
    if len(sys.argv) < 2:
        sys.exit(__doc__)
    r = run(sys.argv[1], sys.argv[2] if len(sys.argv) > 2 else None)
    print("\n".join("FIX: " + x for x in r) or "Checks passed.")
    sys.exit(bool(r))
