#!/usr/bin/env python3
"""What can a customer cost you, and when do you turn an ad off?

  python3 ad_math.py --price 650 --materials 140 --asked 27 --booked 7
  optional: --pay 100 (what you pay people on one job)  --share 0.2  --ads 5  --per-day 20
"""
import argparse, math
a = argparse.ArgumentParser(); A = a.add_argument
for k in ("price", "materials", "asked", "booked"): A("--" + k, type=float, required=True)
A("--pay", type=float, default=0); A("--share", type=float, default=.2); A("--ads", type=int, default=5); A("--per-day", type=float, default=20)
v = a.parse_args()
left = v.price - v.materials - v.pay
if left <= 0: raise SystemExit("There's nothing left on this job after costs. Don't advertise it.")
if not 0 < v.booked <= v.asked: raise SystemExit("Booked has to be at least 1 and no more than asked. Not enough history? Guess 2 in 10 and check it after two weeks.")
rate = v.booked / v.asked; half = rate / 2; cust = left * v.share; req = cust * half; kill = 3 * req; cap = kill * v.ads
print("Left on one job:                    $%.0f%s" % (left, "" if v.pay else "  (pay not taken out, you didn't give it)"))
print("Most a new customer should cost:    $%.0f  (%.0f%% of that)" % (cust, v.share * 100))
print("Who books, from your numbers:       %.0f in 100" % (rate * 100))
print("Who books from an ad, cut in half:  %.0f in 100  (a guess until you test)" % (half * 100))
print("TARGET, most a request can cost:    $%.0f" % req)
print("KILL LINE, spent with nobody asking: $%.0f" % kill)
print("Most you can lose on %d ads:         $%.0f, about %d days at $%.0f a day" % (v.ads, cap, math.ceil(cap / v.per_day), v.per_day))
if v.asked < 30: print("Careful: %.0f people asking is a small number. Run this again when you have more." % v.asked)
