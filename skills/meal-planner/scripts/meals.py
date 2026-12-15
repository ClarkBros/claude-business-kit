#!/usr/bin/env python3
"""Check a week of dinners, add up one grocery list, and make the printable page. Standard library only.

  python3 meals.py week.json --out week.html      check, then write the page
  python3 meals.py week.json --check              check only

Stops if a food they can't eat is in there. See example/made-up-week.json for the shape."""
import argparse, html, json, os, re, sys
from collections import OrderedDict, defaultdict
from fractions import Fraction

SECTIONS = ["Produce", "Meat and fish", "Dairy and eggs", "Bread", "Frozen", "Cans and jars", "Rice, pasta, beans", "Spices and oils", "Other"]

# words that mean the food is in there, including places it hides
HIDES = {
    "milk": "milk butter buttermilk cheese cheddar mozzarella parmesan feta ricotta cream yogurt yoghurt ghee whey casein custard queso paneer brie gouda crema creme half-and-half pesto alfredo ranch bechamel ice-cream".split(),
    "egg": "egg eggs mayo mayonnaise meringue aioli hollandaise custard frittata omelet brioche".split() + ["egg noodle", "fresh pasta"],
    "wheat": "flour bread breadcrumbs panko pasta spaghetti penne macaroni noodles ramen udon couscous bulgur farro seitan semolina orzo cracker crackers pita naan bagel bun buns brioche baguette pie-crust roux malt beer teriyaki hoisin".split() + ["soy sauce", "flour tortilla", "cream of mushroom"],
    "gluten": "barley rye".split(),
    "peanut": "peanut peanuts groundnut groundnuts satay mole nut nuts".split() + ["peanut butter", "peanut oil", "mole sauce", "pad thai", "kung pao", "trail mix", "nut butter", "mixed nuts"],
    "tree nut": "almond almonds walnut walnuts pecan pecans cashew cashews pistachio pistachios hazelnut hazelnuts macadamia pesto marzipan nutella praline frangipane granola".split() + ["pine nut", "pine nuts", "brazil nut", "mixed nuts", "nut", "nuts", "nut butter", "trail mix", "baklava", "nougat", "gianduja"],
    "fish": "salmon tuna cod tilapia anchovy anchovies halibut sardine sardines trout mahi pollock haddock bass catfish worcestershire caesar".split() + ["fish", "fish sauce"],
    "shellfish": "shrimp prawn prawns crab lobster clam clams mussel mussels oyster oysters scallop scallops squid calamari crawfish".split() + ["oyster sauce", "shrimp paste"],
    "soy": "soy tofu tempeh edamame miso tamari hoisin teriyaki soybean soybeans".split() + ["soy sauce"],
    "sesame": "sesame tahini hummus halva zaatar za'atar".split(),
    "pork": "pork bacon ham prosciutto chorizo pancetta salami pepperoni lard gelatin sausage".split(),
    "beef": "beef steak brisket chuck veal".split(),
    "alcohol": "wine beer vodka rum sherry mirin brandy".split()}
HIDES["gluten"] += HIDES["wheat"]
# "No nuts" means both kinds. Only an exact "tree nuts" or "peanuts" narrows it.
HIDES["nut"] = HIDES["tree nut"] + HIDES["peanut"]
HIDES["meat"] = HIDES["pork"] + HIDES["beef"] + "chicken turkey lamb duck meatball meatballs".split() + ["chicken broth", "beef broth", "bone broth"]
HIDES["animal"] = HIDES["meat"] + HIDES["milk"] + HIDES["egg"] + HIDES["fish"] + HIDES["shellfish"] + ["honey"]
SAME = {"dairy": "milk", "lactose": "milk", "eggs": "egg", "nuts": "nut", "nut": "nut", "nut allergy": "nut", "tree nuts": "tree nut", "peanuts": "peanut", "shell fish": "shellfish", "celiac": "gluten", "vegetarian": "meat", "vegan": "animal", "soya": "soy"}
# these sound like the food but aren't
FINE = {"milk": ["coconut milk", "almond milk", "oat milk", "soy milk", "rice milk", "coconut cream", "peanut butter", "almond butter", "butternut", "butter beans", "butter lettuce", "cream of tartar", "creamed corn", "cocoa butter", "apple butter"],
        "egg": ["eggplant"], "tree nut": ["nutmeg", "butternut", "coconut", "doughnut", "water chestnut"], "peanut": [],
        "wheat": ["rice noodles", "rice flour", "corn flour", "almond flour", "corn pasta", "rice pasta", "buckwheat", "glass noodles", "chickpea pasta", "chickpea flour"], "fish": [], "shellfish": [], "soy": [], "sesame": []}
FINE["gluten"] = FINE["wheat"]
FINE["nut"] = FINE["tree nut"]
FINE["animal"] = FINE["milk"] + FINE["egg"] + ["vegetable broth"]
FINE["meat"] = ["beefsteak tomato", "vegetable broth", "steak seasoning"]
# packaged foods where the label has to be read every time
LABEL = {"broth": "milk, wheat, soy, celery", "stock": "wheat, soy", "bouillon": "milk, wheat, soy", "sausage": "milk, wheat, egg, soy", "meatball": "milk, wheat, egg", "bread": "milk, egg, soy, sesame, nuts", "breadcrumbs": "milk, wheat, soy, sesame",
         "tortilla": "wheat, soy", "bun": "milk, egg, sesame", "chocolate": "milk, soy, nuts", "salsa": "rarely a problem", "curry paste": "shellfish, fish", "taco seasoning": "wheat, milk", "chili powder": "rarely a problem", "hot dog": "milk, soy", "bacon": "soy",
         "margarine": "milk, soy", "soup": "milk, wheat, soy", "pasta": "wheat, egg", "chips": "milk, soy", "sauce": "wheat, soy, fish, milk", "mustard": "wheat", "vinegar": "wheat if it's malt", "seasoning": "wheat, milk", "cereal": "nuts, milk, wheat", "veggie burger": "egg, soy, wheat, milk"}
UNITS = {"tsp": ("vol", 1), "tbsp": ("vol", 3), "cup": ("vol", 48), "cups": ("vol", 48), "oz": ("wt", 1), "lb": ("wt", 16), "lbs": ("wt", 16), "g": ("g", 1), "kg": ("g", 1000), "ml": ("ml", 1), "l": ("ml", 1000)}
QUICK = re.compile(r"\b(ground|chicken|turkey|fish|salmon|cod|tilapia|shrimp|scallop|sausage|duck)\b", re.I)   # raw: 1 to 2 days in the fridge


def e(s):
    return html.escape(str(s or ""))


def has(text, words):
    return [w for w in words if re.search(rf"(?<![a-z]){re.escape(w)}(?![a-z])", text)]


def find(item, food):
    t = " " + item.lower() + " "
    t = re.sub(r"\b(dairy|milk|gluten|wheat|egg|nut|soy|sesame)[- ]free\b[^,;]*", lambda m: m.group(0) if not covers(m.group(1), food) else " ", t)
    if food in ("milk", "egg", "animal", "meat"):
        t = re.sub(r"\b(vegan|plant[- ]based)\b[^,;]*", " ", t)
    for f in sorted(FINE.get(food, []), key=len, reverse=True):
        t = t.replace(f, " ")
    return has(t, HIDES.get(food, [food]))


def covers(word, food):
    if word == "nut":
        return food in ("nut", "tree nut", "peanut")
    return {"dairy": "milk", "milk": "milk", "gluten": "gluten", "wheat": "wheat", "egg": "egg", "nut": "tree nut", "soy": "soy", "sesame": "sesame"}[word] == food or (word == "gluten" and food == "wheat")


def nice(x, unit):
    f = Fraction(x).limit_denominator(8)
    w, r = divmod(f.numerator, f.denominator)
    marks = {Fraction(1, 2): "1/2", Fraction(1, 4): "1/4", Fraction(3, 4): "3/4", Fraction(1, 3): "1/3", Fraction(2, 3): "2/3"}
    if not r:
        s = str(w)
    else:
        m = marks.get(Fraction(r, f.denominator))
        s = (f"{w} {m}" if w else m) if m else f"{float(x):.1f}".rstrip("0").rstrip(".")
    return f"{s} {unit}".strip()


def amount(fam, total, unit):
    if fam == "vol":
        return nice(total / 48, "cups" if total > 48 else "cup") if total >= 48 or (total >= 12 and total % 12 == 0) else nice(total / 3, "tbsp") if total >= 3 else nice(total, "tsp")
    if fam == "wt":
        return nice(total / 16, "lb") if total >= 16 else nice(total, "oz")
    if fam in ("g", "ml"):
        return nice(total / 1000, "kg" if fam == "g" else "l") if total >= 1000 else nice(round(total), fam)
    return nice(total, unit)


def said(i):
    """1 onion, not 1 Onions."""
    t, q = i["item"], i.get("qty")
    if not re.match(r"(Italian|Greek|Dijon|Thai|Parmesan|Worcestershire|Swiss|French|Mexican|Spanish|Korean|Chinese|Indian|Cajun|Yukon|BBQ)\b", t):
        t = t[:1].lower() + t[1:]
    if q is not None and float(q) <= 1 and not i.get("unit") and t.endswith("s") and not t.endswith("ss"):
        t = t[:-2] if re.search(r"(tomato|potato|mango)es$", t) else t[:-1]
    return t


def groceries(d):
    have = {x.lower() for x in d.get("have", [])}
    g = OrderedDict()
    for day in d["days"]:
        for i in day.get("ingredients", []):
            k = i["item"].lower()
            fam, mult = UNITS.get(i.get("unit", "").lower(), (i.get("unit", "").lower(), 1))
            x = g.setdefault(k, dict(item=i["item"], section=i.get("section", "Other"), sums=defaultdict(float), units={}, days=[], fresh=i.get("fresh", False)))
            if i.get("qty") is not None:
                x["sums"][fam] += float(i["qty"]) * mult
                x["units"][fam] = i.get("unit", "")
            if day["day"] not in x["days"]:
                x["days"].append(day["day"])
            x["fresh"] = x["fresh"] or i.get("fresh", False)
    for x in g.values():
        x["need"] = " + ".join(amount(f, t, x["units"][f]) for f, t in x["sums"].items())
        x["buy"] = d.get("buy_as", {}).get(x["item"], "")
        x["have"] = x["item"].lower() in have
    return g


def check(d, g):
    stop, warn, label = [], [], []
    avoid = [SAME.get(a.lower().strip(), a.lower().strip()) for a in d.get("avoid", [])]
    for a in avoid:
        if a not in HIDES:
            warn.append(f'"{a}" isn\'t in the built-in list, so only that exact word was searched for. Check it by hand.')
    for day in d["days"]:
        for text in [day["dish"]] + [i["item"] for i in day.get("ingredients", [])] + day.get("steps", []) + [day.get("leftovers", "")]:
            for a in avoid:
                for w in find(text, a):
                    stop.append(f'{day["day"]}: "{text[:60]}" has {w}. They avoid {a}.')
    for t in [p["do"] for p in d.get("prep", [])] + d.get("extras", []):
        for a in avoid:
            for w in find(t, a):
                stop.append(f'"{t[:60]}" has {w}. They avoid {a}.')
    if avoid:
        for x in g.values():
            for k, v in LABEL.items():
                if re.search(rf"\b{k}s?\b", x["item"].lower()) and v != "rarely a problem":
                    label.append((x["item"], v))
                    break
    names = [x["day"] for x in d["days"]]
    shop = d.get("shop_day")
    if shop and shop in DAYS:
        for n in d["days"]:
            if n["day"] not in DAYS:
                continue
            gap = (DAYS.index(n["day"]) - DAYS.index(shop)) % 7
            for i in n.get("ingredients", []):
                raw = i.get("section") == "Meat and fish" and not i.get("frozen") and not i.get("cooked")
                if raw and gap > (2 if QUICK.search(i["item"]) else 5):
                    stop.append(f'{n["day"]}: raw {i["item"]} bought {shop} would sit {gap} days. Freeze it ("frozen": true) and add a thaw step, or cook it sooner.')
    for n in d["days"]:
        if any(i.get("frozen") for i in n.get("ingredients", [])) and not re.search(r"thaw|fridge|frozen", json.dumps(d.get("prep", [])).lower() + " ".join(n.get("steps", [])).lower()):
            stop.append(f'{n["day"]} uses something frozen but no step says when to thaw it.')
        src = n.get("from")
        if src:
            if src not in names:
                stop.append(f'{n["day"]} uses leftovers from {src}, which isn\'t in the plan.')
            else:
                gap = names.index(n["day"]) - names.index(src)
                if gap < 1:
                    stop.append(f'{n["day"]} uses leftovers from {src}, which hasn\'t happened yet.')
                elif gap > 3:
                    stop.append(f'{n["day"]} uses {src} leftovers after {gap} days. Keep it to 3, or freeze them.')
    fresh = [x for x in g.values() if x["fresh"]]
    once = [x["item"] for x in fresh if len(x["days"]) == 1]
    for x in d["days"]:
        if x.get("minutes", 0) > d.get("max_minutes", 999):
            warn.append(f'{x["day"]} takes {x["minutes"]} minutes. They asked for {d["max_minutes"]} or less.')
    if not all(i.get("qty") is not None for x in d["days"] for i in x.get("ingredients", [])):
        warn.append("some ingredients have no amount")
    return stop, warn, label, fresh, once


DAYS = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"]

CSS = """*{box-sizing:border-box;margin:0}body{font:17px/1.45 "Avenir Next",Avenir,"Segoe UI",Roboto,Helvetica,Arial,sans-serif;color:#1d1b16;background:#fff;-webkit-print-color-adjust:exact;print-color-adjust:exact}
main{max-width:980px;margin:0 auto;padding:28px 22px 60px}h1{font-size:40px;line-height:1.05;letter-spacing:-.025em}h2{font-size:25px;letter-spacing:-.015em;line-height:1.15;margin:0 0 12px}
.sub{color:#5f5a4e;margin:8px 0 20px;max-width:65ch}.safe{border:3px solid #b3261e;padding:12px 16px;margin:0 0 22px}.safe b{color:#b3261e}
.wk{border-top:5px solid #1d1b16}.d{display:grid;grid-template-columns:118px 1fr 92px;gap:6px 18px;padding:12px 0;border-bottom:1px solid #cfc9ba;align-items:baseline}.d .n{font-weight:700}.d .t{font-size:21px;font-weight:700;line-height:1.2;letter-spacing:-.01em}.d .m{text-align:right;color:#5f5a4e;white-space:nowrap}
.d p{grid-column:2/4;color:#5f5a4e;font-size:16px}.lo{background:#e3efd9;color:#1d1b16!important;padding:4px 10px;justify-self:start}
.prep{background:#f4f1e8;padding:18px 20px;margin:26px 0 0}.prep li{margin:0 0 8px}.prep ul,.rec ul{padding-left:20px}
.gl{columns:2;column-gap:40px}.sec{break-inside:avoid;margin:0 0 20px}.sec h3{font-size:18px;border-bottom:3px solid #1d1b16;padding-bottom:4px;margin-bottom:4px}
label{display:flex;gap:10px;align-items:flex-start;padding:7px 0;border-bottom:1px solid #e6e1d4;min-height:44px;cursor:pointer}label input{width:20px;height:20px;margin:2px 0 0;flex:none;accent-color:#3c7a2b}label span{flex:1}label small{display:block;color:#5f5a4e;font-size:14px}label b{font-weight:650}label:has(input:checked) span{color:#8d8776;text-decoration:line-through}
.rec{break-inside:avoid;border-top:3px solid #1d1b16;padding:14px 0 20px;display:grid;grid-template-columns:260px 1fr;gap:6px 30px}.rec h3{grid-column:1/3;font-size:22px;letter-spacing:-.01em}.rec h3 span{font-weight:400;color:#5f5a4e;font-size:16px;margin-left:8px;letter-spacing:0}.rec li{margin-bottom:5px}.rec ul{list-style:none;padding:0}.rec ul li{border-bottom:1px solid #eeeade;padding:2px 0}.rec ol{padding-left:22px}
section{margin-top:38px}.made{color:#5f5a4e;font-size:14px;margin-top:30px}
@media(max-width:640px){main{padding:20px 16px 50px}h1{font-size:32px}.gl{columns:1}.d{grid-template-columns:1fr auto}.d .n{grid-column:1}.d .m{grid-column:2;grid-row:1}.d .t{grid-column:1/3}.d p{grid-column:1/3}.rec{grid-template-columns:1fr}.rec h3{grid-column:1}.rec h3 span{display:block;margin:0}}
@page{size:letter;margin:.5in}@media print{main{max-width:none;padding:0}body{font-size:12.5px}h1{font-size:30px}h2{font-size:19px}.sub{margin:4px 0 12px}.safe{padding:7px 12px;margin-bottom:12px}.d{padding:7px 0;grid-template-columns:90px 1fr 70px}.d .t{font-size:15.5px}.d p{font-size:12px}.prep{margin-top:14px;padding:12px 16px}.prep li{margin-bottom:4px}section{margin-top:0;break-before:page}section.keep{break-before:auto;margin-top:20px}label{min-height:0;padding:3.5px 0}label input{width:13px;height:13px;margin-top:1px}label small{font-size:10.5px}.sec{margin-bottom:13px}.sec h3{font-size:14px;border-bottom-width:2px}.rec{padding:8px 0 9px;grid-template-columns:330px 1fr;font-size:11.5px;line-height:1.35}.rec ul{columns:2;column-gap:16px}.rec ul li{break-inside:avoid}.rec h3{font-size:16px}.rec h3 span{font-size:12px}.rec li{margin-bottom:2px}.made{font-size:10.5px;margin-top:12px}}"""


def page(d, g, label):
    o = [f'<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>{e(d["title"])}</title><style>{CSS}</style></head><body><main>']
    o.append(f'<h1>{e(d["title"])}</h1><p class="sub">Dinner for {e(d["people"])}. {e(d.get("note"))}</p>')
    if d.get("avoid"):
        o.append(f'<div class="safe"><b>No {e(" or ".join(d["avoid"]))}.</b> The plan was searched for these. Recipes can change and factories share machines, so read the label every time'
                 + (", and look hard at: " + e(", ".join(dict.fromkeys(x for x, _ in label))) + "." if label else ".") + "</div>")
    o.append('<div class="wk">')
    for x in d["days"]:
        o.append(f'<div class="d"><div class="n">{e(x["day"])}</div><div class="t">{e(x["dish"])}</div><div class="m">{e(x.get("minutes"))} min</div>')
        if x.get("from"):
            o.append(f'<p class="lo">Uses {e(x["from"])}\'s leftovers</p>')
        if x.get("leftovers"):
            o.append(f'<p>{e(x["leftovers"])}</p>')
        o.append("</div>")
    o.append("</div>")
    if d.get("prep"):
        o.append('<div class="prep"><h2>Do ahead</h2><ul>' + "".join(f'<li><b>{e(p["when"])}</b>{" (" + e(p["minutes"]) + " min)" if p.get("minutes") else ""}. {e(p["do"])}</li>' for p in d["prep"]) + "</ul></div>")
    o.append(f'<section><h2>One grocery list</h2><div class="gl">')
    n = 0
    for s in SECTIONS + sorted({x["section"] for x in g.values()} - set(SECTIONS)):
        items = [x for x in g.values() if x["section"] == s and not x["have"]]
        if items:
            o.append(f'<div class="sec"><h3>{e(s)}</h3>')
            for x in items:
                n += 1
                note = ("need " + x["need"] + " for " if x["buy"] else "for ") + ", ".join(q[:3] if q in DAYS else q for q in x["days"])
                o.append(f'<label><input type="checkbox" data-k="{n}"><span><b>{e(x["item"])}</b>, {e(x["buy"] or x["need"])}<small>{e(note)}</small></span></label>')
            o.append("</div>")
    have = [f'{x["item"]} ({x["need"]})' if x["need"] else x["item"] for x in g.values() if x["have"]]
    if have:
        o.append(f'<div class="sec"><h3>You said you have these</h3><p>{e(", ".join(have))}. Check before you go.</p></div>')
    o.append('<p class="made">Salt, pepper and water are used but not listed.</p>')
    o.append('</div></section><section><h2>How to make them</h2>')
    for x in d["days"]:
        ing = "".join(f'<li>{e(nice(float(i["qty"]), i.get("unit", "")) if i.get("qty") is not None else "")} {e(said(i))}{", " + e(i["prep"]) if i.get("prep") else ""}</li>' for i in x.get("ingredients", []))
        if x.get("from"):
            ing = f'<li><b>{e(x["from"])}\'s leftovers</b></li>' + ing
        o.append(f'<div class="rec"><h3>{e(x["day"])}: {e(x["dish"])}<span>{e(x.get("minutes"))} min</span></h3><ul>{ing}</ul><ol>' + "".join(f"<li>{e(s)}</li>" for s in x.get("steps", [])) + "</ol></div>")
    o.append(f'</section><p class="made">{e(d.get("footer", "Made with Claude. Amounts are added up from the recipes."))}</p></main>')
    o.append("""<script>(function(){var k='meals:'+document.title,s={};try{s=JSON.parse(localStorage.getItem(k))||{}}catch(e){}document.querySelectorAll('input[data-k]').forEach(function(i){i.checked=!!s[i.dataset.k];i.onchange=function(){s[i.dataset.k]=i.checked;try{localStorage.setItem(k,JSON.stringify(s))}catch(e){}}})})()</script></body></html>""")
    return "".join(o)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("week")
    ap.add_argument("--out", default="week.html")
    ap.add_argument("--check", action="store_true")
    a = ap.parse_args()
    d = json.load(open(a.week, encoding="utf-8"))
    g = groceries(d)
    stop, warn, label, fresh, once = check(d, g)
    for x in stop:
        print("FIX:", x)
    for x in warn:
        print("LOOK:", x)
    print(f"{len(d['days'])} dinners, {sum(not x['have'] for x in g.values())} things to buy. {len(fresh) - len(once)} of {len(fresh)} fresh items are used in more than one dinner.")
    if once:
        print("Used only once, so half might rot: " + ", ".join(once) + ". Add it to another night or drop it.")
    for x, v in label:
        print(f"Read the label: {x} (can hide {v})")
    if d.get("avoid"):
        print("Searched for: " + ", ".join(d["avoid"]) + ". This is a word search. It can't know what's in a brand you buy.")
    if stop:
        sys.exit("STOPPED: no page was written. Fix the lines above.")
    if not a.check:
        with open(a.out, "w", encoding="utf-8") as f:
            f.write(page(d, g, label))
        print("Saved", a.out)


if __name__ == "__main__":
    main()
