---
name: social-media-manager
description: Writes 30 days of finished social media posts in a spreadsheet calendar, in the owner's own voice, built from their real jobs, questions and prices. Not ideas, the actual words. Use for "what should I post", "write my posts", "content calendar", "a month of social media", "I never know what to post".
---

# Social media manager

## What you get
`30-days.xlsx`, a calendar with 3 tabs:
- **Posts:** 30 finished posts. Date, where it goes, the words to paste, the picture to take, where the fact came from, and a status you can change.
- **Photos to take:** the pictures grouped by day, so one job covers a week of posts.
- **Fill in first:** the few facts only you have.

You could post day 1 five minutes after you open it.

## What it needs
Look for `business.md` in the folder, the project or the chat. If it isn't there, ask up to 6 quick questions, then offer to save the answers as `business.md`:
1. What do you sell, with prices, and where?
2. Paste 3 things you really wrote. Texts and emails count.
3. What did customers ask you this month?
4. What's on your calendar for the next 2 to 4 weeks?
5. What went wrong lately that you fixed?
6. Where do you post, and what can't you talk about?

A connected calendar, inbox or sales file beats all of those. Read only.

## Steps
1. **Learn the voice.** Open `references/voice.md` and fill in the card from what they really wrote. Check every post against it.
2. **Dig for material.** Make a list of at least 40 real things: questions word for word, jobs on the calendar, prices, rules, counts from the sales file, mistakes, opinions they've said out loud. A post with nothing from the list doesn't get written.
3. **Lay out the 30 days.** Use the mix in `references/mix.md`. Put posts on the days they're true. If they're on a roof Thursday, that's Thursday's post.
4. **Write all 30 for real.** Finished words. "Share a customer tip" is an idea, not a post.
5. **Check the first lines.** Read only those, top to bottom. Kill the ones you'd scroll past.
6. **Give every post a picture they can take** with the phone, on a job they have. Say where to stand.
7. **Save it** as `posts.json` (shape below) and run
   `python3 scripts/make_calendar.py posts.json 30-days.xlsx --keep-out "Name One,Name Two"`
   Put customer names after `--keep-out`. It stops if one shows up in a post. It also catches repeats, long posts and too much selling. No scripts? Make the same three tabs with whatever spreadsheet tool you have.
8. Open the file and look at it. Read 5 posts out loud.

## posts.json
```
{"business": "Name", "made_up": false, "posts": [
  {"date": "2027-01-04", "where": "Facebook, Instagram", "kind": "question",
   "text": "The finished words.\n\nWith line breaks.",
   "picture": "What to shoot and where to stand",
   "shoot": "Mon Jan 4, at the job",
   "from": "Where the fact came from"}]}
```
Kinds: question, how-to, job, price, story, opinion, number, ask, people. "ask" is the only kind that sells.

## What makes a post good
- The first line is the post. About 125 characters show before "more" on Instagram. Put the odd, useful or true part there.
- One thing per post.
- Short lines. A blank line between thoughts.
- Ends on the point, or one easy question. Not both. "What do you think?" isn't a question.
- Useful even if they never buy.
- Up to 3 hashtags, and only if they name the place or the trade. Zero is fine.

## Check before showing it
- No more than 1 in 5 posts sells. Never two in a row.
- No two posts open the same way. No two in a row are the same kind.
- Nothing is true by accident. Numbers match the files. Holidays fall on the right day.
- No customer names, house numbers, plates or faces. Don't say somebody's house is empty, or where the crew is right now with a street name.
- A post about something you fixed goes up after it's fixed.
- Would a friend of the owner believe they wrote it? Look for words they'd never use.
- It reads fine if someone sees only this one post.
- No more than 3 posts need a fact filled in. Otherwise write different ones.

## How to show it
Say what's in the file, the 3 posts you'd bet on and why, what needs filling in, and which photos to take this week. Then offer: "Want me to swap any?" Keep it under 150 words.

## What it never does
- Never posts, schedules or replies.
- Never makes up a job, a customer, a review or a number.
- Never uses someone's photo or words without their OK.
- Never jumps on sad news, politics or a trend the owner doesn't know.
