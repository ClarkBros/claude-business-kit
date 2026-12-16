"""Scores the money finder against the answer keys. Run: python3 run_tests.py
Found = a planted problem shows up in the right check with the right numbers. False alarm = anything else it accuses."""
import glob, json, os, sys
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.join(HERE, "..", "scripts"))
import finder, reader

def txt(f): return (f.get("billed_as") or f.get("name") or "").upper()
def close(a, b): return a is not None and abs(a - b) < .011

def score(path, key, loud=True):
    rows, notes = reader.read_all([path]); r = finder.analyze(rows, notes); F = r["findings"]; used = set(); found, missed, false = 0, [], []
    for chk, m, want in key["plants"]:
        n = int(chk); ok = False
        if m == "*":
            if "lists_personal" in want: ok = all(any(p in txt(f) for f in F[11]) for p in want["lists_personal"])
            elif "fuel" in want: ok = any(c["name"] == "Fuel" and close(c["amount"], want["fuel"]) for c in F[13])
            elif "due" in want: ok = all(any(p in txt(f) for f in F[14]) for p in want["due"]) and not any(p in txt(f) for p in want["not_due"] for f in F[14])
            elif "balance" in want: ok = close(F[15][0]["balance"], want["balance"]) and F[15][0]["days"] is not None
        else:
            for i, f in enumerate(F[n]):
                if (n, i) in used or not all(p in txt(f) for p in m.split("+")): continue
                if "annual" in want and not close(f["year"], want["annual"]): continue
                if any(k in want and not close(f.get(k), want[k]) for k in ("amount", "old", "new")): continue
                if "date" in want and str(f["date"]) != want["date"]: continue
                used.add((n, i)); ok = True; break
        found += ok
        if not ok: missed.append("%s %s %s" % (chk, m, want))
    for n in (1, 3, 4, 5, 6, 7, 8, 9, 10, 12):
        false += ["%d %s (%s)" % (n, f["name"], txt(f)) for i, f in enumerate(F[n]) if (n, i) not in used]
    for chk, m in key["traps"]:
        if any(m in txt(f) for f in F[int(chk)]) and not any(m in x for x in false): false.append("trap %s %s" % (chk, m))
    sums = close(round(-sum(x["amount"] for x in rows if x["amount"] < 0), 2), key["out"]) and close(round(sum(x["amount"] for x in rows if x["amount"] > 0), 2), key["in"]) and len(rows) == key["rows"]
    if loud:
        print("%-30s found %d of %d, false alarms %d (%d traps set), rows and totals %s" % (os.path.basename(path), found, len(key["plants"]), len(false), len(key["traps"]), "match to the cent" if sums else "DO NOT MATCH"))
        for x in missed: print("   missed:", x)
        for x in false: print("   false alarm:", x)
    return found, len(key["plants"]), len(false), sums

if __name__ == "__main__":
    tot = [0, 0, 0]; good = True
    for k in sorted(glob.glob(os.path.join(HERE, "*.key.json"))):
        src = next(p for p in (k.replace(".key.json", e) for e in (".csv", ".txt")) if os.path.exists(p))
        f, n, a, s = score(src, json.load(open(k))); tot = [tot[0] + f, tot[1] + n, tot[2] + a]; good &= s
    print("TOTAL found %d of %d, false alarms %d" % tuple(tot)); sys.exit(0 if good and tot[0] == tot[1] and not tot[2] else 1)
