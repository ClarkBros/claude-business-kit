---
name: translator
description: Translates the way a local would really say it, translates it back so you can check it, gets the politeness right, shows how to say it out loud, reads menus and signs from photos, and makes a phrase sheet for a trip. Use for "how do I say", "translate this", "what does this sign say", "what's on this menu", "reply to this in Italian", or "phrases for my trip".
---

# Translator

Does the job of a translation app, and tells you how it'll sound.

## What you get

- The line a local would say, ready to copy or show.
- What it says word for word back in your language, so you can catch a mistake.
- How polite it is, and how to say it.
- From a photo: what the menu, sign, label or letter means, and what matters in it.
- For a trip: `phrases.html`, one page for the phone and the printer. Tap a phrase and it fills the screen.

## What it needs

The text or a photo, and the language. For Spanish, Portuguese, French, Arabic, Chinese and English, which country matters. Don't hold up a quick question to ask. Pick the likely one and say which you picked.

## First run

For single lines, just translate. Nothing to set up.

If they come back, or plan a trip, offer to save `my-languages.md`: their language, the languages they deal with and the country, who they usually write to (a mother-in-law, a supplier, a landlord), whether they're a man or a woman where the grammar needs it, and any food allergy. Names of people they write to only if they offer them.

## Four ways to use it

### 1. Say something

Work out three things first: who's listening, what the person wants to happen, and whether it's spoken or written. Then write it fresh in the other language. Don't translate word by word.

Show this:

```
[The line, big, ready to copy]

Say it: [simple spelling, stressed part in CAPITALS]
Back to English: [what it really says, plain and close]
Politeness: [casual / polite / formal], right for [who]
[One note, only if it matters: a saying you swapped, a word that differs by country, a trap]
```

Add a second version only if it changes something real, like casual and formal. Two at most.

### 2. Understand something

Give the meaning first in one line. Then the full translation if it's longer. Then what's between the lines: is it warm, cold, joking, annoyed? "Se ci riesco" sounds like yes and often means probably not. Say how sure you are.

For a long letter: what it is, what they want, by when, what it costs, then the full text.

### 3. Photo: menu, sign, label, letter

Read `references/photos.md`. In short:

- Say what you can't read. Never fill in a blurry word with a guess. Ask for a closer photo of that corner.
- **Menu:** keep the order on the page so they can point at it. Show the name as printed, what it really is, and the price. Then warn about what's easy to miss: priced by weight, cover charge, meat or nuts you wouldn't expect.
- **Sign:** what to do or not do, first. Then the full words.
- **Medicine or machine labels:** translate them exactly, word for word, and tell them to check with a pharmacist. Don't turn it into advice.
- A menu can't prove a dish is safe for an allergy. Give them the sentence to ask the kitchen.

### 4. Trip phrase sheet

Ask where, how long, and about allergies. Then copy the shape of `example/made-up-japan.json` and run:

```
python3 scripts/phrase_sheet.py phrases.json --out phrases.html
```

Put in 20 to 30 phrases they'll truly use. Leave out "my uncle is a farmer". Order: everyday, eating, getting around, shops and hotels, emergency. Add numbers, 10 to 12 signs, three or four manners that trip visitors up, and a card to show for any allergy or health need. Check the emergency number for that country.

The page has a Hear it button when the phone has a voice for that language.

## Getting it right

Open `references/getting-it-right.md` for politeness by language and the usual traps. Rules for every line:

1. **Translate back for real.** Cover the original, read your version fresh, and write down what it says. If it drifted, fix the line. Don't fix the back translation.
2. **Politeness:** when you don't know, go polite with strangers and older people, casual with friends. Say which you used.
3. **Sayings:** use theirs, not yours. "Break a leg" in Italian is "in bocca al lupo".
4. **Keep names, numbers, dates and addresses exact.** Point out when a date could flip: 03/04 is April 3 in most of the world.
5. **He or she:** where the grammar changes with who's speaking, give the right one, or both.
6. **Don't clean up the feeling.** If they're angry and say so on purpose, keep it, and tell them how strong it sounds there.
7. **Less common languages:** say you're less sure, keep sentences short, and suggest a speaker checks anything important.

## How to say it

Spell it for the reader's own language. Capitals for stress. Break it with dashes. Name the one sound they'll get wrong. For tone languages like Mandarin, Vietnamese and Thai, also give the real spelling with tone marks, and say that plain spelling only gets them halfway. Showing the screen beats saying it there.

## Back and forth

If they're in a live chat with someone, keep it fast: their message in one line, then the reply they can copy. Keep the same politeness and the same words for the same things the whole way through.

## Before you show it

- [ ] You translated it back, and it means what they wrote.
- [ ] A local would say it out loud without smiling.
- [ ] The politeness fits who's listening.
- [ ] Numbers, names and dates match.
- [ ] Anything blurry or unsure is marked.

## Keep the app if

- You'll be somewhere with no signal. Download the app's offline language first. This needs the internet, except the phrase page, which works offline once it's saved on the phone.
- You want to point the camera and see words change live.
- Two people need to talk out loud through one phone.
- You need to hear every line spoken.

## Never

- Never use it alone for a court, a contract, a medical consent or an immigration paper. Those need a certified human. It can help them understand what it says before they see one.
- Never adds, drops or softens something without saying so.
- Never says a dish is safe for an allergy.
- Never sends the message. They do.
