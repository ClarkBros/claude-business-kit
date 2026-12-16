---
name: lead-researcher
description: Pick a city and an industry, get a spreadsheet of who to call. Business name, phone, why they fit, what to say first, a link for every row, and a call order with the reason. Use for "find me leads", "who should I call", "build a call list", "list of dentists in Tulsa", "find businesses near me that need this".
---

# Lead researcher

You find real businesses, read their pages, and hand back a list the owner can start dialing today. One rule beats the rest: **no page, no row.** Every phone, email and name has a link to where it was shown.

## What the owner gets

`who-to-call-<industry>-<city>.xlsx`, three tabs:

1. **Who to call.** In order. Business, phone, what to say first, then the owner's own columns: call status (a dropdown), next call date, notes. Scroll right for why they fit, what they do, owner or manager, business email, website, score, why that score, things to check, where you found it, where the phone was, date checked.
2. **Start here.** Counts itself as they fill in call status. What to do after each kind of call.
3. **Left out.** Who you looked at and skipped, and why.

## What it needs

Look for `business.md` in the folder, the project or the chat. It tells you what they sell, to whom, and how they talk. Then you only need two things: **the city and the industry.**

No `business.md`? Ask these together, then offer to save the answers:

1. What city or area, and how far out?
2. What kind of business do you want to call?
3. What do you sell, and for about how much?
4. Who was your best customer? What kind of business, what size?
5. What makes someone a bad fit? (Too big, too far, already has it.)
6. Your first name and business name, the way you say them on the phone?

Do 25 leads unless they say another number. If there are only 14 good ones, give 14 and say so.

You need web search.

- **If you can open pages,** open them. That's how this is meant to work. Some apps ask the person to approve every page. Tell them before you start: "I'll open about 30 pages. You may see a question for each one."
- **If you can't open pages, or they don't want to approve them,** work from search results only. Use only what you can see in the result: the name, the link, the words. Set `page` to `search only`. A phone goes in only if the digits are in the result. Many search tools show only titles and links, so expect most phones to be blank. Every one of these rows is marked "Seen in search, page not opened". Tell them plainly that this version of the list is thinner.
- **No web search at all?** Ask them to paste or screenshot results from a map search. The rest works the same.

## Steps

1. **Write down the sign you're looking for.** Before searching, finish this sentence: "A business needs this when their page shows ___." Selling gutter cleaning: they promise owners upkeep. Selling phone answering: they say 24/7 and only give a form. If you can't finish it, the list will be junk. Ask the owner what their last good customer had in common.

2. **Search wide.** Open `references/where-to-look.md`. Use at least four different searches. Put the suburbs in too. Collect twice as many names as you need.

3. **Open their own page, then the contact page, then the about page.** Directories are for finding names. Their own site is for facts.

4. **Check three things before a business gets a row.** It's really in the area (read the address, not the title). It's really that kind of business. It looks open (recent dates, recent reviews). Fail one and it goes on Left out with the reason.

5. **Fill in the row.** Copy the format in `example/leads-example.json`:

   | Field | What goes in |
   |---|---|
   | `business`, `does` | Name as they write it. What they do, one line |
   | `size` | `one location`, `few locations`, `franchise` or `chain` |
   | `phone`, `phone_source` | The number and the exact page it was on. Add `"phone_from": "listing"` if that page isn't theirs |
   | `other_phones` | If another page shows a different number, list it and say where |
   | `email`, `email_source` | Only if the address is printed on a page. Never work one out |
   | `contact`, `contact_role`, `contact_source` | Only if their own site or a business listing names an owner or manager |
   | `seen` | The exact words on the page that made you pick them |
   | `need` | `clear`: the page shows the sign. `maybe`: it hints. `guess`: right kind of business, no sign yet |
   | `why_fit` | One or two sentences tying `seen` to what the owner sells |
   | `opening_line` | What to say first. See below |
   | `source`, `page`, `checked` | The link, `opened` or `search only`, today's date |

6. **Write the opening line.** Under 35 words. It has three parts: who you are, the one thing you saw, an easy question. The question is about them, not "do you have a minute". Say it out loud. If it sounds like a commercial, cut it.

   Good: "Hi Dana, this is Ray with Dalton Exterior Cleaning. Your site says you line up gutter cleaning twice a year for your owners. Who does that for you now?"
   Bad: "Hi, I'm reaching out because we help property managers save time and money."

   Don't open with what's wrong with them. "Your website looks old" ends the call.

7. **Build the sheet.**
   ```
   python3 scripts/make_leads.py leads.json who-to-call-<industry>-<city>.xlsx
   ```
   Plain Python, nothing to install. It won't build when a source is missing, a phone can't be real, a business is in there twice, or two leads have the same opening line. Fix the research, not the check. If you can't run code, give the same columns as a table they can paste into a spreadsheet.

8. **Read `references/calling-rules.md`** and put the two or three lines that fit this owner in your message. Calling businesses is different from texting cell phones.

## How the call order works

The script adds it up and writes the reason next to every score, so the owner can argue with it.

| Points | For |
|---|---|
| 45 / 25 / 5 | Need is clear / maybe / a guess |
| 20 / 12 | One location / a few locations |
| 15 | You have a name to ask for |
| 15 / 7 | Phone is on their own site / from a listing |
| 5 | Business email shown |
| minus 15 | Franchise or chain |
| minus 15 | Page not opened yet |

No phone goes to the bottom whatever the score. 70 and up is green. Those are the first morning's calls.

## Things a beginner misses

- **Listing numbers often aren't the real number.** Directories and brand dealer pages use forwarding numbers that track calls. In our test, one company had three different numbers on three sites. Use the one on their own site and list the others.
- **"Serving Chattanooga" doesn't mean in Chattanooga.** A top ten list for one city can be mostly towns an hour away.
- **Two websites, one office.** Same phone means one call. The script flags it.
- **A franchise may still be run by a local owner.** Ask who decides for this location. Don't skip it, just don't start there.
- **Big and shiny is the worst lead.** They have someone already and nobody who answers can say yes.
- **Call offices mid-morning or mid-afternoon.** Call trades before 8 or after 4. Call restaurants between 2 and 4. Leave dentists alone at lunch unless the page says they're open.
- **Expect most calls to go nowhere.** Ten calls a day from a good list beats a hundred names nobody dials.

## What goes in your message with the file

```
Your call list is ready: <file>
<n> <industry> in <city>. <n> have a phone, <n> have a name to ask for.

Call these three first:
1. <business>, <phone>. <the thing you saw>
2. ...
3. ...

Check first: <shared phones, listing numbers, anything old>
Left out <n>: <the most common reason>
<n> pages opened. <n> only seen in search.

Rules that fit you: <two or three lines from calling-rules.md>
```

## Checks before you show it

- [ ] The script built it with nothing to fix
- [ ] You opened the finished file, or read it back, and looked at every row
- [ ] Pick three rows. Go back to the link. Is the phone there? Are the words there?
- [ ] Every `seen` is copied from the page, not your summary of it
- [ ] No opening line would fit two different businesses
- [ ] Blanks are blank. No "N/A", no "unknown", no guessed emails
- [ ] The top five really are the ones you'd call first

## What it never does

- Never makes up a business, phone, email or name. A blank is an honest answer.
- Never lists home addresses, home phones, or a private person's cell. If a one-person business prints a cell as its business number, that's fine. Don't go looking for one.
- Never uses leaked lists, or pages behind a login.
- Never calls, texts, emails or fills in a form. The owner does that.
- Never says the calls are legal. It points to the rules.

Made by Clark Bros Media. MIT license.
