"""Takes the pictures and looks for trouble. Used by make.py. Needs Playwright.
Finds: text cut off or too big for its space, text on text, type too small for a phone,
weak contrast, blanks, one lonely word on a line, blurry photos, big empty slides."""
import os, sys

SMALL = 32      # on a phone a slide is about a third of its real size, so this is about 11 points
JS = r"""
(small) => {
 const res={};
 for(const art of document.querySelectorAll('.s')){
 const out=[],A=art.getBoundingClientRect();res[art.dataset.i]=out;
 const say=(e,t)=>out.push('"'+e.textContent.trim().replace(/\s+/g,' ').slice(0,44)+'" '+t);
 const leaves=[...art.querySelectorAll('*')].filter(e=>!e.closest('svg')&&!e.closest('[data-art]')&&[...e.childNodes].some(n=>n.nodeType===3&&n.textContent.trim())&&getComputedStyle(e).display!=='none'&&e.offsetParent);
 const tight=e=>{const r=document.createRange(),b=[];for(const n of e.childNodes)if(n.nodeType===3&&n.textContent.trim()){r.selectNodeContents(n);b.push(...r.getClientRects())}return b.filter(x=>x.width>1)};
 const parse=c=>{let m=c.match(/color\(srgb ([\d.]+) ([\d.]+) ([\d.]+)/);if(m)return m.slice(1,4).map(x=>x*255);m=c.match(/[\d.]+/g);return m?m.map(Number):[0,0,0,0]};
 const lum=c=>{const v=c.slice(0,3).map(x=>{x/=255;return x<=.03928?x/12.92:((x+.055)/1.055)**2.4});return .2126*v[0]+.7152*v[1]+.0722*v[2]};
 const boxes=[];let low=A.top;
 for(const e of leaves){
  const s=getComputedStyle(e),fs=parseFloat(s.fontSize),b=tight(e);if(!b.length)continue;
  if(fs<small)say(e,'is too small to read on a phone ('+Math.round(fs)+', needs '+small+').');
  const L=Math.min(...b.map(x=>x.left)),R=Math.max(...b.map(x=>x.right)),T=Math.min(...b.map(x=>x.top+x.height*.18)),B=Math.max(...b.map(x=>x.bottom-x.height*.18));
  if(L<A.left+36||R>A.right-36||T<A.top+30||B>A.bottom-30)say(e,'is too close to the edge or runs off it.');
  for(let n=e;n&&n!==art;n=n.parentElement){if(n.dataset.fit!==undefined){const k=n.firstElementChild;if(k.offsetHeight>n.clientHeight+4||k.scrollWidth>n.clientWidth+4){say(n,'has too many words for its space. Cut some.');break}}}
  let bg=null,g=null;
  for(let n=e;n;n=n.parentElement){const o=getComputedStyle(n),c=parse(o.backgroundColor);if(n===e&&e.tagName==='EM'&&o.backgroundImage!=='none')continue;if((c.length<4||c[3]>.95)&&o.backgroundColor!=='rgba(0, 0, 0, 0)'){bg=c;break}}
  if(e.tagName==='EM'&&s.backgroundImage!=='none'){const h=s.getPropertyValue('--embg').trim().match(/#(..)(..)(..)/);if(h)bg=h.slice(1).map(x=>parseInt(x,16))}
  if(bg){const a=lum(parse(s.color)),q=lum(bg),k=(Math.max(a,q)+.05)/(Math.min(a,q)+.05),need=fs>=60?3:4.5;if(k<need-.05)say(e,'is hard to read on its background ('+k.toFixed(1)+', needs '+need+').')}
  if(/\[[^\]]+\]/.test(e.textContent))say(e,'still has a blank to fill in.');
  for(const x of b)boxes.push({e,l:x.left,r:x.right,t:x.top+x.height*.26,b:x.bottom-x.height*.26});
 }
 /* does the content fit between the header and the footer? */
 const box=art.querySelector('.in'),ib=box.getBoundingClientRect(),ps=getComputedStyle(box);
 const bottom=Math.max(...[...box.children].filter(c=>getComputedStyle(c).position!=='absolute').map(c=>c.getBoundingClientRect().bottom));
 if(bottom>ib.bottom+6)out.push('There is too much on this slide. It runs '+Math.round(bottom-ib.bottom)+' past its space. Cut words or lines.');
 for(const f of art.querySelectorAll('.fit'))if(f.clientHeight<60)out.push('The headline has no room left. Cut the text under it.');
 for(const h of art.querySelectorAll('.hd')){const d=h.matches('.fit')?h.firstElementChild:h;const r=document.createRange();r.selectNodeContents(d);
  const rows={};for(const q of r.getClientRects())if(q.width>1){const y=Math.round((q.top+q.height/2)/20);const k=Object.keys(rows).find(z=>Math.abs(z-y)<2)??y;(rows[k]=rows[k]||[]).push(q)}
  const ws=Object.keys(rows).map(Number).sort((a,b)=>a-b).map(k=>Math.max(...rows[k].map(q=>q.right))-Math.min(...rows[k].map(q=>q.left)));
  if(ws.length>2&&ws.at(-1)<.2*Math.max(...ws))say(h,'leaves one small word alone on the last line. Reword it.')}
 const hit=new Set();
 for(let i=0;i<boxes.length;i++)for(let j=i+1;j<boxes.length;j++){const p=boxes[i],q=boxes[j];if(p.e===q.e||p.e.contains(q.e)||q.e.contains(p.e))continue;
  if(Math.min(p.r,q.r)-Math.max(p.l,q.l)>4&&Math.min(p.b,q.b)-Math.max(p.t,q.t)>4){const k=p.e.textContent+q.e.textContent;if(!hit.has(k)){hit.add(k);say(p.e,'is on top of "'+q.e.textContent.trim().slice(0,30)+'".')}}}
 for(const i of art.querySelectorAll('.pic img')){if(!i.naturalWidth)out.push('The photo did not load.');
  else{const r=i.getBoundingClientRect();if(Math.max(r.width/i.naturalWidth,r.height/i.naturalHeight)>1.5)out.push('The photo is too small and will look blurry ('+i.naturalWidth+' x '+i.naturalHeight+'). Use the original.');if(r.height<.24*A.height)out.push('The photo is squeezed. Cut the words on this slide.')}}
 res[art.dataset.i]=[...new Set(out)];
 }
 return res;
}"""


def run(htmlfile, jobs, W, H, sheet=None):
    from playwright.sync_api import sync_playwright
    with sync_playwright() as p:
        b = None
        for kw in ({}, {"channel": "chrome"}, {"channel": "msedge"}):
            try:
                b = p.chromium.launch(**kw)
                break
            except Exception:
                pass
        if b is None:
            raise ImportError("no browser for playwright")
        pg = b.new_page(viewport={"width": W, "height": H})
        errs = []
        pg.on("pageerror", lambda e: errs.append(str(e)))
        pg.goto("file://" + os.path.abspath(htmlfile) + "#export")
        pg.wait_for_function("window.ready===true", timeout=30000)
        found = {int(k): v for k, v in pg.evaluate(JS, SMALL).items()}
        for n, png in jobs:
            pg.locator("#s%d" % n).screenshot(path=png)
        if errs:
            found.setdefault(1, []).append("Page error: " + errs[0])
        if sheet:
            import make
            size = "square" if W == H else "portrait"
            h, w2, h2 = make.sheet_page(sheet[0], sheet[1], size)
            t = sheet[2] + ".html"
            open(t, "w", encoding="utf-8").write(h)
            pg.set_viewport_size({"width": w2, "height": h2})
            pg.goto("file://" + os.path.abspath(t))
            pg.wait_for_function("[...document.images].every(i=>i.complete&&i.naturalWidth)", timeout=15000)
            pg.screenshot(path=sheet[2])
            os.remove(t)
        b.close()
    return found
