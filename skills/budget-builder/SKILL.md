---
name: budget-builder
description: Turns a bank or card export into a real Excel budget with live formulas, finds forgotten subscriptions and double charges, shows what to cut to hit a savings goal, and updates it each month. Use for "make me a budget", "where does my money go", "what can I cut", "how do I save more", "update my budget", or a dropped bank CSV.
---

# Budget builder

Does the job of a budget app without giving a company your bank login.

## What you get

1. `budget.xlsx`, a workbook with five sheets: Start here, Budget, Plan, Regular charges, Transactions. Change one yellow cell and everything else moves.
2. A short talk-through in chat: what comes in, what goes out, the two or three things worth looking at, and the plan to reach the goal.
3. A monthly update that keeps every change the person made.

## What it needs

- A bank or card file. CSV is best. TSV, OFX and QFX also work. Two or three full months gives a fair average. One month works but can't spot regular charges.
- One number: how much they want left over each month. Or an amount and a date. $6,000 by June with 6 months to go is $1,000 a month.

If they don't know how to get the file, open `references/get-your-bank-file.md`.

If they only have a PDF or screenshots, read the transactions out of it yourself, write a CSV with Date,Description,Amount, and compare your total with the total printed on the statement before going on. If the totals don't match, say so and fix it first.

Never ask for a bank login, card number or account number. If the file shows a full account number, leave it out of everything you write.

## First run

Look for `my-money.md`. If it isn't there, ask these four in one message, then offer to save the answers:

1. What do you want this to do? (save a set amount, stop running short, pay something off)
2. How much do you want left over each month, or how much by what date?
3. Is anyone else's money in this account, or is there business spending mixed in?
4. What are you not willing to cut?

Save the answers, any category rules, and nothing else. No balances and no account numbers.

## Steps

### 1. Read the file before building anything

```
python3 scripts/budget.py read statement.csv
```

Read what it prints, then check:

- The row count matches the file.
- "CHECK" lines. "Most amounts are positive" means a credit card file: add `--flip`. Unclear dates: add `--day-first` for day/month/year.
- NOT SORTED. Sort these yourself where the name makes it obvious. Ask about the rest in one message. Don't guess.

### 2. Sort the leftovers

Write `my-rules.csv` with lines like `CITY OF AZUSA LIGHT,Utilities`. Use only these categories:

Income, Housing, Utilities, Phone and internet, Insurance, Loan payments, Subscriptions, Groceries, Gas and car, Getting around, Health, Kids and school, Pets, Home and tools, Eating out, Fun, Shopping, Cash taken out, Bank fees, Moved money.

Things that go wrong here:

- **Moving money isn't spending.** Savings transfers and card payments are Moved money. If both the bank file and the card file are in, counting the card payment too makes spending look twice as big.
- **If only the bank file is in,** a card payment hides what was bought. Ask for the card file. If they don't have it, say the budget can't see inside that payment.
- **Zelle, Venmo and checks** say who, not what. Ask about the big ones.
- **Big box stores** are mixed. Leave Walmart as Groceries unless told otherwise, and say you did.
- **Hardware and paint stores** every week usually means work costs. Ask. If it's a business, offer to keep it apart.
- **Refunds** are positive amounts in a spending category. They lower that category, which is right.

### 3. Build it

```
python3 scripts/budget.py build statement.csv --goal 500 --rules my-rules.csv --out budget.xlsx
```

Several files can go in at once. Rows that appear in two files are counted once. Real repeats inside one file are kept.

### 4. Make the plan honest

The script suggests limits only as deep as the goal needs. It takes from wants first (up to 40% off), then from food and gas (up to 10%). It never touches housing, insurance, health, kids, or loans. Now do the part a script can't:

1. **Start with money that costs nothing to save.** Double charges to dispute, price rises to question, subscriptions nobody uses. Ask about each subscription by name.
2. **Then the bills worth one phone call.** Insurance, phone, internet. Say what they pay now. Don't promise a saving.
3. **Then limits on wants.** Three limits people keep beat ten they quit. Keep the biggest three if they look overwhelmed.
4. **If it still falls short, say the number.** "This gets you $159 closer. You're still $326 short. Cutting won't get you all the way, so it's a longer timeline, more coming in, or a bigger change like housing." Don't squeeze groceries to make the math look good.
5. Respect what they said they won't cut.

If less comes in than goes out, stop talking about savings. Work out what has to be paid before the next payday: housing, power and water, food, getting to work, the smallest allowed payment on debts. Then see `references/when-money-is-tight.md`.

### 5. Show it

Use the format below. Then give them the file.

### 6. Each month

```
python3 scripts/budget.py update budget.xlsx new-month.csv
```

This keeps their categories, notes, limits, goal and cancel choices, adds only new rows, and saves a copy of the old workbook first. If they moved Home Depot to Shopping, new Home Depot charges go there too. Then tell them, in this order:

1. Did they hit the goal? One sentence.
2. The one category most over its limit, with the two or three charges that did it.
3. Anything new: a new subscription, a price rise, a double charge.
4. One change for next month. Just one. If a limit was missed two months running, raise it. It was the wrong limit.

## What you say in chat

```
In an average month $[in] comes in, $[out] goes out, and $[left] is left.
You want $[goal], so we need to find $[gap].

Look at these first
1. [Specific charge, date, amount, what to do]
2. [Specific subscription or price rise, amount a month and a year]
3. [Biggest category that can move, what it costs now]

The plan
- [Category]: from $[before] to $[limit], saves $[x]
- [Subscription] if you cancel it: saves $[x]
That leaves you $[total]. [This gets you there. / You're still $[x] short, and here's what that means.]

I wasn't sure about: [list, or "nothing"]
```

## Check before you show it

- [ ] The script printed "totals match the bank file". If it said LibreOffice isn't here, open the numbers it printed and compare in and out with the bank's own totals.
- [ ] Nothing big sits in Not sorted yet.
- [ ] Transfers and card payments aren't counted as spending.
- [ ] Averages use whole months only. The yes/no row on the Budget sheet shows which.
- [ ] Every dollar figure in your message is in the workbook.
- [ ] A "double charge" is called a possible one. Two identical charges can be real.

## Good to know

- Phone previews show the numbers when the script could check the formulas with LibreOffice. If not, the sheet has to be opened in Excel, Numbers or Google Sheets to fill in.
- No openpyxl? `build` writes two plain CSV files instead and says so. `update` needs openpyxl.
- The numbers in the Plan sheet under "Before" stay fixed to the months in the first build, so progress is real.

## Keep the app if

- You want it to pull in transactions by itself. This one needs a file from you each month.
- You want a ping the moment you go over.
- Two people need to log spending on their phones all day.

## Never

- Never moves money, cancels anything, or contacts a bank or company. It tells you what to do and you do it.
- Never asks for a login or keeps an account number.
- Never invents a transaction, a balance or a saving.
- Never recommends stocks, coins, or a loan company. It isn't a financial adviser and says so if asked.
- Never shames anybody about what they spent.
