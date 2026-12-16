"""Clean statements with nothing wrong in them. Anything the finder accuses here is a false alarm.
Run: python3 stress.py 200"""
import csv, os, random, sys, tempfile
from collections import Counter
from datetime import date, timedelta as td
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.join(HERE, "..", "scripts"))
import finder, reader
PLACES = "BLUE HERON HARDWARE|MAIN ST DELI|CORNER PANTRY|RIDGELINE NURSERY|PIXEL PRINT SHOP|TWO RIVERS FEED|HALF MOON BOOKS|SUNNY SIDE LAUNDRY|OAK & IRON|VALLEY GLASS|LAKEVIEW PAINT|KROGER 0512|SHELL OIL 5744|STARBUCKS 2201|HOME DEPOT #6543|AMZN MKTP US*2K4|TARGET 0144|CHIPOTLE 1120|USPS PO 12257|WALGREENS #881|UBER TRIP|DELTA AIR 006221|MARRIOTT TULSA OK|SHERWIN WILLIAMS 7082|AUTOZONE 4410|TST* LUCKY NOODLE|SQ *THE BARN MARKET|WM SUPERCENTER #221".split("|")
def make(seed):
    R = random.Random(seed); start = date(2026, 1, 1) + td(R.randrange(60)); n = R.choice((90, 150, 240, 330)); rows = []
    for name in R.sample(PLACES, 14):
        menu = [round(R.uniform(4, 180), 2) for _ in range(R.choice((3, 40)))] if R.random() < .4 else None      # some shops only have a few prices
        for _ in range(R.randrange(2, max(3, n // 9))): rows.append([start + td(R.randrange(n)), name, -(R.choice(menu) if menu else round(R.uniform(4, 180), 2))])
    for name, a, dom in (("ELM COURT RENT", 1400, 1), ("GEICO *AUTO", 118.2, 9), ("CITY ELECTRIC UTIL", None, 17)):
        for m in range(n // 30): rows.append([start + td(dom + int(m * 30.44)), name, -(a or round(R.uniform(60, 190), 2))])
    d = start
    while d < start + td(n): rows.append([d, "ACME CO PAYROLL", 1500.0]); d += td(14)
    for _ in range(R.randrange(2, 7)): rows.append([start + td(R.randrange(n)), "ZELLE FROM P QUINN", round(R.uniform(40, 400), 2)])
    return sorted(rows)
if __name__ == "__main__":
    N = int(sys.argv[1]) if len(sys.argv) > 1 else 200; bad = Counter(); total = 0; ex = []; hit = set()
    for s in range(N):
        rows = make(s); total += len(rows)
        with tempfile.NamedTemporaryFile("w", suffix=".csv", delete=False, newline="") as f: w = csv.writer(f); w.writerow(["Date", "Description", "Amount"]); w.writerows(rows)
        x, n = reader.read_all([f.name]); os.unlink(f.name); r = finder.analyze(x, n)["findings"]
        for k in (1, 3, 4, 5, 6, 7, 8, 9, 10, 12):
            for g in r[k]: bad[k] += 1; hit.add(s); ex.append((s, k, g["name"], g["amount"], g["sure"], g["note"][:90]))
    print("%d clean statements, %d lines, %d false alarms on %d statements, by check: %s; %d of them said Sure, %d Likely" % (N, total, sum(bad.values()), len(hit), dict(bad), sum(e[4] == "Sure" for e in ex), sum(e[4] == "Likely" for e in ex)))
    for e in ex[:int(sys.argv[2]) if len(sys.argv) > 2 else 12]: print("  ", e)
