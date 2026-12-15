#!/usr/bin/env python3
"""Find open times so nobody gets offered a slot that is taken.

  python3 open_times.py calendar.ics  --from 2026-12-16 --days 7 --hours 8-17 --need 120 --gap 30
  python3 open_times.py calendar.txt  --from 2026-12-16 --days 7 --hours 8-17 --need 120

Reads a calendar export (.ics) or plain lines like
  Wed Dec 16: 9-11 job Ortiz, 12-1 lunch, 1-3:30 job Beck
--need  minutes the job takes        --gap  minutes of driving on each side of a job
--workdays mon,tue,wed,thu,fri       --now 2026-12-15T18:00 and --notice 24 (hours ahead)
--tz America/Chicago                 your time zone, for .ics files with times in UTC
A day that is missing from a plain text calendar is reported as "not listed", never as open.
Python 3 standard library only.
"""
import argparse
import datetime as dt
import re
import sys

DAYS = ["mon", "tue", "wed", "thu", "fri", "sat", "sun"]
MON = {m: i for i, m in enumerate("jan feb mar apr may jun jul aug sep oct nov dec".split(), 1)}
ICSDAY = dict(zip("MO TU WE TH FR SA SU".split(), range(7)))


def clock(mins):
    h, m = divmod(mins, 60)
    return "%d%s%s" % ((h - 1) % 12 + 1, ":%02d" % m if m else "", "am" if h % 24 < 12 else "pm")


def parse_time(t, start_hour, after=None):
    m = re.fullmatch(r"(\d{1,2})(?::(\d\d))?\s*([ap])?\.?m?\.?", t.strip().lower())
    if not m:
        return None
    h, mi, ap = int(m[1]), int(m[2] or 0), m[3]
    if h > 24 or mi > 59:
        return None
    if ap:
        return (h % 12 + (12 if ap == "p" else 0)) * 60 + mi
    v = h * 60 + mi
    # no am/pm written: before opening time, or before the start, means afternoon
    if h < 12 and (v < start_hour or (after is not None and v <= after)):
        v += 720
    return v


def from_text(text, year, opening):
    busy, notes, seen = [], [], set()
    for line in text.splitlines():
        m = re.match(r"\s*(?:(\w{3})\w*,?\s+)?(?:(\w{3})\w*\.?\s+(\d{1,2})|(\d{4})-(\d\d)-(\d\d))\s*[:\-]\s*(.*)", line)
        if not m or (m[2] and m[2].lower() not in MON):
            if line.strip():
                notes.append("Skipped a line I could not read: " + line.strip())
            continue
        day = dt.date(int(m[4]), int(m[5]), int(m[6])) if m[4] else dt.date(year, MON[m[2].lower()], int(m[3]))
        if m[1] and m[1].lower() in DAYS and DAYS[day.weekday()] != m[1].lower():
            notes.append("%s is a %s, but the calendar says %s. Check the date." % (day, day.strftime("%A"), m[1]))
        seen.add(day)
        for part in re.split(r"[,;]", m[7]):
            if not part.strip():
                continue
            t = re.match(r"\s*(\d{1,2}(?::\d\d)?\s*(?:[ap]m?)?)\s*(?:-|to)\s*(\d{1,2}(?::\d\d)?\s*(?:[ap]m?)?)\s*(.*)",
                         part, re.I)
            a = parse_time(t[1], opening) if t else None
            b = parse_time(t[2], opening, a) if t else None
            if t and not re.search("[ap]", (t[1] + t[2]).lower()):
                lo, hi = parse_time(t[1], 0), parse_time(t[2], 0)
                if lo is not None and hi is not None and 300 <= lo < opening < hi:
                    a, b = lo, hi      # "7-9" when you open at 8 is an early start, not 7pm
            if a is None or b is None or b <= a:
                if re.search(r"\b(open|free|nothing)\b", part, re.I):
                    continue
                notes.append("%s: could not read %r, so the whole day is treated as full." % (day, part.strip()))
                busy.append((dt.datetime.combine(day, dt.time()), dt.datetime.combine(day, dt.time()) + dt.timedelta(1),
                             part.strip()))
                continue
            z = dt.datetime.combine(day, dt.time())
            busy.append((z + dt.timedelta(minutes=a), z + dt.timedelta(minutes=b), t[3].strip()))
    return busy, notes, seen


def ics_when(value, params, tz):
    if len(value) == 8:
        return dt.datetime.strptime(value, "%Y%m%d"), True
    w = dt.datetime.strptime(value.rstrip("Z"), "%Y%m%dT%H%M%S")
    from zoneinfo import ZoneInfo
    src = "UTC" if value.endswith("Z") else params.get("TZID")
    if src and tz:
        try:
            w = w.replace(tzinfo=ZoneInfo(src)).astimezone(ZoneInfo(tz)).replace(tzinfo=None)
        except Exception:
            print("LOOK: unknown time zone %r, time used as written." % src)
    elif value.endswith("Z"):
        sys.exit("STOP: this calendar has UTC times. Add --tz, like --tz America/Chicago")
    return w, False


def from_ics(text, tz, start, end):
    text = re.sub(r"\r?\n[ \t]", "", text)
    busy, notes = [], []
    events = re.findall(r"BEGIN:VEVENT(.*?)END:VEVENT", text, re.S)
    moved = set()
    parsed = []
    for ev in events:
        ev = re.sub(r"BEGIN:VALARM.*?END:VALARM", "", ev, flags=re.S)
        f = {}
        for line in ev.strip().splitlines():
            k, _, v = line.partition(":")
            name, *ps = k.split(";")
            f.setdefault(name.upper(), []).append((v.strip(), dict(p.split("=", 1) for p in ps if "=" in p)))
        parsed.append(f)
        if "RECURRENCE-ID" in f:
            moved.add((f.get("UID", [("", {})])[0][0], ics_when(*f["RECURRENCE-ID"][0], tz)[0]))
    for f in parsed:
        name = f.get("SUMMARY", [("busy", {})])[0][0].replace("\\,", ",")
        if f.get("STATUS", [("", {})])[0][0] == "CANCELLED" or f.get("TRANSP", [("", {})])[0][0] == "TRANSPARENT":
            continue
        a, allday = ics_when(*f["DTSTART"][0], tz)
        if "DTEND" in f:
            b = ics_when(*f["DTEND"][0], tz)[0]
        else:
            d = re.fullmatch(r"P(?:(\d+)W)?(?:(\d+)D)?(?:T(?:(\d+)H)?(?:(\d+)M)?(?:\d+S)?)?",
                             f.get("DURATION", [("", {})])[0][0] or "x")
            b = a + (dt.timedelta(weeks=int(d[1] or 0), days=int(d[2] or 0), hours=int(d[3] or 0), minutes=int(d[4] or 0))
                     if d else dt.timedelta(1 if allday else 1 / 24))
        starts = [a]
        if "RRULE" in f:
            r = dict(x.split("=") for x in f["RRULE"][0][0].split(";") if "=" in x)
            step = int(r.get("INTERVAL", 1))
            until = min(end, ics_when(r["UNTIL"], {}, tz)[0] + dt.timedelta(len(r["UNTIL"]) == 8) if "UNTIL" in r else end)
            left = int(r.get("COUNT", 10**6))
            simple = set(r) <= {"FREQ", "INTERVAL", "UNTIL", "COUNT", "BYDAY", "WKST"}
            if r.get("FREQ") in ("DAILY", "WEEKLY") and simple:
                on = {ICSDAY[x] for x in r["BYDAY"].split(",")} if "BYDAY" in r else None
                starts, cur, week0 = [], a, a.date() - dt.timedelta(a.weekday())
                while cur <= until and left > 0:
                    if r["FREQ"] == "DAILY":
                        ok = (cur - a).days % step == 0 and (on is None or cur.weekday() in on)
                    else:
                        ok = ((cur.date() - week0).days // 7) % step == 0 and cur.weekday() in (on or {a.weekday()})
                    if ok:
                        starts.append(cur)
                        left -= 1
                    cur += dt.timedelta(1)
            else:
                notes.append("%r repeats in a way I can't work out (%s). Check it by hand." % (name, f["RRULE"][0][0]))
        out = {ics_when(v, p, tz)[0] for val, p in f.get("EXDATE", []) for v in val.split(",")}
        uid = f.get("UID", [("", {})])[0][0]
        for s in starts:
            if s in out or ("RECURRENCE-ID" not in f and (uid, s) in moved):
                continue
            if s < end and s + (b - a) > start:
                busy.append((s, s + (b - a), name + (" (all day)" if allday else "")))
    return busy, notes, None


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("calendar")
    ap.add_argument("--from", dest="start", required=True)
    ap.add_argument("--days", type=int, default=7)
    ap.add_argument("--hours", default="8-17")
    ap.add_argument("--need", type=int, default=60)
    ap.add_argument("--gap", type=int, default=0)
    ap.add_argument("--workdays", default="mon,tue,wed,thu,fri")
    ap.add_argument("--now")
    ap.add_argument("--notice", type=float, default=0)
    ap.add_argument("--tz")
    a = ap.parse_args()
    day0 = dt.date.fromisoformat(a.start)
    z0 = dt.datetime.combine(day0, dt.time())
    end = z0 + dt.timedelta(a.days)
    o, c = a.hours.split("-")
    opening, closing = (int(float(x.split(":")[0])) * 60 + int((x.split(":") + ["0"])[1]) for x in (o, c))
    text = open(a.calendar, encoding="utf-8-sig").read()
    if "BEGIN:VCALENDAR" in text:
        busy, notes, seen = from_ics(text, a.tz, z0, end)
    else:
        busy, notes, seen = from_text(text, day0.year, opening)
    soonest = dt.datetime.fromisoformat(a.now) + dt.timedelta(hours=a.notice) if a.now else None
    print("Open times for a %d minute job, %s to %s%s" % (a.need, clock(opening), clock(closing),
                                                            ", %d minutes between jobs" % a.gap if a.gap else ""))
    work = [x.strip()[:3].lower() for x in a.workdays.split(",")]
    for n in range(a.days):
        z = z0 + dt.timedelta(n)
        label = z.strftime("%a %b ") + str(z.day)
        if DAYS[z.weekday()] not in work:
            continue
        if seen is not None and z.date() not in seen:
            print("  %s: not listed on the calendar. Ask, do not offer it." % label)
            continue
        cur, stop = z + dt.timedelta(minutes=opening), z + dt.timedelta(minutes=closing)
        if soonest and soonest > cur:
            q = soonest.replace(second=0, microsecond=0)
            cur = q + dt.timedelta(minutes=-q.minute % 15)
        free, gap = [], dt.timedelta(minutes=a.gap)
        for s, e, _ in sorted(x for x in busy if x[0] < stop and x[1] > z) + [(stop + gap, stop + gap, "")]:
            if (s - gap - cur).total_seconds() / 60 >= a.need:
                free.append((cur, s - gap))
            cur = max(cur, e + gap)
        print("  %s: %s" % (label, "; ".join("%s to %s" % (clock(x.hour * 60 + x.minute), clock(y.hour * 60 + y.minute))
                                             for x, y in free) or "nothing long enough"))
    for x in notes:
        print("LOOK:", x)


if __name__ == "__main__":
    main()
