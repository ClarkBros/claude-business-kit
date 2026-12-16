#!/usr/bin/env python3
"""Read a calendar and find the trouble in it.

  python3 calendar_check.py calendar.ics --now "2026-12-15 08:00" --tz America/Chicago
  python3 calendar_check.py work.ics home.ics --slots 60                  three open times, one hour each
  python3 calendar_check.py events.csv --now "2026-12-15 08:00"           for a connected or pasted calendar

  --days 7          how far ahead to look                --hours 8-17      the working day
  --workdays 12345  Monday is 1                          --travel 30       minutes to leave between two places
  --notice 2        hours before the first open time     --also America/New_York   show open times there too
  --me ray@example.com     skip meetings you said no to  --slot-days 7     how far ahead to offer times

Takes .ics exports (Google, Apple, Outlook), one or more, or a CSV with these headings:
  title,start,end,location,notes,all_day     times like 2026-12-15 09:00

Write an invite the owner can open and add (nothing is sent):
  python3 calendar_check.py --invite out.ics --title "Roof wash, Priya Shah" --start "2026-12-17 09:00" --minutes 120 \\
      --place "12 Elm St" --notes "Gate code from Priya" --tz America/Chicago

Python 3 standard library only. Reads files, changes nothing.
"""
import argparse, csv, datetime as dt, os, re, sys, uuid
try:
    from zoneinfo import ZoneInfo
except ImportError:
    sys.exit("STOP: this needs Python 3.9 or newer.")

# Outlook uses its own names for time zones
WINDOWS = {"eastern": "America/New_York", "us eastern": "America/Indiana/Indianapolis", "central": "America/Chicago", "mountain": "America/Denver",
           "us mountain": "America/Phoenix", "pacific": "America/Los_Angeles", "alaskan": "America/Anchorage", "hawaiian": "Pacific/Honolulu", "atlantic": "America/Halifax",
           "newfoundland": "America/St_Johns", "gmt": "Europe/London", "greenwich": "Africa/Abidjan", "w. europe": "Europe/Berlin", "romance": "Europe/Paris",
           "central europe": "Europe/Budapest", "central european": "Europe/Warsaw", "e. europe": "Europe/Chisinau", "fle": "Europe/Kiev", "gtb": "Europe/Bucharest",
           "india": "Asia/Kolkata", "china": "Asia/Shanghai", "singapore": "Asia/Singapore", "tokyo": "Asia/Tokyo", "aus eastern": "Australia/Sydney",
           "e. australia": "Australia/Brisbane", "w. australia": "Australia/Perth", "cen. australia": "Australia/Adelaide", "new zealand": "Pacific/Auckland",
           "south africa": "Africa/Johannesburg", "w. central africa": "Africa/Lagos", "arabian": "Asia/Dubai", "arab": "Asia/Riyadh", "sa pacific": "America/Bogota",
           "central america": "America/Guatemala", "e. south america": "America/Sao_Paulo", "utc": "UTC", "central standard time (mexico)": "America/Mexico_City"}
DAYS = ["MO", "TU", "WE", "TH", "FR", "SA", "SU"]
LINK = r"https?://\S+|zoom\.us|meet\.google|teams\.microsoft|facetime"
OFF = r"\b(?:off|closed|vacation|holiday|out of (?:town|office)|ooo|pto|travel day|sick)\b"
PRIVATE = r"\b(?:lunch|break|gym|workout|focus|admin|paperwork|block|hold|personal|drive|travel|school|pick ?up|drop ?off|bookkeeping|invoic\w*|planning|nap|email|errands?|dinner|family)\b"
REMOTE = r"\b(?:call|zoom|phone|video|meet|teams|webinar|online|virtual|facetime)\b"
warn = []


def zone(name, fallback, blocks=None):
    n = (name or "").strip().strip('"')
    if not n:
        return fallback
    tries = [n, "/".join(n.split("/")[-2:]), "/".join(n.split("/")[-3:])]
    key = re.sub(r"\s+(?:standard|daylight)?\s*time$", "", n.lower())
    tries += [WINDOWS[k] for k in (n.lower(), key) if k in WINDOWS]
    if blocks and blocks.get(n):
        tries.insert(1, blocks[n])
    for t in tries:
        try:
            return ZoneInfo(t)
        except Exception:
            pass
    m = re.search(r"(?:UTC|GMT)\s*([+-])(\d{1,2}):?(\d\d)?", n)
    if m:
        return dt.timezone((1 if m[1] == "+" else -1) * dt.timedelta(hours=int(m[2]), minutes=int(m[3] or 0)))
    w = "I don't know the time zone \"%s\". Read as the owner's own time, so check those events." % n
    if w not in warn:
        warn.append(w)
    return fallback


def lines(text):
    return re.sub(r"\r?\n[ \t]", "", text.replace("\r\n", "\n").replace("\r", "\n")).split("\n")


def prop(line):
    """NAME;PARAM=x;PARAM="a:b":value"""
    m = re.match(r'([\w-]+)((?:;[\w-]+=(?:"[^"]*"|[^;:]*)(?:,"[^"]*")*)*):(.*)$', line, re.S)
    if not m:
        return None
    return m[1].upper(), {a.upper(): b.strip('"') for a, b in re.findall(r';([\w-]+)=("[^"]*"|[^;]*)', m[2])}, m[3]


def plain(s):
    return re.sub(r"\\([,;\\])", r"\1", re.sub(r"\\[nN]", "\n", s)).strip()


def stamp(v, params, tz, blocks):
    """(datetime with a zone, is it all day)"""
    v = v.strip()
    if params.get("VALUE") == "DATE" or re.fullmatch(r"\d{8}", v):
        return dt.datetime.strptime(v[:8], "%Y%m%d").replace(tzinfo=tz), True
    d = dt.datetime.strptime(v.rstrip("Z")[:15], "%Y%m%dT%H%M%S" if len(v.rstrip("Z")) >= 15 else "%Y%m%dT%H%M")
    return d.replace(tzinfo=dt.timezone.utc if v.endswith("Z") else zone(params.get("TZID"), tz, blocks)), False


def length(v):
    m = re.fullmatch(r"([+-])?P(?:(\d+)W)?(?:(\d+)D)?(?:T(?:(\d+)H)?(?:(\d+)M)?(?:(\d+)S)?)?", v.strip())
    if not m:
        return dt.timedelta(0)
    w, d, h, mi, s = (int(x or 0) for x in m.groups()[1:])
    return dt.timedelta(weeks=w, days=d, hours=h, minutes=mi, seconds=s)


def month_days(y, mo, rule):
    """Days in this month that match BYMONTHDAY, or BYDAY like 2TU and -1FR."""
    n = ((dt.date(y + mo // 12, mo % 12 + 1, 1)) - dt.timedelta(1)).day
    out = set()
    if "BYMONTHDAY" in rule:
        out = {d if d > 0 else n + 1 + d for d in map(int, rule["BYMONTHDAY"].split(","))}
    if "BYDAY" in rule:
        hit = set()
        for x in rule["BYDAY"].split(","):
            k, wd = re.fullmatch(r"([+-]?\d+)?(\w\w)", x.strip()).groups()
            same = [d for d in range(1, n + 1) if dt.date(y, mo, d).weekday() == DAYS.index(wd)]
            if not k:
                hit |= set(same)
            elif abs(int(k)) <= len(same):
                hit.add(same[int(k) - 1 if int(k) > 0 else int(k)])
        out = out & hit if "BYMONTHDAY" in rule else hit
        if "BYSETPOS" in rule:
            s = sorted(out)
            out = {s[p - 1 if p > 0 else p] for p in map(int, rule["BYSETPOS"].split(",")) if abs(p) <= len(s)}
    return sorted(d for d in out if 1 <= d <= n)


def repeats(start, rule, until_day, all_day, tz):
    """Start times of a repeating event, as local wall clock, so 9:00 stays 9:00 when the clocks change."""
    f, step = rule.get("FREQ"), int(rule.get("INTERVAL", 1))
    count = int(rule["COUNT"]) if "COUNT" in rule else None
    end = None
    if "UNTIL" in rule:
        end, day_only = stamp(rule["UNTIL"], {}, tz, None)
        if day_only:
            end = end.replace(hour=23, minute=59)
        if rule["UNTIL"].endswith("Z") is False:
            end = end.replace(tzinfo=start.tzinfo)
    first, made, turn = start.date(), 0, 0
    months = {int(x) for x in rule["BYMONTH"].split(",")} if "BYMONTH" in rule else None
    byday = {DAYS.index(x.strip()[-2:]) for x in rule["BYDAY"].split(",")} if "BYDAY" in rule else None
    while turn < 20000:
        if f == "DAILY":
            days = [first + dt.timedelta(turn * step)]
            days = [d for d in days if (not months or d.month in months) and (byday is None or d.weekday() in byday)]
            low = first + dt.timedelta(turn * step)
        elif f == "WEEKLY":
            ws = DAYS.index(rule.get("WKST", "MO"))
            low = first - dt.timedelta((first.weekday() - ws) % 7) + dt.timedelta(7 * turn * step)
            days = sorted(low + dt.timedelta((w - ws) % 7) for w in (byday if byday is not None else {first.weekday()}))
            days = [d for d in days if not months or d.month in months]
        elif f == "MONTHLY":
            k = first.year * 12 + first.month - 1 + turn * step
            y, mo = k // 12, k % 12 + 1
            low = dt.date(y, mo, 1)
            r = rule if "BYDAY" in rule or "BYMONTHDAY" in rule else {"BYMONTHDAY": str(first.day)}
            days = [dt.date(y, mo, d) for d in month_days(y, mo, r) if not months or mo in months]
        else:   # YEARLY
            y = first.year + turn * step
            low, days = dt.date(y, 1, 1), []
            for mo in sorted(months or {first.month}):
                r = rule if "BYDAY" in rule or "BYMONTHDAY" in rule else {"BYMONTHDAY": str(first.day)}
                days += [dt.date(y, mo, d) for d in month_days(y, mo, r)]
        if low > until_day:
            return
        turn += 1
        for d in days:
            if d < first:
                continue
            s = dt.datetime.combine(d, start.time(), start.tzinfo)
            if end and s > end or count is not None and made >= count or d > until_day:
                return
            made += 1
            yield s


def read_ics(path, tz, frm, to, me):
    raw = open(path, "rb").read()
    try:
        text = raw.decode("utf-8-sig")
    except UnicodeDecodeError:
        text = raw.decode("cp1252", "replace")
    if "BEGIN:VCALENDAR" not in text:
        sys.exit("STOP: %s isn't a calendar export." % path)
    blocks, events, stack, cur, tzid = {}, [], [], None, None
    for l in lines(text):
        p = prop(l)
        if not p:
            continue
        k, par, v = p
        if k == "BEGIN":
            stack.append(v.upper())
            if v.upper() == "VEVENT":
                cur = {"x": [], "ex": [], "rd": [], "att": []}
        elif k == "END":
            if stack:
                stack.pop()
            if v.upper() == "VEVENT" and cur is not None:
                events.append(cur)
                cur = None
        elif k == "X-WR-TIMEZONE" and not stack[1:]:
            tz_file = zone(v, tz)
            blocks["*"] = tz_file
        elif stack[-1:] == ["VTIMEZONE"]:
            if k == "TZID":
                tzid = v.strip()
            elif k == "X-LIC-LOCATION":
                blocks[tzid] = v.strip()
        elif cur is not None and stack[-1:] == ["VEVENT"]:
            if k == "EXDATE":
                cur["ex"].append((v, par))
            elif k == "RDATE":
                cur["rd"].append((v, par))
            elif k == "ATTENDEE":
                cur["att"].append((v.lower(), par))
            else:
                cur[k] = (v, par)
    home = blocks.pop("*", tz)
    moved = {}
    for e in events:
        if "RECURRENCE-ID" in e and "UID" in e:
            moved.setdefault(e["UID"][0], set()).add(stamp(*e["RECURRENCE-ID"], home, blocks)[0])
    out = []
    for e in events:
        name = plain(e["SUMMARY"][0]) if "SUMMARY" in e else "(no title)"
        if "DTSTART" not in e:
            warn.append("\"%s\" has no start time in the file." % name)
            continue
        if e.get("STATUS", ("",))[0].upper() == "CANCELLED":
            continue
        if me and any(me.lower() in a and p.get("PARTSTAT", "").upper() == "DECLINED" for a, p in e["att"]):
            continue
        try:
            s, allday = stamp(*e["DTSTART"], home, blocks)
            if "DTEND" in e:
                span = stamp(*e["DTEND"], home, blocks)[0] - s
            elif "DURATION" in e:
                span = length(e["DURATION"][0])
            else:
                span = dt.timedelta(days=1) if allday else dt.timedelta(0)
        except ValueError:
            warn.append("\"%s\" has a date I can't read." % name)
            continue
        if allday:
            s = s.replace(tzinfo=tz)
        where, notes = plain(e["LOCATION"][0]) if "LOCATION" in e else "", plain(e["DESCRIPTION"][0]) if "DESCRIPTION" in e else ""
        base = {"title": name, "where": where, "notes": re.sub(r"<[^>]+>", " ", notes), "allday": allday, "free": e.get("TRANSP", ("",))[0].upper() == "TRANSPARENT",
                "maybe": e.get("STATUS", ("",))[0].upper() == "TENTATIVE", "link": bool(re.search(LINK, " ".join([where, notes, e.get("URL", ("",))[0]] + [e[k][0] for k in e if k.startswith("X-") and "CONFERENCE" in k or k.startswith("X-MICROSOFT-SKYPE")]), re.I)),
                "repeat": "RRULE" in e, "uid": e.get("UID", ("",))[0]}
        starts = [s]
        if "RRULE" in e and "RECURRENCE-ID" not in e:
            rule = dict(x.split("=", 1) for x in e["RRULE"][0].upper().split(";") if "=" in x)
            odd = [k for k in rule if k in ("BYHOUR", "BYMINUTE", "BYSECOND", "BYWEEKNO", "BYYEARDAY") or (k == "BYSETPOS" and rule.get("FREQ") != "MONTHLY")]
            if rule.get("FREQ") not in ("DAILY", "WEEKLY", "MONTHLY", "YEARLY") or odd:
                warn.append("\"%s\" repeats in a way I can't work out. Only the first one is counted. Check it yourself." % name)
            else:
                starts = list(repeats(s, rule, to.date() + dt.timedelta(1), allday, home))
                if s not in starts:
                    starts.insert(0, s)
        for v, par in e["rd"]:
            starts += [stamp(x, par, home, blocks)[0] for x in v.split(",") if "/" not in x]
        gone, gone_days = set(), set()
        for v, par in e["ex"]:
            for x in v.split(","):
                d, day_only = stamp(x, par, home, blocks)
                (gone_days if day_only else gone).add(d.date() if day_only else d)
        if "RECURRENCE-ID" not in e:
            gone |= moved.get(base["uid"], set())
        for b in starts:
            if b in gone or b.date() in gone_days:
                continue
            x = b + span if allday else (b.astimezone(dt.timezone.utc) + span)
            if allday:
                x = dt.datetime.combine((b + span).date(), dt.time(0), tz)
            if x >= frm and b < to:
                out.append({**base, "start": b.astimezone(tz), "end": x.astimezone(tz)})
    return out, len(events)


def when(s, tz):
    s = s.strip().replace("T", " ")
    for f in ("%Y-%m-%d %H:%M", "%Y-%m-%d %H:%M:%S", "%Y-%m-%d %I:%M %p", "%Y-%m-%d", "%m/%d/%Y %H:%M", "%m/%d/%Y %I:%M %p", "%m/%d/%Y"):
        try:
            return dt.datetime.strptime(re.sub(r"(?:Z|[+-]\d\d:\d\d)$", "", s), f).replace(tzinfo=tz), "%H" not in f and "%I" not in f
        except ValueError:
            pass
    try:
        return dt.datetime.fromisoformat(s), False
    except ValueError:
        sys.exit("STOP: I can't read the time \"%s\". Write it like 2026-12-15 09:00" % s)


def read_csv(path, tz, frm, to):
    out, n = [], 0
    for r in csv.DictReader(open(path, encoding="utf-8-sig")):
        r = {(k or "").strip().lower(): (v or "").strip() for k, v in r.items()}
        if not r.get("start"):
            if any(r.values()):
                warn.append("\"%s\" has no start time." % r.get("title", "?"))
            continue
        n += 1
        raw = r["start"]
        if re.search(r"(?:Z|[+-]\d\d:\d\d)$", raw) and "T" in raw:      # a connected calendar's own format
            s, day = dt.datetime.fromisoformat(raw.replace("Z", "+00:00")).astimezone(tz), False
            e = dt.datetime.fromisoformat(r["end"].replace("Z", "+00:00")).astimezone(tz) if r.get("end") else s
        else:
            s, day = when(raw, tz)
            e = when(r["end"], tz)[0] if r.get("end") else s + dt.timedelta(days=1 if day else 0)
        day = day or r.get("all_day", "").lower() in ("yes", "true", "1", "y")
        if day:
            s = s.replace(hour=0, minute=0)
            e = max(e.replace(hour=0, minute=0), s + dt.timedelta(1))
        x = r.get("location", "") + " " + r.get("notes", "")
        if e >= frm and s < to:
            out.append({"title": r.get("title") or "(no title)", "where": r.get("location", ""), "notes": r.get("notes", ""), "allday": day, "free": False, "maybe": False,
                        "link": bool(re.search(LINK, x, re.I)), "repeat": False, "uid": "", "start": s, "end": e})
    return out, n


def t(d):
    return d.strftime("%I:%M%p").lstrip("0").lower().replace(":00", "")


def day_name(d):
    return d.strftime("%A, %B ") + str(d.day)


def mins(d):
    m = int(d.total_seconds() // 60)
    return "%d min" % m if m < 90 else ("%.1f" % (m / 60)).replace(".0", "") + " hours"


def span(e):
    if e["start"] == e["end"]:
        return t(e["start"])
    return t(e["start"]) + " to " + t(e["end"]) + (" (%s)" % e["end"].strftime("%a") if e["end"].date() != e["start"].date() else "")


def same_place(a, b):
    f = lambda s: re.sub(r"\W+", "", s.lower())[:18]
    return f(a["where"]) == f(b["where"])


def needs_place(e):
    if e["link"] or e["where"] or e["allday"] or e["free"] or re.search(PRIVATE, e["title"], re.I):
        return ""
    if re.search(r"(?:\+?\d[\d ().-]{8,}\d)|555-01\d\d", e["notes"] + e["title"]):
        return ""
    return "no link or phone number" if re.search(REMOTE, e["title"], re.I) else "no address or link"


def escape_ics(s):
    return s.replace("\\", "\\\\").replace(";", "\\;").replace(",", "\\,").replace("\n", "\\n")


def invite(a, tz):
    if not (a.title and a.start):
        sys.exit("STOP: an invite needs --title and --start.")
    s = when(a.start, tz)[0]
    e = s + dt.timedelta(minutes=a.minutes)
    u = lambda d: d.astimezone(dt.timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    L = ["BEGIN:VCALENDAR", "VERSION:2.0", "PRODID:-//virtual-assistant//EN", "METHOD:PUBLISH", "BEGIN:VEVENT", "UID:%s@virtual-assistant" % uuid.uuid4(),
         "DTSTAMP:" + u(dt.datetime.now(dt.timezone.utc)), "DTSTART:" + u(s), "DTEND:" + u(e), "SUMMARY:" + escape_ics(a.title)]
    L += ["LOCATION:" + escape_ics(a.place)] if a.place else []
    L += ["DESCRIPTION:" + escape_ics(a.notes)] if a.notes else []
    L += ["STATUS:TENTATIVE", "END:VEVENT", "END:VCALENDAR"]
    out = []
    for l in L:
        b = ""
        for c in l:             # calendar files fold at 75 bytes
            if len((b + c).encode()) > 73:
                out.append(b)
                b = " "
            b += c
        out.append(b)
    with open(a.invite, "w", encoding="utf-8", newline="") as f:
        f.write("\r\n".join(out) + "\r\n")
    print("Saved %s: %s, %s, %s to %s. Nothing was sent." % (a.invite, a.title, day_name(s), t(s), t(e)))


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    A = ap.add_argument
    A("files", nargs="*")
    A("--now"); A("--tz"); A("--days", type=int, default=7); A("--hours", default="8-17"); A("--workdays", default="12345")
    A("--travel", type=int, default=30); A("--notice", type=float, default=2); A("--slots", type=int); A("--slot-days", type=int, default=7)
    A("--also"); A("--me"); A("--invite"); A("--title"); A("--start"); A("--minutes", type=int, default=60); A("--place"); A("--notes")
    a = ap.parse_args()
    if a.tz:
        try:
            tz = ZoneInfo(a.tz)
        except Exception:
            sys.exit("STOP: no time zone called %s. Write it like America/Chicago. On Windows, run: pip install tzdata" % a.tz)
    else:
        tz = dt.datetime.now().astimezone().tzinfo
        for f in a.files:
            m = re.search(r"^X-WR-TIMEZONE:(.+?)\s*$", open(f, "rb").read().decode("utf-8", "replace"), re.M) if f.lower().endswith(".ics") else None
            if m:
                tz = zone(m[1], tz)
                break
        print("Time zone: %s. If that isn't the owner's, add --tz" % tz)
    if a.invite:
        return invite(a, tz)
    if not a.files:
        sys.exit(__doc__)
    now = when(a.now, tz)[0] if a.now else dt.datetime.now(tz)
    if now.tzinfo != tz:
        now = now.astimezone(tz)
    lo, hi = [(int(x.split(":")[0]), int((x.split(":") + ["0"])[1])) for x in a.hours.split("-")]
    today = dt.datetime.combine(now.date(), dt.time(0), tz)
    far = today + dt.timedelta(max(a.days, a.slot_days) + 1)
    ev, n = [], 0
    for f in a.files:
        got, k = read_ics(f, tz, today, far, a.me) if f.lower().endswith((".ics", ".ical", ".ifb")) else read_csv(f, tz, today, far)
        ev += got
        n += k
    seen, uniq = set(), []
    for e in sorted(ev, key=lambda e: (e["start"], e["end"], e["title"])):      # same event in two calendars
        k = (e["start"], e["end"], e["title"].lower())
        if k not in seen:
            seen.add(k)
            uniq.append(e)
    ev = uniq
    print("NOW: %s, %s (%s). %d events in the file%s." % (day_name(now), t(now), now.tzname(), n, "" if len(a.files) == 1 else "s"))
    trouble = []
    off_days = {}
    for i in range(max(a.days, a.slot_days) + 1):
        d0 = dt.datetime.combine(today.date() + dt.timedelta(i), dt.time(0), tz)
        d1 = dt.datetime.combine(d0.date() + dt.timedelta(1), dt.time(0), tz)
        es = [e for e in ev if e["start"] < d1 and (e["end"] > d0 or e["start"] == e["end"] >= d0)]
        al, tm = [e for e in es if e["allday"]], [e for e in es if not e["allday"]]
        off = [e for e in al if re.search(OFF, e["title"], re.I) and not re.search(r"\bkick.?off|drop.?off|day off work for\b", e["title"], re.I)]
        off_days[d0.date()] = [e["title"] for e in off]
        if i >= a.days:
            continue
        if i in (0, 1) or es:
            print("\n%s%s" % (day_name(d0), " (TODAY)" if i == 0 else ""))
        for e in al:
            print("  all day: %s" % e["title"])
        for e in tm:
            print("  %-20s %s%s%s" % (span(e) if e["start"] >= d0 else "until " + t(e["end"]), e["title"], " | " + e["where"].replace("\n", ", ") if e["where"] else " | online" if e["link"] else "",
                                      " (maybe)" if e["maybe"] else " (shows as free)" if e["free"] else " (done)" if e["end"] <= now and i == 0 else ""))
        if not es and i < 2:
            print("  nothing on it")
        dn = day_name(d0)
        busy = [e for e in tm if not e["free"] and e["end"] > max(now, d0)]
        if off and busy:
            trouble.append("%s: the day says \"%s\" but has %s on it." % (dn, off[0]["title"], ", ".join('"%s"' % e["title"] for e in busy)))
        for x in range(len(busy)):
            p = busy[x]
            for q in busy[x + 1:]:
                if q["start"] < p["end"]:
                    trouble.append("DOUBLE BOOKED %s: \"%s\" %s and \"%s\" %s.%s" % (dn, p["title"], span(p), q["title"], span(q), " One is only a maybe." if p["maybe"] or q["maybe"] else ""))
            later = [q for q in busy[x + 1:] if q["start"] >= p["end"]]
            if later:
                q = later[0]
                gap = q["start"] - p["end"]
                if p["where"] and q["where"] and not same_place(p, q) and not re.search(LINK, p["where"] + q["where"], re.I) and gap < dt.timedelta(minutes=a.travel):
                    trouble.append("NO TRAVEL TIME %s: \"%s\" ends %s at %s, \"%s\" starts %s at %s. %s between them." % (
                        dn, p["title"], t(p["end"]), p["where"].split("\n")[0], q["title"], t(q["start"]), q["where"].split("\n")[0], "Nothing" if not gap else mins(gap)))
        for e in busy:
            m = needs_place(e)
            if m:
                trouble.append("MISSING %s %s: \"%s\" has %s." % (dn, t(e["start"]), e["title"], m))
            if e["end"] - e["start"] > dt.timedelta(hours=12):
                trouble.append("CHECK %s: \"%s\" runs %s. Is the end time right?" % (dn, e["title"], mins(e["end"] - e["start"])))
            elif e["start"] >= d0 and (e["start"].hour < 5 or e["start"].hour >= 23):
                trouble.append("CHECK %s: \"%s\" is at %s. Morning and evening may be mixed up." % (dn, e["title"], t(e["start"])))
        if len(busy) >= 2:
            first, edge, best = max(busy[0]["start"], d0), busy[0]["end"], dt.timedelta(0)
            for e in busy[1:]:
                best = max(best, e["start"] - edge)
                edge = max(edge, e["end"])
            if edge - first >= dt.timedelta(hours=5) and best < dt.timedelta(minutes=30):
                trouble.append("NO BREAK %s: %s to %s with no gap of 30 minutes." % (dn, t(first), t(min(edge, d1))))
    titles = {}
    for e in ev:
        if not e["repeat"] and not e["allday"] and e["start"] < today + dt.timedelta(a.days) and e["end"] > now:
            titles.setdefault(re.sub(r"\W+", " ", e["title"].lower()).strip(), []).append(e)
    for k, v in titles.items():
        if len(v) > 1 and k != "no title" and not re.search(PRIVATE, k):
            trouble.append("SAME NAME TWICE: \"%s\" is on %s. Two visits, or one that got moved and not deleted?" % (v[0]["title"], " and ".join("%s %s" % (x["start"].strftime("%a"), t(x["start"])) for x in v)))
    print("\nTROUBLE" if trouble else "\nTROUBLE: none found")
    for x in trouble:
        print("- " + x)
    for x in warn:
        print("- CAN'T TELL: " + x)

    need = dt.timedelta(minutes=a.slots or 60)
    pad = dt.timedelta(minutes=a.travel)
    found = {}
    for i in range(a.slot_days + 1):
        d = today.date() + dt.timedelta(i)
        if str(d.isoweekday()) not in a.workdays or off_days.get(d):
            continue
        if (d.month, d.day) in ((12, 25), (1, 1)):
            print("\n(%s is a holiday for most people, so it isn't offered.)" % day_name(d))
            continue
        w0, w1 = dt.datetime.combine(d, dt.time(*lo), tz), dt.datetime.combine(d, dt.time(*hi) if hi[0] < 24 else dt.time(23, 59), tz)
        s = w0
        while s + need <= w1:
            ok = s >= now + dt.timedelta(hours=a.notice)
            for e in ev:
                if e["allday"] or e["free"]:
                    continue
                gap = pad if e["where"] and not re.search(LINK, e["where"], re.I) else dt.timedelta(0)
                if s < e["end"] + gap and s + need > e["start"] - gap or (e["start"] == e["end"] and s <= e["start"] < s + need):
                    ok = False
            if ok:
                found.setdefault(d, []).append(s)
            s += dt.timedelta(minutes=30)
    # three different days if we can, not all mornings
    pick, turn = [], 0
    for d, ss in found.items():
        if len(pick) < 3:
            am, pm = [s for s in ss if s.hour < 12], [s for s in ss if s.hour >= 12]
            pool = (am or pm) if turn % 2 == 0 else (pm or am)
            whole = [s for s in pool if s.minute == 0] or pool
            pick.append(whole[0])
            turn += 1
    extra = [s for ss in found.values() for s in ss if all(abs(s - p) >= need + dt.timedelta(hours=1) for p in pick)]
    while len(pick) < 3 and extra:
        pick.append(extra[0])
        extra = [s for s in extra if abs(s - pick[-1]) >= need + dt.timedelta(hours=1)]
    pick.sort()
    print("\nOPEN TIMES, %s each, with %d min of travel around jobs" % (mins(need), a.travel))
    if not pick:
        print("- none in the next %d days inside %s. Try a shorter time or --slot-days 14." % (a.slot_days, a.hours))
    other = zone(a.also, None) if a.also else None
    for s in pick:
        print("- %s, %s to %s%s" % (day_name(s), t(s), t(s + need), " (%s %s there)" % (t(s.astimezone(other)), s.astimezone(other).tzname()) if other else ""))
    for d, ss in found.items():
        runs, b, prev = [], ss[0], ss[0]
        for s in ss[1:] + [None]:
            if s is None or s - prev > dt.timedelta(minutes=30):
                runs.append("%s to %s" % (t(b), t(prev + need)))
                b = s
            prev = s
        print("  free %s: %s" % (d.strftime("%a %b ") + str(d.day), ", ".join(runs)))


if __name__ == "__main__":
    main()
