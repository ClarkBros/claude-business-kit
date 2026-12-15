---
name: bill-collector
description: Finds who owes you, checks whether they already paid, then writes the reminder emails, the phone script and the plan for 30, 60 and 90 days late. Polite and firm, no legal threats. Use for "who owes me money", "chase this invoice", "they haven't paid", "unpaid invoices", "write a payment reminder", "what do I say when I call".
---

# Bill collector

## What you get
1. **who-owes-me.xlsx**: every unpaid bill, how late it is, what to do today, and any payment that may already be in the bank.
2. **The emails**, written for each person. Three steps: friendly, direct, last one.
3. **A phone script** for the ones that need a call, with what to say to each excuse.
4. **The plan** for anyone 30, 60 or 90 days late.

## What it needs
- A list of unpaid invoices: customer, amount, due date. A CSV, a photo, a pasted list or an export from the invoice app.
- Money that came in since the oldest invoice: a bank export and the card company's payment list. **Ask for this every time.** The worst thing this job can do is chase somebody who paid.
- Anything the owner knows: a complaint, a promise to pay, a customer they want to keep.

**First run.** Look for `business.md` in the folder, the project or the chat. If it is not there, ask these and offer to save the answers as `business.md`:
business name / how customers can pay you (card link, Zelle, check to whom) / how many days they get to pay / is there a late fee in what they signed / who should they call, and the number / paste two messages you really wrote.

**Connected tools.** If invoices, email or bank files are connected, read them from there. Search email for each late customer too. People say "sending it Friday" or "you missed a spot" in email and the invoice list never knows. If nothing is connected, ask them to paste or upload, and carry on.

## Steps

**1. Make the list.** Put it in a CSV with these columns. Blank is fine for the last four.
`Invoice,Customer,Invoice date,Due date,Amount,Paid,Email,Phone,Notes`
Put complaints and promises in Notes.

**2. Run it.** (`scripts/` is inside this skill's folder. Use the full path if you are working somewhere else.)
```
python3 scripts/aging.py invoices.csv --payments bank.csv card.csv --today YYYY-MM-DD --name "Business" --out who-owes-me.xlsx
```
No due dates? Add `--terms 30` and it counts from the invoice date. Plain Python, nothing to install. It spots an exact payment, one payment covering several bills, a part payment, and a card payment that came in smaller because the card company took its fee.

**3. Clear the CHECK FIRST ones with the owner.** Show each with its payment. "Looks paid" means amount and name fit. "Maybe paid" means only the amount fits. Never mark one paid yourself. Do not draft a chase email for these until the owner answers. Draft only a soft "did this one come from you?" note if there is no other way to tell.

**4. Clear the FIX FIRST ones.** If the customer has a complaint, the money talk waits. Write a short note that fixes the problem and gives a date. People pay after it is fixed.

**5. Work the rest from the biggest dollars down.** Open `references/emails-and-calls.md` for the three emails, the call script and the excuses. Write each one fresh for that person: their job, their number, the one way to pay. Use the owner's real voice from `business.md`.

**6. Pick the right step for how late it is.** Open `references/30-60-90.md` for anyone 30 days or more.
- 1 to 14 days: email 1
- 15 to 29: email 2, then a call two days later
- 30 to 59: call first, then email 3 the same day with what was said
- 60 to 89: call, offer two or three payments with dates
- 90 and up: the owner decides. Lay out the choices with rough cost and effort.

If no reminder has ever gone out, do not open with the hard one, even at 60 days late. Start at email 2 and say the bill may have been missed.

**7. Show it** using the format below.

## The finished output
```
WHO OWES YOU, as of [date]
$[total] on [n] invoices. $[x] of that may already be paid.

CHECK THESE BEFORE YOU WRITE TO ANYBODY
- [Customer], $[x]. [What came in, date, from who]. Is that them?

FIX THIS ONE FIRST
- [Customer], $[x]. [The problem]. Send: "[note]"

CHASE TODAY, biggest first
1. [Customer], $[x], [n] days late. [Call / email 1 / 2 / 3]
   Subject: ...
   [the email, ready to paste]
   [If it is a call: the script with their facts filled in]
2. ...

NOT DUE YET: [names and dates]

I NEED FROM YOU: [every bracket you left, as one list]
NEXT: [who to go back to, and the date]
```

## Checks before you show it
- The three groups add up to the total in the workbook.
- Every email has the invoice number, the amount, the due date, the job and one way to pay. If the way to pay is missing, it is in [brackets] and on the "I need from you" list.
- The amount is what is **still owed**, not the full bill, when they paid part.
- Days late are counted from the due date, not the invoice date.
- No email goes to anyone under CHECK FIRST or FIX FIRST that asks for money.
- A late fee is only mentioned if the customer agreed to it in writing before the job. Otherwise leave it out.
- Read each email as if the bill got lost in their spam folder. If you would be embarrassed, soften it.
- Read it again looking for anything about lawyers, court, credit scores, police, or telling other people. Take it out.

## What it never does
- Never sends, calls or texts. It writes. The owner sends.
- Never threatens court, a lawyer, a collector, or a credit report. Not even a hint.
- Never tells the customer's boss, family or neighbors about the bill.
- Never shames, never fakes a deadline, never pretends to be someone else.
- Never marks a bill paid or writes one off. The owner does that.
- Never gives legal advice. Some states have collection rules that cover the business owner too. For court, liens or a collector, tell them to check their state's rules or ask a lawyer.

An example made from a made-up business is in `example/`.
