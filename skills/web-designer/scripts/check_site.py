#!/usr/bin/env python3
"""Check a one-page business site before it goes live.   python3 check_site.py index.html

FIX    = something is wrong, fix it now.
OWNER  = a fact only the owner has. The page can be shown but not published.
Python 3 only, nothing to install. Exit code 1 if anything is left to FIX.
"""
import json, os, re, sys
from html.parser import HTMLParser

class P(HTMLParser):
    def __init__(s): super().__init__(); s.tags=[]; s.text=[]; s.stack=[]; s.title=""; s.ld=[]; s.labels=0
    def handle_starttag(s,t,a):
        a=dict(a); s.tags.append((t,a))
        if t not in("meta","link","img","br","input","hr","source"): s.stack.append((t,a))
    def handle_endtag(s,t):
        while s.stack:
            if s.stack.pop()[0]==t: break
    def handle_data(s,d):
        t=s.stack[-1] if s.stack else ("",{})
        if t[0]=="title": s.title+=d
        elif t[0]=="script":
            if t[1].get("type")=="application/ld+json": s.ld.append(d)
        elif t[0]!="style" and d.strip(): s.text.append(d.strip())

def lum(h):
    h=h.lstrip("#"); h="".join(c*2 for c in h) if len(h)==3 else h
    v=[int(h[i:i+2],16)/255 for i in(0,2,4)]; v=[x/12.92 if x<=.03928 else((x+.055)/1.055)**2.4 for x in v]
    return .2126*v[0]+.7152*v[1]+.0722*v[2]
digits=lambda s: re.sub(r"\D","",s or "")[-10:]

def check(path):
    raw=open(path,encoding="utf-8").read(); s=re.sub(r"base64,[A-Za-z0-9+/=]+","base64,X",raw); p=P(); p.feed(s)
    fix,owner,ok=[],[],[]
    def t(good,yes,no): (ok if good else fix).append(yes if good else no)
    meta={(a.get("name") or a.get("property")):a.get("content","") for g,a in p.tags if g=="meta"}; text=" ".join(p.text)
    find=lambda n:[a for g,a in p.tags if g==n]
    n=len(p.title.strip()); t(25<=n<=65,"Title is %d characters"%n,"Title is %d characters. Aim for 25 to 65, service and place first"%n)
    n=len(meta.get("description","")); t(70<=n<=160,"Description is %d characters"%n,"Description is %d characters. Aim for 70 to 160"%n)
    t(len(find("h1"))==1,"One main headline","There should be exactly one h1, found %d"%len(find("h1")))
    t("viewport" in meta,"Set up for phones","Missing the viewport tag, it will look tiny on phones")
    t(bool(find("html") and find("html")[0].get("lang")),"Language is set","Add lang to the html tag")
    t(any(a.get("rel")=="canonical" for a in find("link")),"Canonical link is there","Add a canonical link")
    miss=[k for k in("og:title","og:description","og:image","og:url","twitter:card") if not meta.get(k)]
    t(not miss,"Share tags are there","Missing share tags: "+", ".join(miss))
    img=meta.get("og:image","")
    t(img.startswith("http") or "[" in img,"Share picture uses a full address","og:image must be a full https address")
    if "[" not in img and img and not os.path.exists(os.path.join(os.path.dirname(os.path.abspath(path)),os.path.basename(img))): fix.append("Share picture file not found next to the page: "+os.path.basename(img))
    tels=[a["href"][4:] for a in find("a") if a.get("href","").startswith("tel:")]
    book=[a for a in find("a") if re.search(r"book|order|quote|call|appointment|reserve",(a.get("href","")),re.I)]
    t(bool(tels or book),"There is a way to call or book","No call or booking link found")
    t(len({digits(x) or x for x in tels})<=1,"Every call link uses the same number","Call links use different numbers: "+", ".join(sorted(set(tels))))
    if not p.ld: fix.append("No business details for Google (JSON-LD)")
    for raw_ld in p.ld:
        try: d=json.loads(raw_ld)
        except ValueError as e: fix.append("Business details for Google have a typo: %s"%e); continue
        m=[k for k in("@type","name","address","telephone","url") if not d.get(k)]
        t(not m,"Business details for Google are complete","Business details are missing: "+", ".join(m))
        t(not(d.get("aggregateRating") or d.get("review")),"No star rating marked up by the business itself","Take review stars out of the JSON-LD. Google doesn't show stars a business marks up about itself")
        if tels and digits(d.get("telephone"))!=digits(tels[0]): fix.append("Phone in the Google details doesn't match the call button")
        if d.get("openingHours") and not re.search(r"hours|open|am\b|pm\b",text,re.I): fix.append("Hours are in the Google details but not on the page")
    ids={a.get("id") for g,a in p.tags}; bad=[a["href"] for a in find("a") if a.get("href","").startswith("#") and a["href"][1:] not in ids]
    t(not bad,"Every jump link lands somewhere","Dead jump links: "+", ".join(bad))
    dead=[a for a in find("a") if a.get("href") in(None,"","#")]; t(not dead,"No dead links","%d links go nowhere"%len(dead))
    here=os.path.dirname(os.path.abspath(path)); gone=[a["href"] for a in find("a") if re.fullmatch(r"[\w./-]+\.html",a.get("href","")) and not os.path.exists(os.path.join(here,a["href"]))]
    t(not gone,"Linked pages exist","Page linked but not found: "+", ".join(sorted(set(gone))))
    t(any("privacy" in a.get("href","") for a in find("a")),"Privacy page is linked","Link the privacy page")
    noalt=[a.get("src","")[:40] for a in find("img") if "alt" not in a]; t(not noalt,"Photos have descriptions","Photos with no alt text: "+", ".join(noalt))
    ext=[a["src"] for a in find("script") if a.get("src")]+[a.get("href","") for a in find("link") if a.get("rel")=="stylesheet"]
    t(not ext,"Nothing loads from other websites","Loads from outside: "+", ".join(ext))
    kb=len(raw.encode())//1024; t(kb<2500,"Page is %d KB"%kb,"Page is %d KB, shrink the photos"%kb)
    css=" ".join(re.findall(r"<style>(.*?)</style>",s,re.S)); col=dict(re.findall(r"--([\w-]+):\s*(#[0-9a-fA-F]{3,6})",css))
    for line in re.findall(r"contrast:([^*]+)\*/",css):
        for pair in line.split(","):
            a,b=[x.strip() for x in pair.split("/")]
            if a in col and b in col:
                x,y=sorted((lum(col[a]),lum(col[b])),reverse=True); r=(x+.05)/(y+.05); t(r>=4.5,"%s on %s is easy to read (%.1f)"%(a,b,r),"%s on %s is hard to read (%.1f, needs 4.5)"%(a,b,r))
    t("prefers-reduced-motion" in css or not re.search(r"animation|transition",css),"Respects less-motion settings","Add a prefers-reduced-motion rule")
    tells=[w for w in("welcome to","lorem ipsum","one-stop","solutions","elevate","seamless","unlock","look no further","passionate about","your trusted","top-notch","state-of-the-art","\u2014") if w in text.lower()]
    t(not tells,"No stock website phrases","Sounds like a template, rewrite: "+", ".join(tells))
    for m in re.findall(r"\[([^\[\]\n\"{}]{2,90})\]",re.sub(r"<style>.*?</style>|<script>.*?</script>","",s,flags=re.S)):
        if re.search(r"[a-z]{2}",m) and not re.search(r"[=()^\\]|data-",m) and m not in owner: owner.append(m)
    return fix,owner,ok

if __name__=="__main__":
    if len(sys.argv)!=2: sys.exit(__doc__)
    fix,owner,ok=check(sys.argv[1])
    for x in ok: print("  ok     "+x)
    for x in owner: print("  OWNER  ["+x+"]")
    for x in fix: print("  FIX    "+x)
    print("\n%d fine, %d to fix, %d facts needed from the owner."%(len(ok),len(fix),len(owner)))
    print("Ready to publish." if not fix and not owner else "Not ready to publish yet.")
    sys.exit(1 if fix else 0)
