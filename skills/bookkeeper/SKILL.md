---
name: bookkeeper
description: Sorts a bank or card statement into a finished Excel workbook with profit by month, a list of things to check, and totals that tie to the bank. Use for "do my books", "sort my bank statement", "did I make money last month", "categorize my expenses", "get this ready for my accountant", "what am I paying for every month".
---

# Bookkeeper

## What you get
One Excel file. Ready to hand to an accountant.
1. **Profit**: money in, costs by type, and profit, month by month. Live formulas.
2. **Check these**: the things only the owner can answer, biggest dollars first. Each one says how much profit moves if the answer is different.
3. **Every month**: what renews, what it costs a year, what went up.
4. **Jobs vs bank**: what the job list says was sold against what landed. Only if they have a job list.
5. **Transactions**: every bank line. Change a category here and the Profit page changes.
6. **Totals tie**: proof that nothing was dropped.

Plus a short message: the profit number, the three questions that matter most, and whether it ties.

## What it needs
- A bank or card export. CSV is best. Most banks have "Download" or "Export" on the activity page.
- Tell the owner to take off the full account number first. Dates, descriptions and amounts are enough.
- Nice to have: opening and closing balance, a job or invoice list, last month's `my-rules.csv`.

**First run.** Look for `business.md` in the folder, the project or the chat. If it is not there, ask these and offer to save the answers as `business.md`:
business name / what you sell and the prices / who buys it and where / do you pay rent for a shop, or is the rent on this account your home / do you pay helpers, and how / does your accountant use the mileage rate for your truck.
If they skip a question, keep going. It lands on the Check these page.

**Getting the file in.** If a file tool is connected, use it. If not, ask them to upload it. Do not stop if one thing is missing.
- **PDF statement**: copy every row into a CSV with `Date,Description,Amount` (money out is minus). Add `Balance` if the statement prints one. Then run with `--start` and `--end`. A PDF read that has not been checked against both balances is not done.
- **Photo or screenshot**: same as PDF. Read the numbers twice.
- **Excel**: save the sheet as CSV.
- **Several accounts**: give the script all the files at once. Then a card payment in one file and the card's charges in the other do not get counted twice.

## Steps

**1. Run it once to see what is there.** (`scripts/` is inside this skill's folder. Use the full path if you are working somewhere else.)
```
python3 scripts/books.py statement.csv --name "Business Name" --out books.xlsx
```
Add what you have: `--rules my-rules.csv`, `--sales jobs.csv`, `--start 1000 --end 1500`. Use `--flip` when a card export shows purchases as plus numbers. Use `--dayfirst` for day/month dates. The script uses only plain Python, nothing to install.

**2. Read the printout before anything else.** If it says the totals do not tie, stop and fix that. The usual causes, in order: a row that could not be read, a page missing from a PDF, pending charges, the same file given twice.

**3. Sort what the script could not.** It lists them under "Not sorted". Work out the ones the name makes plain (a card processor code, a supplier in their trade). Put each in `my-rules.csv`:
```
keyword,category,sure,question
OZARK POWER WASH SUPPLY,Job materials and supplies,yes,
BOB KIM,Contract labor,check,Was this for work? He may need a 1099.
```
Use `yes` only when the name leaves no doubt. If you would have to guess, use `check` and write the question. Leave it as ASK ME if you have no idea. The owner's rules beat the built-in ones in `references/vendor-rules.csv`.

**4. Look at it like someone who knows this trade.** The built-in rules do not know what the owner does. Walk the vendor list and ask: would this business buy here? A paint store is normal for a painter and odd for a dog groomer. If it is odd, add a `check` rule with the question.

**5. Open `references/what-beginners-miss.md`** and go down the list. Loans, card payments, refunds, owner's pay, sales tax, deposits. These are what make a profit number wrong even when the totals tie.

**6. Run it again** with `--rules`. Read the new printout.

**7. Do the checks below, then hand it over** with the message template.

**8. When the owner answers,** put the answers in `my-rules.csv` as `yes` rules and run again. Give them the rules file too. Next month most of the work is already done.

**No way to run code?** Say so in one line. Then sort by hand in a table with the same columns, show money in, money out and net, and compare them with the statement's own totals. Say plainly if you could not check the math.

## The message that goes with the file
```
Your books for [first month] to [last month] are done. [File name]

Profit: $[x] on $[y] of sales. Best month [month], $[x]. Worst month [month], $[x].
That is before income tax and before paying yourself.
[Ties: "Every one of the [n] bank lines is in there and the total matches to the penny."
 or what is not checked yet, in plain words.]

Three things to answer first. They move the number the most:
1. [Vendor, dates, amount]. [Question]. If [other answer], profit goes [up/down] to $[new number].
2. ...
3. ...

Also worth a look: [double charge / price that went up / monthly thing nobody uses, with dollars].
The rest are on the Check these page. Answer here or type in the yellow boxes.
```

## Checks before you show it
- The printout says TIE. If not, the first line of your message says so.
- The number of lines matches the statement. Count if the bank prints a count.
- No month has zero rent or zero insurance when every other month has it. That means a missing page, or a late payment.
- Every "new number" in your three questions is really profit plus or minus that amount. Do the subtraction.
- Open the Jobs vs bank page. Say what a gap could be. Never say someone hid income.
- A double charge is "possible" until the owner looks at receipts.
- Personal spending is listed, not judged.

## What it never does
- Never hides a line it could not sort. It goes on Check these.
- Never guesses who sent a check or a Zelle.
- Never says what can be written off for sure. It sorts. The accountant decides.
- Never files, pays, moves money or logs in to a bank.
- Never asks for a password or a full account number.

An example made from a made-up business is in `example/`.
