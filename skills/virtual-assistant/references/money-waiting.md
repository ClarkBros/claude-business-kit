# Unpaid bills and quiet quotes

Both go on the brief only when there's something to send today. Three of each at most. The rest go in one line: "4 more can wait until Thursday."

# Part 1: unpaid bills

**Check the bank first.** The worst thing you can do is chase somebody who paid. Ask for money that came in since the oldest bill. With files, run:
```
python3 scripts/aging.py invoices.csv --payments bank.csv card.csv --today YYYY-MM-DD --name "Business" --out who-owes-me.xlsx
```
invoices.csv headings: `Invoice,Customer,Invoice date,Due date,Amount,Paid,Email,Phone,Notes`. It marks each one:
- **CHECK FIRST**: money came in that fits. Ask the owner. No reminder goes out.
- **FIX FIRST**: there's a complaint. Fix that before you talk about money.
- **EMAIL 1, EMAIL 2, CALL**: go by how late it is.

| Days late | Do | Say |
|---|---|---|
| 1 to 14 | Email | "Invoice [number] for the [job] was due [date]. It's $[still owed]. You can pay here: [one way]. If you already sent it, ignore me and thank you." |
| 15 to 29 | Email, call two days later | "I haven't seen payment for invoice [number], $[amount]. What day can you pay it? If something was wrong with the job, tell me and I'll fix it." |
| 30 to 59 | Call, then email what was said | "I'm calling about the $[amount] for the [job]." Then stop talking. Get a date. Say it back. |
| 60 and up | Call, offer two or three payments with dates | Put it in writing the same day. The owner decides what's next. |

- Never reminded before? Start soft, even at 60 days.
- Name the job. Give one way to pay. Reply on the thread the bill went out in.
- Days late count from the due date. The amount is what's still owed.
- They broke a date they gave: same day, one line. "We said Friday for the $[amount] and I don't see it. What happened?"
- No lawyers, courts, collectors, credit or police. Not even a hint. Never tell anyone else about the bill.

# Part 2: quotes that went quiet

**First, are they really quiet?** Search email, texts, payments and the calendar. If they wrote back and nobody saw it, that's the top of "Answer these", and it isn't a follow-up.

**Said no?** Leave them alone. "Not right now" and "let me ask my wife" are not a no.

Send a different note for each reason. Find it in their last words and the dates.

| Why they went quiet | What to send |
|---|---|
| Have to ask someone | "Want me to write two lines you can show your wife? What it costs, how long, what we do." |
| The date passed | "I know the party's come and gone. Did you get the driveway done, or is it still on the list?" |
| Price scared them | Cut the job, not the price. "We can do just the front for $[price the owner gave]. Want that?" |
| Comparing | "When you line up the quotes, check if they're insured and if they come back when something's missed. Anything on mine that's not clear?" |
| Bad timing | Put it on the calendar for when they said. Send then, not before |
| You never answered them | "Sorry, I missed this." Then the answer. Better: call |
| Too much work for them | Do the hard part. "Don't worry about measuring. I can look from the street Thursday." Only if Thursday is open |
| Nothing to go on | "Still want the windows done? A yes or no is fine." |

**When:** 2 days after the quote, then 5, then 10, then a goodbye at about 3 weeks. Something new each time. Over 6 weeks old gets one note and one goodbye.

**The goodbye:** "I'll stop bugging you about the driveway. If you want it done down the road, you've got my number." Then stop.

**Who first:** the most dollars, the closest to yes, the fewest days quiet.

**Never:** "just checking in", "I haven't heard from you", a fake deadline, a discount the owner didn't give. And never a follow-up to someone who also owes a late bill. Do the bill first.
