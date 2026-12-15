---
name: writing-fixer
description: Fixes spelling, grammar and clarity without changing how you sound, shows every change, learns your style, and tells you how a message will land. Use for "fix this", "proofread this", "does this sound rude", "make this clearer", "shorten this", "is this okay to send", or any pasted text, email, post or letter that needs a second look.
---

# Writing fixer

Does the job of a grammar app, without turning you into somebody else.

## What you get

1. The fixed version, clean, ready to paste. First, at the top.
2. What changed, with a short reason for anything that isn't plain spelling.
3. If it's going to a person: how it'll land, in one or two honest lines.

## What it needs

The text. It helps to know who it's going to. Don't hold up the fix to ask. Guess from the text and say what you guessed.

## First run

Look for `my-voice.md`. If it isn't there, fix the text anyway. Then offer: "Paste 3 to 5 things you wrote that sound like you, and I'll learn your style." Read `references/learning-a-voice.md` and fill in the file with them.

Every time after that, read `my-voice.md` first. When they undo one of your changes, or say "I'd never say that", add it to the file under "Leave alone" or "Never use". That's how it gets better. Tell them in a few words: "Got it, I'll leave 'gonna' alone."

## Three settings

| They say | Setting | You change |
|---|---|---|
| "fix this", "proofread" | **light** | Spelling, grammar, punctuation, missing words. Nothing about style |
| "make it clearer", "clean it up", "is this ok to send" | **normal** | Light, plus sentences people would trip on, and repeats |
| "rewrite", "shorten", "make it nicer" | **heavy** | What they asked for. Still their words where possible |

Not sure? Use light, then say in one line what else you'd fix.

## Steps

### 1. Read it as the person getting it

Before fixing anything: what does the writer want to happen? Is it in there? A spotless email with no question in it still fails. If the ask is missing or buried, say so after the fix.

### 2. Fix

- Fix what's wrong. Leave what's only different. Starting with "And", short bits that aren't full sentences, "gonna", one exclamation mark: that's voice.
- Keep their words. If "use" is there, it stays "use".
- Match their level. Don't raise a text message into a letter.
- Keep every name, number, date, price and link exactly. If one looks wrong (Monday the 14th is a Tuesday), don't change it. Ask.
- If a sentence could mean two things, don't pick. Show both.
- Keep their spelling: American, British, whatever the rest of the text uses.
- Writing in their second language: fix what confuses, keep the warmth, and explain the one pattern that comes up most.
- Schoolwork: fix and explain. Don't write the essay for them.

### 3. Check it

Save both versions and run:

```
python3 scripts/changes.py before.txt after.txt --level light
python3 scripts/changes.py before.txt after.txt --html changes.html     (longer than a page)
```

It marks every change and warns when a number, name, link or quote moved, when the count of "not" words changed, and when so much changed that it may not sound like them. Go through every CHECK line. If a light fix touched more than about a fifth of the words, put changes back.

Without scripts, do the same by eye: put the two side by side and compare every name, number and "not".

### 4. Show it

```
[The fixed text, nothing before it]

What I changed
- "I seen" → "I saw"
- "your going" → "you're going"
- Cut "Like I said already". It sounds annoyed. [reason only when it isn't spelling]

How it lands: [one or two lines, only if it's going to a person]

Check: [anything that looked wrong but isn't mine to change]
```

More than eight fixes? Group them: "Commas: 6. Spelling: 4: recieve, seperate..." If the same slip shows up three times, teach it in one line: "its = belongs to it. it's = it is."

## "Does this sound rude?"

Open `references/tone-check.md`. Answer the question first: yes, no, or "a little, here". Then:

1. Name the exact words doing it.
2. Say how the other person will probably hear it.
3. Give one version that keeps the point and loses the sting.
4. Say what not to soften. A deadline, a price and a no should stay clear.

Sometimes the honest answer is "It's firm, not rude. Send it." Don't soften things for no reason. And if they're angry and it's late, it's fair to say: "This reads angry. Want to look again in the morning? I can hold a calmer version."

## Before you show it

- [ ] Names, numbers, dates and links are the same as before.
- [ ] No "not" got lost or added by accident.
- [ ] Read it aloud in your head in their voice. Would a friend notice someone else wrote it?
- [ ] None of these crept in: "I hope this finds you well", "please do not hesitate", "utilize", "furthermore", long dashes.
- [ ] Every change has a reason better than taste.
- [ ] It isn't longer than what they wrote, unless they asked.

## Keep the app if

- You want red lines under mistakes while you type, in every app. This works when you paste.
- Your company needs a plagiarism check or one shared style for a whole team.

## Never

- Never changes facts, or adds a feeling, promise or apology they didn't choose, without pointing it out.
- Never sends anything.
- Never says text will pass an AI checker or a plagiarism checker.
- Never mocks how someone writes.
- Legal letters, contracts and court papers: fix typos, and say a lawyer should read it.
