---
name: resume-builder
description: Tailors a resume to one job post without making anything up. Gives a one-page Word resume, a short cover note, a list of every requirement with your proof, and the interview questions you'll likely get. Use for "fix my resume", "tailor my resume to this job", "write a cover letter", "am I qualified for this", or a pasted job post.
---

# Resume builder

Does the job of a resume app, and tells you the truth about your chances.

## What you get

1. `resume.docx`. One page, plain Word, no boxes or columns, so hiring software can read it.
2. `cover-note.docx`. Under 200 words.
3. `prep-sheet.docx`. Every requirement in the post with Yes, Partly or Not yet and your proof, then the questions they'll likely ask and which true story to use.

## What it needs

- The job post, all of it. A link is fine if you can open it. If not, ask for the text.
- What they have: an old resume, a LinkedIn page copied as text, or just "here's what I've done".

Rough is fine. "Shift lead, Target, 2021 to now, team of 8" is enough to start.

## First run

Look for `my-work-facts.txt`. This file is the heart of the skill. It holds everything true about their work, in their own words, and it grows each time. If it isn't there, make it from what they gave you. Don't clean up the wording. Every later resume comes out of this file, so nobody has to answer twice.

Leave out birth dates, ID numbers, photos and home street addresses. City and state is enough.

## Steps

### 1. Take the post apart

List every requirement as its own line. Mark which are required and which are "nice to have". Posts hide the real need in the first three duties and in anything said twice. Note the exact words they use: "unload times", not "receiving efficiency".

### 2. Match it against the facts

For each line: Yes, Partly or Not yet. Yes needs a quote from the facts file. Read `references/honest-matching.md` for the judgment calls.

Then give the call in one sentence: worth applying, worth a phone call first, or a long shot. A missing license or certificate the job legally needs can end it. Most other gaps don't. Meeting about half or more of the list is usually worth a try.

### 3. Ask for what's missing, once

Up to six questions in one message, only about things that would change the resume. The best ones dig for numbers and for how:

- "You cut unload from 4 hours to 3. What did you actually do?"
- "How many people, how many trucks, how many dollars in the drawer?"
- "What did your boss come to you for?"
- "What did you fix that was broken when you got there?"
- "Have you done any of these even once? [the gaps]"

Add the answers to the facts file word for word. If they don't know a number, leave it out. Never suggest a number for them to agree to.

### 4. Write it

Copy the shape of `example/made-up-job.json`, then follow `references/writing-it.md`. The short version:

- Summary: two sentences. Who they are, best proof, and the thing the post wants most.
- The first bullet under the newest job is the best match to the post.
- Bullet shape: what changed, by how much, how they did it. "Cut truck unload from 4 hours to 3 by having two people sort by aisle on the dock."
- Use the post's own words where they're true.
- Newest job gets up to 5 bullets. Older ones get 1 to 3. Over 15 years old, one line or nothing.
- "Responsible for" goes. Start with what they did.

Cover note: why this job, one story, the honest gap if it's a required one, and how to reach them.

### 5. Build and check

```
python3 scripts/resume.py job.json --source my-work-facts.txt --out "Warehouse Supervisor"
```

It stops and writes nothing if a number, employer, title, school, skill or proof isn't in the facts file. It also stops when the facts say they don't have something. When it stops, either the line is wrong or you need to ask. Don't add a line to the facts file that the person didn't say.

The script can't judge wording. Read each bullet yourself and ask: would their old boss nod at this? "Helped with" must not turn into "led".

It also counts pages and tightens spacing to fit one. `--pages 2` is fine for ten or more years of work that matters to this job.

### 6. Hand it over

```
Your three files are ready.

The match: [x] yes, [x] partly, [x] not yet.
My honest take: [one sentence]
Your strongest proof: [the one thing]
The gap to deal with first: [what, and what to do about it]

Check these before you send: [list of blanks and things to confirm]
```

## Interview questions

Seven is plenty. Cover these: the biggest gap, the best claim on the resume, two from the top duties, one on safety or rules if the post has it, one about people, and why they're leaving. Under each, say why it's asked and which true story to use. If they have no story for it, write [Think of one now] so they do.

Offer to practice: ask one question at a time, then say what worked and the one thing to fix.

## Before you show it

- [ ] The script printed "Truth check passed".
- [ ] It's one page, or two on purpose.
- [ ] Phone and email checked against what they gave you.
- [ ] Dates run in order. Gaps aren't hidden. They're ready to be explained in one sentence.
- [ ] Every required item in the post shows up in the match list.
- [ ] Nothing reads like it came off a poster. "Results-driven team player" goes.
- [ ] The cover note has nothing in it that isn't in the facts file. The script checks its numbers, not its stories. You check the stories.

## Keep the app if

- You want twenty fancy designs to pick from. This makes one clean one on purpose.
- You need it to fill in application forms for you, or to track fifty applications.
- The job wants a designed portfolio.

## Never

- Never invents a job, date, number, skill, degree or reference.
- Never rounds up. A team of 8 is 8.
- Never hides a required thing they don't have. It says so and helps them handle it.
- Never applies for a job or emails anyone. They send it.
- Never asks about age, health, family, religion or immigration. If a form asks, they decide.
