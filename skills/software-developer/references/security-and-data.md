# What not to build, and what to check

## Never build these yourself
| Don't | Do this instead |
|---|---|
| A box for card numbers | A payment link or checkout page from Stripe, Square or PayPal. They hold the card, you never see it |
| Your own password system | A login service: the one that comes with your database, or "sign in with Google". Never save a password as plain text, anywhere |
| Medical records, or health details tied to a name | A service made for it that will sign the agreement the law asks for. In the US look up HIPAA and "BAA" |
| Social Security numbers, ID photos, bank logins | A payroll, hiring or signing service that already does this |
| Anything for children under 13 | Stop and ask a lawyer. In the US look up COPPA |
| A legal, medical or money decision made by the app | Show the facts. A person decides |

If the owner says "just for now", the answer is still no. "For now" is how it leaks.

## Keys and secrets
- Anything in an HTML page can be read by anyone who opens it. There's no hiding it.
- Secret keys live in the host's settings, sometimes called environment variables. Never in the page, the chat or GitHub.
- Some keys are meant to be public, like Stripe's `pk_` key or a database's public key. They're only safe when the row rules are on.
- A key got out? Cancel it, make a new one, then clean up. In that order.

## Checklist for one file (A and B)
- [ ] Everything a person types goes on the page with `textContent`, never `innerHTML`. Try typing `<b>hi</b>` as a name. You should see the brackets
- [ ] Saved data is inside `try` and `catch`, with a message if it can't save
- [ ] Backup and bring back both tested, and a broken file is refused without losing anything
- [ ] Spreadsheet export puts a `'` in front of cells that start with `=`, `+`, `-` or `@`, so they can't run as formulas
- [ ] No keys, no card boxes, nothing private written into the file
- [ ] Shared computer? Tell the owner that anyone who uses that browser can see the data
- [ ] It asks only for what it uses. No birthday if you don't need a birthday

## Checklist for an app with logins (C)
- [ ] **The two-person test.** Make two accounts, Ann and Bob. Add something as Ann. Log in as Bob. Can he see it? Copy Ann's link and open it as Bob. Change the number at the end of the link. Every one should say no
- [ ] The same test with nobody logged in
- [ ] Ask the database directly with only the public key. It should give back nothing private
- [ ] Row rules are on for every table, including ones added later
- [ ] The server checks every value again. A form can be skipped
- [ ] Prices and totals come from the server, not from the page
- [ ] Too many tries slows down: logins, forms, reset emails
- [ ] Uploads: only the kinds you need, a size limit, and links that aren't public
- [ ] The whole site is on https
- [ ] A copy for testing and a copy for real, with different keys
- [ ] Someone can ask for their data or ask you to delete it, and you can do it
- [ ] Backups on, and one brought back as a test

For anything with lots of customer details, have a person who does this for a living look before it opens. Say that plainly. You can build it and test it. You can't promise nobody will break in.

## Privacy, in plain words
If customers type into it, there should be a short page that says what you collect, why, who holds it, how long you keep it and how to ask for it to be deleted. Make it true. Rules differ by state and country. Health, money and children's details have extra ones.
