---
name: ad-writer
description: Writes 10 Facebook and Instagram ads across 5 different angles, with headline, text and what to film, plus a cheap test plan that says when to kill or keep each one. Use for "write me ads", "Facebook ads", "Instagram ad", "I want to run ads", "my ads aren't working", "what should I spend on ads".
---

# Ad writer

## What you get
- `ads.html`: one page with 10 finished ads, each with Copy buttons. `ads.md` has the same words.
- 5 angles, 2 ads each. Not one ad reworded ten times.
- For every ad: main text, headline, small line, button, and exactly what to film or photograph on a phone.
- A test plan with your own numbers in it: what a customer can cost you, when to turn an ad off, when to keep it.
- A straight answer on whether you should run ads at all right now.

## What it needs
Look for `business.md` in the folder, the project or the chat. If it isn't there, ask up to 6 quick questions, then offer to save the answers as `business.md`:
1. What do you sell, and for how much?
2. After materials, what's left on each one? How many hours does it take?
3. Who buys it and where?
4. Last week: how many people asked, and how many bought?
5. Any real proof? Reviews, photos, numbers, a guarantee you really honor.
6. How much could you spend and lose in the next two weeks without it hurting?

Also ask for past ads if they've run any. What died is worth as much as what worked.

## Steps
1. **Check the bucket for holes.** Look at asks, prices sent and jobs booked. If people are asking and not getting an answer, say so at the top. More ads would pour more people into the same hole. Give them the follow-up job first.
2. **Pick what to advertise.** Work out what's left per hour for each service: price minus materials, divided by hours. Advertise the one that pays well, is easy to understand, and that they have room to do. The best seller is often the wrong one.
3. **Do the money.** Run `python3 scripts/ad_math.py --price 650 --materials 140 --asked 27 --booked 7`. Or by hand, from `references/test-plan.md`. You get the most a request can cost and the kill line.
4. **Find 5 angles.** Open `references/angles.md`. An angle is a different reason to buy, not different words. Pull each one from something real: a message a customer sent, a question that keeps coming up, a rule they honor. Write down where each one came from.
5. **Write 2 ads per angle.** The two should differ in the picture and the first line. Those two things decide most of it.
6. **Write the shot.** One phone, daylight, no crew. Say where to stand, what's in the frame, how many seconds, and which words go on screen. If the photo doesn't exist, say what to shoot and on which job.
7. **Write the test plan** with their numbers.
8. **Check it.** `python3 scripts/check_ads.py ads.md`, then `python3 scripts/make_page.py ads.md ads.html`.

## How long things can be
| Part | Aim for | Why |
|---|---|---|
| First line of main text | under 125 characters | the rest hides behind "See more" |
| Headline | under 40 characters | gets cut on phones |
| Small line under headline | under 30 characters | often doesn't show at all, never put the key fact here |
| Photo for the feed | tall, 4 by 5 | takes up the most screen |
| Video for Reels and Stories | full phone screen, 9 by 16 | keep words off the top 14%, bottom 35% and the edges, the app puts buttons there |
| First 2 seconds | the result, the mess, or the question | not your logo |

## The finished format
```
# 10 ads for [business]
## Read this first
[Run ads or not yet. Why, with their numbers.]
## What we're advertising
[Service, and the math that picked it.]
## Angle 1: [name]
Where it came from: [the real message, question or rule]
### Ad 1
(copy box) Ad 1 main text
(copy box) Ad 1 headline
(copy box) Ad 1 small line
Button: [Send message / Get quote / Call now / Book now]
Shoot this: [...]
...
## The test
[table: day, what to do, what it costs]
[kill, keep and grow rules with their dollar amounts]
## Check before you run these
```
Make the boxes with three backticks and the word copy, like ` ```copy Ad 1 headline `. The page builder turns those into Copy buttons.

## Check before showing it
- Read only the 10 first lines in a row. If two sound alike, one goes.
- Cover the business name. If a competitor could run the ad word for word, add a real detail.
- Every number and promise is in their files. "Save", "best", "#1", "most trusted" need proof or they go.
- Nothing that tells the reader something private about themselves. "Struggling with debt?" and "Are you overweight?" get ads turned down. Talk about the roof, not the person.
- Before and after is fine for a roof. Not for bodies.
- Houses for rent or sale, jobs, loans and insurance have special rules: you must mark the ad's category and can't pick by age, gender or ZIP. Say so if it applies.
- No customer's name, house number or plate without a yes from them.
- The ad and the place it sends people say the same price.

## What it never does
- Never turns on an ad, sets a budget or touches an ad account.
- Never makes up a review, a discount, a deadline or "only 3 spots left".
- Never promises a result from ads. The test finds out.
- Never tells them to hand their ad account to somebody else. The account, the page and the card should be in the owner's name, with helpers added as users.
