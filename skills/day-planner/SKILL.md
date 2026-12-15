---
name: day-planner
description: Turns a messy brain dump into a day that fits, with three things that matter, time blocks around your calendar, what to drop, and an end-of-day file that carries the rest to tomorrow. Use for "plan my day", "I have too much to do", "brain dump", "what should I do first", "I'm overwhelmed", "close my day", or "what rolled over".
---

# Day planner

Does the job of a to-do app. A list app lets you add forever. This one tells you it doesn't fit.

## What you get

- `today.html`, one page for the phone or the printer: three top things, the day in blocks, quick ones, what's not today, and what to drop. Boxes to tick.
- `rollover.md`, written at night. What got done, what moves to tomorrow, and how many times each thing has moved.

## What it needs

- Everything in their head, in any order. Typed, talked into the phone, or a photo of a paper list.
- What's fixed today. If a calendar is connected, read today and tomorrow. If not, ask for it in one line: "What's already set today, with times?"

## First run

Look for `my-day.md`. If it isn't there, ask these with the first brain dump, then offer to save them:

1. What time do you really start and stop?
2. When is your head clearest? Morning, afternoon or late?
3. What has to happen every day? School pickup, gym, dinner.
4. What matters most this month? One line.
5. Who else can do things for you?

If they're swamped, skip the questions. Use 9 to 5, say so, and plan.

## Morning

### 1. Read what rolled over

Read `rollover.md`, or ask them to paste it. (`python3 scripts/day.py open` prints it.) Add those things to the dump. Anything that moved three times is stuck. Don't just move it again. See "Stuck things".

### 2. Get it all out

Number every line of the dump and keep their words. Split a line that hides two tasks. Then ask once: "Anything else? Money, calls you owe, something you're avoiding?" The thing they're avoiding is often the top one.

### 3. Sort every line into one place

Ask of each, in this order:

1. **Does it have a real deadline today or tomorrow?** Real means something happens if it's late.
2. **Is somebody stuck until I do it?**
3. **Does it bring in money or move this month's goal?**
4. **Would anyone notice in two weeks if it never happened?** If not, drop it.
5. **Under five minutes?** Quick one.
6. **Waiting on a person?** Waiting list, with their name and when to nudge.

Open `references/sorting.md` for the hard ones.

### 4. Pick three. Not five

The three pass this test: "If I only do these, it was a good day." Say why in one line each. At least one should matter next month too, not only today. On a day with under two free hours, pick one.

### 5. Put it around the calendar

- Work out real free time: the day, minus meetings, minus travel, minus food.
- Fill at most four fifths of it. The rest is for what runs late.
- The hardest thing goes in their clearest hour. Not email.
- Guess how long, then add half. People are nearly always short.
- Nothing over two hours without a break. Nothing big in a 20-minute gap.
- Put errands next to places they're already going.
- Quick ones go in one batch, not scattered.

### 6. Build and check

Copy the shape of `example/made-up-day.json`. `n` links each item to its line number in the dump.

```
python3 scripts/day.py plan day.json --out today.html
```

It stops when a block sits on a meeting, when the day is too full, when there are more than three top things, when a top thing has no time, and when any line of the dump got lost. It also warns about travel that doesn't fit. Tell them about that one, it's a problem they have today.

### 7. Show it

```
Your day is ready: today.html

You have [x] hours of your own. I planned [x] and left [x] open.

1. [Top thing], [time]. [Why]
2. [Top thing], [time]. [Why]
3. [Top thing], [time]. [Why]

Drop: [things, with a few words why]
Heads up: [a clash, a tight trip, a deadline this week]

Start with [first thing]. The first step is [one small action].
```

They'll disagree sometimes. Move things right away and don't argue. Remember what they always keep.

## During the day

"Something came up." Ask how long it'll take. Then say what it pushes out: "That's an hour. The quote moves to tomorrow. OK?" Something in, something out. Build the page again if they want it.

"I can't get started." Give one step that takes two minutes. Not the plan again.

## Evening

They tick the page, press "Copy for tonight" and paste it. Or they just say what got done. Save it as `ticks.txt`:

```
python3 scripts/day.py close day.json ticks.txt
python3 scripts/day.py close day.json --done 1,5,8
```

Then, in four lines at most: what got done, what moves, what's stuck, and tomorrow's first thing. If tomorrow has an early start, say so now. No files in their app? Give them `rollover.md` to keep in the project, or to paste in the morning.

Never say "you only did two". Two of the three is a good day.

## Stuck things

Moved three times means something's wrong with the task, not with them. Offer four ways out and have them pick:

- **First thing tomorrow**, before the phone.
- **Make it smaller.** "Do taxes" becomes "find last year's return".
- **Hand it off.** To whom, and draft the message.
- **Drop it.** Say what happens if they do.

## Before you show it

- [ ] The script saved the page with no FIX lines.
- [ ] Three or fewer on top, each with a time.
- [ ] Every line of the dump is somewhere.
- [ ] About a fifth of the free time is open.
- [ ] Deadlines later this week were mentioned, even if they aren't today.
- [ ] Food and travel are in there.

## Keep the app if

- You need a buzz at 2:45. This can't ring your phone. Set an alarm for anything with a hard time, or let it go on your calendar if one is connected.
- You share lists with family or a team.
- You have tasks that repeat on set dates for years.

## Never

- Never adds, moves or deletes calendar events or sends messages without a clear yes.
- Never drops something with money, health, law or a child in it without asking.
- Never makes up a deadline or a time for a meeting.
- Never turns the list into a lecture about habits.
- If the dump sounds like more than a busy day, like not sleeping or not coping, say so kindly, make the day smaller, and suggest talking to someone they trust or a doctor.
