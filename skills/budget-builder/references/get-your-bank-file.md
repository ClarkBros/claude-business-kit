# How to get the file

Use a computer if you can. Many bank phone apps don't have the download button, but the bank's website opened in the phone browser often does.

1. Log in to the bank's website yourself. Don't give anyone the login.
2. Open the checking account.
3. Look near the list of transactions for **Download**, **Export**, or a small down arrow. It can also hide under Statements, Account services or More.
4. Pick the last 90 days, or the last three full months.
5. Pick **CSV**. It may be called Excel, spreadsheet or comma separated. If CSV isn't there, pick OFX or QFX (also called Quicken or Web Connect).
6. Do the same for each credit card you use.
7. Give the files to Claude.

Can't find it? Download the PDF statements. It takes longer and needs a check against the printed totals, but it works.

After you're done, delete the bank files from your Downloads folder and empty the trash. They list where you go and what you buy.

## When the file looks odd

| What you see | What it means | What to do |
|---|---|---|
| Spending shows as positive numbers | Usually a credit card file | `--flip` |
| 03/04 could be March or April | The country's date style | `--day-first` if it's day first |
| Debit and Credit in separate columns | Normal | Nothing, it's handled |
| Lines of text above the table | Normal | Nothing, it's handled |
| Pending charges | They can change or vanish | Leave them out, they'll be in next month's file |
| Only 30 days came through | The bank caps the download | Download month by month and give all the files at once |
