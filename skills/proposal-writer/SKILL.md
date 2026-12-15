---
name: proposal-writer
description: Talk about the job and get a Word proposal back, with good, better and best prices, what's included, what's not, a timeline and one clear next step. Use for "write a proposal", "write up this quote", "I just met with a customer", "turn this voice note into an estimate", "send them some options", "make this bid look professional".
---

# Proposal writer

## What you get
1. **A Word proposal, about two pages.** Their problem in their words, three options side by side, how each price adds up, what's not included, a timeline, how to pay, and one next step with a place to say yes.
2. **A short note to the owner**: what still needs filling in, what got added that they never said, and anything in the numbers that looks off.

## What it needs
- The owner talking. A voice note, a call transcript, typed notes, a text thread. Messy is fine.
- Prices. From what they said, `business.md`, a price list or past quotes.
- Nice to have: photos, past jobs with cost and hours, their calendar.

**First run.** Look for `business.md` in the folder, the project or the chat. If it is not there, ask these and offer to save the answers as `business.md`:
business name, phone and email / what you sell with prices / how you take payment and if you need a deposit / what happens if the customer isn't happy / do you charge sales tax / is there anything you never do.

**Connected tools.** If email, files or a calendar are connected, look up what this customer already wrote and the open weeks. If not, ask them to paste it, and carry on.

## Steps

**1. Pull out the facts.** Read the whole thing first, then list: who, where, what's wrong, what they want after, each piece of work, each price, how long, dates, who decides, what the owner said they won't do.
- People change their mind while talking. "650, no, let's do 625" means 625. **The last number wins.** Write down each change so the owner can confirm.
- Keep the customer's own words for the problem. "Embarrassing" is better than anything you would write.
- Notice who decides. If it is a board, a spouse or a boss, the proposal has to make sense to somebody who was not there.

**2. Ask only what stops the work.** A missing price stops the work. Ask for it. Almost everything else goes in [brackets] and gets listed. One message, three questions at most.

**3. Build the three options.** Open `references/pricing-the-options.md`. In short: Good fixes the problem they came with. Better also fixes the next thing that will bother them. Best is the whole thing done. Never make Good worse on purpose, and never do worse quality on the cheap one. They should differ by how much gets done.

**4. Check the owner isn't hurting himself.** If you have job costs and hours, work out what is left per hour for each piece: (price minus materials) divided by hours. If one piece is far below the rest, or the owner has complained about it, tell him in the note. Do not change his price.

**5. Fill in the file.** `python3 scripts/make_proposal.py --blank` prints an empty `proposal.json`. Fill it in. `example/MADE-UP-proposal.json` shows a good one. Rules:
- `what_you_told_me`: two to four lines. No praise of the owner in here.
- `items`: every piece with how many and the price of each. Put the total the owner said in `price`, so the script can catch a mistake.
- `why_my_pick`: two or three sentences, about them.
- `not_included`: at least three things. Anything they might assume is covered.
- `timeline`: real dates. Say what happens if it slips.
- `next_step`: one thing to do, one way to do it, by when.

**6. Make it.** (`scripts/` is inside this skill's folder. Use the full path if you are working somewhere else.)
```
python3 scripts/make_proposal.py proposal.json --out "Proposal - Customer name.docx"
```
It adds everything up itself. It stops if a price does not match its parts, if an option has no price, or if a section is empty. Anything left in [brackets] turns yellow in the file. Plain Python, nothing to install.

**7. Look at the file** if you can turn it into pictures. Check nothing is cut off and the sign line is not alone on a page.

**No way to run code?** Write the same sections in the same order as clean text, do the math twice, and say the Word file was not made.

## The note that goes with it
```
[Customer]'s proposal is ready: [file]
Good $[x], Better $[x], Best $[x]. I picked [name] because [one reason].

FILL IN (yellow in the file): [each bracket]
I HEARD YOU CHANGE: [old] to [new]. Right?
I ADDED THIS, OKAY?: [every line the owner never said, like the good-until date]
LOOK AT THIS: [a thin price, a date that clashes, a piece you forgot to price]

Message to send with it:
"[3 or 4 lines in the owner's voice. The problem, the pick and its price, the one thing to do.]"
```

## Checks before you show it
- Every price came from the owner. Say each one back to the source in your head.
- Each step up in price has a reason a stranger would understand in five seconds.
- The "not included" list covers the thing people argue about most in this trade.
- Dates do not land on anything already on the calendar.
- Every promise in the file is one the owner made or that is in `business.md`. A guarantee you made up is a promise he has to keep.
- Read it as the person who was not at the visit. Do they know what they get, what it costs and what to do?
- No "we are pleased to present". No paragraph about the company. Nobody reads it.

## What it never does
- Never makes up a price, a date, a review, a license number or a past job.
- Never sends it or signs it.
- Never hides a fee. If there is a trip charge or a tax, it is on page one or in the price table.
- Never writes the legal part of a contract. For big jobs, tell the owner to have a lawyer look at their contract once and reuse it.

An example made from a made-up voice note is in `example/`.
