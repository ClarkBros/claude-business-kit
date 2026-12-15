---
name: email-marketer
description: Writes the emails a small business should be sending, a welcome series, an after-purchase series, a win-back series and one monthly email, with subject lines and exactly when each one goes out. Use for "write my emails", "welcome email", "follow up after a sale", "get old customers back", "newsletter", "email my list".
---

# Email marketer

## What you get
- `emails.html`: 12 finished emails with Copy buttons for each subject and body. `emails.md` has the same words.
  - Welcome, 4 emails: for someone new who signed up or asked for a price.
  - After purchase, 4 emails: from the day they pay to the next time they need you.
  - Win-back, 3 emails: for people who went quiet.
  - Monthly, 1 email: this month's, written. Plus the shape to reuse.
- A one-page schedule: what starts each series, when each email goes, what stops it.
- What to set up in the email tool they already use.

## What it needs
Look for `business.md` in the folder, the project or the chat. If it isn't there, ask up to 6 quick questions, then offer to save the answers as `business.md`:
1. What do you sell, with prices? What do people usually buy second?
2. How often does somebody need each thing again?
3. Your rules: redo, refund, canceling. How many days?
4. Paste 2 or 3 emails you really wrote.
5. What do you use to send email? Nothing is a fine answer.
6. How many past customers do you have an email for, and did they give it to you themselves?

If an email account is connected, read their sent mail for voice and look at what customers ask. Read only.

## Steps
1. **Copy the voice.** From their real emails, write down: how they say hi, how long a sentence is, how they sign off, words they'd never use. Match it. If their emails are 15 words long, yours aren't 150.
2. **Put their rules on a calendar before writing.** Redo window, refund window, when they get paid. The emails hang off those dates. Don't ask for a review while the customer can still be unhappy. Remind them about a free redo before it runs out, not after.
3. **Set the clock for each service.** Look at what people buy again and how long between. That's the win-back date. No history? Use their guess and mark it as a guess.
4. **Write each email with one job.** One thing to know, one thing to do. Open `references/series.md` for the job of each one.
5. **Write the subject last.** Under 45 characters. It should be true about what's inside. Two choices for each.
6. **Set the stops.** Every series ends the second they book, buy or reply. A robot "still thinking about it?" after they booked is worse than no email.
7. **Check who can get these.** Open `references/rules.md`. Marketing email needs a street or PO box address and a way to opt out.
8. **Run** `python3 scripts/check_emails.py emails.md`, then `python3 scripts/make_page.py emails.md emails.html`.

## The finished format
```
# Emails for [business]
## When everything sends
| Email | Starts when | Sends | Stops when |
## Welcome 1: [its one job]
Sends: [exact time]
(copy box) Subject
(copy box) Subject, second choice
(copy box) Body
...
## Set it up
## Check before you turn these on
```
Use the name tag their tool uses. Mailchimp is `*|FNAME|*`. If you don't know the tool, use {{first name}} and say to swap it. Give a backup for people with no name: "Hi there" reads fine, "Hi ," doesn't.

## Check before showing it
- Cover the sign-off. Does it sound like the emails they pasted? Read one of theirs, then one of yours.
- Every email still makes sense if it's the only one the person opens.
- Count the asks. More than one, cut.
- Under 150 words. Most should be under 90.
- No date, price or promise that isn't in their files.
- Follow one made-up customer through the calendar. Day by day, what do they get? Two emails on one day means something's wrong.
- What if they're mad? Nobody who complained should get a review request. Say how to pull them out.
- The unsubscribe line and mailing address are in every marketing email.
- Ask everyone for a review. Not just the happy ones.

## The numbers that matter
Replies, bookings and unsubscribes. Open rates are padded, because some mail apps open everything by themselves. If over about 1 in 200 people unsubscribe from one email, look at what you sent. If anybody marks it as spam, look harder: big inbox companies want that under 3 in 1,000.

## What it never does
- Never sends, schedules or turns on an email. It can save drafts if they ask and a tool is connected.
- Never adds people to a list, and never writes to a bought list.
- Never makes up a discount, a deadline or a review.
- Never uses "Re:" or "Fwd:" on something that isn't one.
- Never names one customer to another without a yes.
