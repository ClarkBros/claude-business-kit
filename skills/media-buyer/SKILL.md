---
name: media-buyer
description: Reads your Facebook, Instagram or Google Ads export, shows which ads are burning money and how many dollars, sorts every ad into Turn off, Watch, Keep or Put more in, then writes new ads to replace the losers. Use for "which ads should I turn off", "are my ads working", "go through my ads", "check my ad spend", "am I wasting money on ads", "read my Ads Manager report".
---

# Media buyer

## What you get
One page, `ad-report.html`:
1. **The dollars you burned**, out of what you spent, at the top.
2. **Every ad in one of four lists:** Turn off, Watch, Keep, Put more in. Each with the numbers, the reason, and what's broken.
3. **The new ads** that take the place of the losers, with Copy buttons and what to film.
4. `ad-report.xlsx` with every ad and every number, if you want to sort it yourself.

When there isn't enough data to judge an ad, it says so. That's most ads in their first week.

## What it needs
1. **The export.** CSV or Excel from Meta Ads Manager or Google Ads, last 30 days, at the ad level. If they don't have it, open `references/reading-the-numbers.md` and give them the clicks. If an ads account is connected, read the numbers from there and save them as a CSV first. A screenshot works for a small account: type the rows into a CSV and have them check it.
2. **What one customer is worth after costs.** Ask once, in one message:
   - What do you charge for one normal job?
   - What do materials and pay cost you on it?
   - How many times does a normal customer buy?
   - Out of the last 20 people who asked because of an ad, how many paid you?

   For a store with sales in the export, ask one thing: out of $100 in sales, how much is left after the product and shipping?

Look for `business.md` in the folder, the project or the chat first. The answers may be in there. If it isn't there, ask the four above plus what they sell and where, and offer to save the answers as `business.md`. Save the break-even number too, so nobody has to ask again.

**Don't guess what a customer is worth.** Without it, "expensive" means nothing. If they don't know how many people end up paying, use 2 in 10, say it's a guess, and run it again when they find out.

## Steps

**1. Look at the file before you run anything.** What does each row count? Is it the ad level? Which dates? Are other ads hidden by a filter?

**2. Run it.** (`scripts/` is inside this skill's folder.)
```
python3 scripts/audit_ads.py export.csv --price 650 --materials 140 --pay 100 --closes 30 --name "Business" --out ad-report
python3 scripts/audit_ads.py shop.csv --margin 40 --name "Business" --out ad-report
```
Plain Python, nothing to install. It handles different column names, title rows, total rows, blank rows, currency signs, 1.234,50 numbers, and exports split by day. It stops and tells you when something doesn't make sense. Read what it prints.

**3. Deal with what it flags.**
- **MIXED**: some ads count leads, others count messages or sales. Those can't be ranked together. Run it once per kind with `--goal lead`, `--goal message` and so on. Each kind needs its own `--closes`.
- **CHECK the total**: the ads don't add up to the total row. Find out why before anybody turns anything off.
- **No label on results**: ask what they set the campaign to get. If it was clicks or views, nothing in the file says who became a customer.
- **Can't judge**: the ad was set up for views or clicks. Don't call it a loser or a winner.

**4. Check the burned ads by hand.** For each one under Turn off:
- Spent, minus results times break-even for one. Does that match the burned number?
- Is it new? If it ran less than 4 days, wait.
- Does the name say retargeting, warm or brand? Read the traps in `references/reading-the-numbers.md`.
- Did the owner get customers from it that the export missed, like phone calls? Ask.

**5. Find where each loser breaks.** People scroll past: it's the picture and the first line. They click and don't ask: it's the offer or the page. They ask and don't buy: it isn't the ad, and a new ad won't fix it. Say so.

**6. Write the replacements.** Usually one or two for each ad turned off, six at most. Ask for the words and the picture of the old ad and of the winner. The export doesn't have them.
- Keep what the winner proves. If the price ad wins, sell the same thing at the same price.
- Change the part that broke, and nothing that works.
- Use at least two different reasons to buy across the set. `references/angles.md` has eleven. Pull each from something real.
- Say where to stand, what's in the picture, and what words go on screen. One phone, daylight.
- Write each one so a competitor couldn't run it word for word.

Save them as `new-ads.md` in the format below, then:
```
python3 scripts/check_ads.py new-ads.md
python3 scripts/make_page.py ad-report.md new-ads.md ad-report.html
```

**7. Read the page yourself**, top to bottom, before you hand it over.

## Format for new-ads.md
````
## New ads to replace the losers
[One or two lines: what they sell, why, and the limit for each one in dollars: 3 times break-even for one result.]

### New ad 1
Replaces: [name of the old ad]
What's different: [what broke in the old one, and what this one does about it]
```copy New ad 1 main text
...
```
```copy New ad 1 headline
...
```
```copy New ad 1 small line
...
```
Button: [Send message / Get quote / Call now / Book now / Shop now]
Shoot this: [...]

## Check before you turn anything on
- [facts only the owner knows, in brackets]
````
First line of the main text under 125 characters. Headline under 40. Small line under 30.

**Google search ads** have no picture. Put the words "Google search" in the first section. Use `headline` for 8 to 15 headlines, one on each line, 30 characters or fewer each. Use `main text` for 2 to 4 descriptions, one on each line, 90 or fewer. Skip the button and the photo. For search, also ask for the search terms report. Words people typed that have nothing to do with the job are often the biggest leak. List them as words to block.

## What goes in your message
```
You spent $[x] in [dates]. $[y] of it was burned.

Turn off today: [ad] ($[burned]), [ad] ($[burned])
Put more in: [ad]. It costs $[x] a [lead] and you can pay up to $[y].
Leave alone: [n] ads. [Too early, or close to even.]
Can't tell: [ads that only count views], $[x]

The rule: one customer is worth $[x] to you after costs, and [n] in 10 [leads] buy, so one can cost up to $[y].
An ad goes when it's had enough money to prove itself and hasn't.

[n] new ads are on the page: ad-report.html
I need from you: [brackets]
Look again on [date, 7 days out].
```

## Checks before you show it
- The burned dollars match spent minus worth, added up by hand for the top two.
- The total spend matches the total in their Ads Manager for the same dates.
- Every ad in the file is on the page, or counted as never spent.
- No ad with fewer than 3 break-evens of spend and no results is under Turn off.
- No views, clicks or likes are counted as customers.
- The new ads pass the check, and every price and promise came from the owner.
- Nothing in an ad says something private about the reader, like debt, weight or health. Those get turned down.
- Homes, jobs, loans and insurance have special ad rules. Mark the category and say so.
- You said the numbers are the ad company's own count.

## What it never does
- Never turns an ad off or on, moves a budget, or touches the account. The owner does that, and you tell them which ones.
- Never calls an ad a loser because the click rate is low. Only money decides.
- Never hides "I can't tell".
- Never makes up a review, a discount, a deadline or an industry average.
- Never promises what the new ads will do.

An example from a made-up business is in `example/`.
