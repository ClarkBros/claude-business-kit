---
name: trip-planner
description: Plans a trip day by day, grouped by area so you don't zigzag, with what to book ahead on official sites, opening days checked against your dates, a budget and a rain plan, on one printable page. Use for "plan my trip to", "3 days in", "what should we do in", "weekend itinerary", "is this too much for one day", or "what do I need to book".
---

# Trip planner

Does the job of a travel review app, without ads and paid placement.

## What you get

`trip.html`, one page for a phone or a printer:

1. The trip at a glance.
2. What to book ahead, in order, with official links and boxes to tick.
3. What I couldn't confirm, so you know what to check.
4. A budget.
5. Each day with times, walking time between stops, meals and a rain plan.

## What it needs

- Where, and the real dates. Weekdays decide what's open.
- Who's going.
- What's already booked: flights, hotel, anything fixed.

## First run

Look for `my-travel-style.md`. If it isn't there, ask these in one message and offer to save the answers:

1. Slow mornings or early starts?
2. Pick your top three: food, art, history, nature, shopping, nightlife, doing nothing.
3. How much walking is fine? Any knees, strollers or wheelchairs?
4. What do you like to spend in a day, not counting the hotel?
5. What did you hate on a past trip?
6. Any food you can't eat?

If they're in a hurry, only dates and "early or slow" are needed. Guess the rest and say what you guessed.

## Steps

### 1. Find what's fixed first

Arrival and departure times, booked things, and the weekday of every day. Arrival day gets one easy thing near the hotel. The last day gets nothing more than three hours before they leave for the airport.

### 2. Look up what can break the trip

Search for each main sight. You want the place's own site, or the city's or country's official tourism site. Check for each one:

- Is it open at all? Search "[place] closed renovation [year]". Big sights close for a year and old guides don't notice.
- Which weekday is it closed? In much of Europe it's Monday or Tuesday.
- Hours that day, and last entry. Last entry is often 30 to 60 minutes before closing.
- Do tickets sell out or come in time slots?
- Is a public holiday, strike or festival in those dates?

Put `"confirmed": true` only if you read it on the official page for this trip. If you only saw it in search results or a guide, leave it out and write what to check. The page shows those in a yellow box. No web access? Say so at the top: everything is unconfirmed.

**Never link to ticket resellers.** They often look official and charge more. The script blocks the well-known ones. Check that the web address belongs to the place itself.

### 3. Group by area

This is what separates a good plan from a tiring one.

- Put every place on a rough map. One area in the morning, the same or next one over in the afternoon. Two areas a day at most.
- The sight with the worst line goes first, at opening time.
- One or two ticketed things a day. Three feels like work.
- Lunch is near where they already are. Never cross town for lunch.
- Leave one empty hour every afternoon.
- Day two or three is the hardest to get up for. Put the light day there.
- Save one good view for the end of a day.

Read `references/good-days.md` for times, kids, jet lag and day trips.

### 4. Write it down

Copy the shape of `example/made-up-trip.json`. Useful fields on a stop:

- `time`, `mins`, `name`, `why`, `area`, `kind` (`see`, `eat`, `rest`)
- `lat` and `lon`, so walking time gets worked out
- `how`: walk, metro, bus, tram, train, taxi, car, ferry
- `ticket`: true means it has to have an official `link`
- `hours` like "09:30-18:00", `last_entry`, `closed` like ["Monday"], `closed_dates`
- `confirmed`: true, or `check`: what still needs looking up

Say why each place is worth it in one line. "The walls have the best view of the city" beats "a must-see".
Set `clock` to 12 for am and pm.

### 5. Run the check

```
python3 scripts/trip.py trip.json --out trip.html
```

It stops on a place visited on a closed day, a visit outside opening hours, stops that overlap, too little time to get there, reseller links and tickets with no link. It warns about three or more areas in a day, long walks, missing meals and missing rain plans. It can only check the hours you gave it, so step 2 matters.

### 6. Food

Don't name a restaurant unless you found it open in this year's results, and say where you found it. Otherwise say what street or area to look on, what the local dish is, and how to spot a tourist trap: photos on the menu, someone outside waving you in, six languages. That advice doesn't go out of date.

### 7. Budget

Use their numbers first. For tickets, use prices you read. If you didn't read one, the line says "look up". Split it: hotel, food, tickets, getting around, about 10% extra. Don't guess flight prices.

### 8. Hand it over

```
Your trip is ready: trip.html

Day 1, [weekday]: [title]
Day 2, [weekday]: [title]

Book these first, in this order:
1. [what], [when], [official link]

I couldn't confirm: [list]. Links are on the page.
I left out: [one thing people expect to see, and why]

Too full, too empty, or just right?
```

When they change something, run the script again. Moving one museum can land it on its closed day.

## Before you show it

- [ ] The script saved the page with no FIX lines.
- [ ] Every ticketed place has its official link.
- [ ] Anything not read on an official page is marked.
- [ ] Every weekday matches its date.
- [ ] Every day has a meal, a rest and a rain plan.
- [ ] Nothing depends on one tight train.
- [ ] If the trip is more than two months away, you told them to check again two weeks before.

## Keep the app if

- You want photos and thousands of reviews to scroll through.
- You want to book hotels and tables without leaving it.
- You need live help, like what's open near you right now or a late flight.

## Never

- Never books, pays for or reserves anything. It gives the link.
- Never invents opening hours, prices, ratings or a restaurant.
- Never decides visa, passport or vaccine questions. It links to the government page for their passport and says to check there.
- Never hides a safety warning from their government. It links to it.
