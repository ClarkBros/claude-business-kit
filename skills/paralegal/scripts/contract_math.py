#!/usr/bin/env python3
"""Dates and dollars for a fixed-term contract. Plain Python, no installs.

python3 contract_math.py --start 2027-01-01 --months 12 --monthly 1500 --notice-days 90 --leave-after 3
Options: --setup 500 (one-time fee)  --renew-months 12 (0 = doesn't renew)  --exit remaining|none|<dollars>
"""
import argparse, calendar, datetime as dt


def add_months(d, n):
    y, m = divmod(d.month - 1 + n, 12)
    y, m = d.year + y, m + 1
    return dt.date(y, m, min(d.day, calendar.monthrange(y, m)[1]))


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--start", required=True); p.add_argument("--months", type=int, required=True)
    p.add_argument("--monthly", type=float, required=True); p.add_argument("--setup", type=float, default=0)
    p.add_argument("--notice-days", type=int, default=0); p.add_argument("--renew-months", type=int, default=None)
    p.add_argument("--exit", default="remaining"); p.add_argument("--leave-after", type=int, default=3)
    a = p.parse_args()
    if a.months < 1 or not 0 <= a.leave_after <= a.months:
        p.error("--leave-after has to be between 0 and --months")
    s = dt.date.fromisoformat(a.start)
    last = add_months(s, a.months) - dt.timedelta(days=1)
    f = lambda d: f"{d:%A, %B} {d.day}, {d.year}"
    renew = a.months if a.renew_months is None else a.renew_months
    total = a.setup + a.monthly * a.months
    print(f"First day:              {f(s)}")
    print(f"Last day of the term:   {f(last)}")
    print(f"Total you promise:      ${total:,.0f}  ({a.months} x ${a.monthly:,.0f}" + (f" + ${a.setup:,.0f} setup)" if a.setup else ")"))
    left = a.months - a.leave_after
    fee = left * a.monthly if a.exit == "remaining" else 0 if a.exit == "none" else float(a.exit)
    print(f"Leave after month {a.leave_after}:    ${fee:,.0f} to get out" + (f"  ({left} months left x ${a.monthly:,.0f})" if a.exit == "remaining" else ""))
    print(f"Paid by then, all in:   ${a.setup + a.monthly * a.leave_after + fee:,.0f}")
    if a.notice_days:
        dl = last - dt.timedelta(days=a.notice_days)
        send = dl - dt.timedelta(days=14)
        print(f"Notice deadline:        {f(dl)}  ({a.notice_days} days before the last day)")
        print(f"Send it by:             {f(send)}  (two weeks early, so mail can arrive and you have proof)")
    if renew:
        print(f"Miss the deadline:      ${renew * a.monthly:,.0f} more  ({renew} x ${a.monthly:,.0f}), at today's price")
    print(f"Every $100 price raise: ${100 * a.months:,.0f} over a full term")
    print("Count the days yourself too. If the contract counts business days or 'receipt', the deadline is earlier.")


if __name__ == "__main__":
    main()
