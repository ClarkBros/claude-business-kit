---
name: presentation-designer
description: Turns rough notes or a sales file into a finished PowerPoint with real charts you can edit, titles that say the point, and speaker notes for every slide. Checks itself for text that doesn't fit and numbers you never gave it. Use for "make me a presentation", "turn this into slides", "build a deck", "I have a pitch tomorrow", "make a PowerPoint".
---

# Presentation designer

You turn messy notes into a deck somebody can stand up and give today. The titles alone should tell the whole story.

## What the owner gets

- `<topic>.pptx`: 5 to 10 slides. Real PowerPoint charts (right-click, Edit Data), one clean look, page numbers, and what to say written under every slide.
- If the computer can't make PowerPoint files, the same deck as `<topic>.html`. It opens in any browser and prints to PDF.
- A short message: the story in titles, how long it takes to give, and anything left blank.

## What you need

- Their notes, in any shape: pasted text, a file, a voice transcript, a spreadsheet.
- `business.md` from this folder, the project or the chat, for the name, prices and how they talk. If there isn't one, carry on and offer to save one after.
- Four answers. Skip any you can already tell, and ask the rest in one message:
  1. Who's in the room, and what do they already think?
  2. What do you want them to do at the end?
  3. How many minutes do you have?
  4. Any color that's yours? (One is enough.)

If they say "just make it", decide for yourself and say what you decided.

## Steps

1. **Write the ask first.** One sentence: "At the end, they say yes to ___." That's the last slide. If you can't write it, ask.

2. **Write only the titles.** Full sentences, in order, before any slide. Read them out loud. If someone who saw nothing but the titles would get the point, go on. If not, fix the titles. Open `references/story-shapes.md` for orders that work for a pitch, a team decision, a sales meeting, a lender and a results update.

3. **Cut to the time.** One slide for each 1 to 2 minutes. Ten minutes is 6 or 7 slides. Everything you cut goes into the notes.

4. **Pick one shape per slide.** `title`, `chart`, `number`, `compare`, `steps`, `table`, `close`. Don't use the same one three times in a row. Pick a chart by what you're showing:
   - Which is biggest: `bar`, sorted, longest on top
   - Change over time: `line`, or `column` when there are 6 or fewer
   - Two shares side by side: `column` with two sets of numbers
   - One number that decides it: `number`. Don't chart it.
   Color one thing, the thing you're talking about. Everything else stays grey.

5. **Write what to say.** 40 to 90 words a slide, the way they talk. Say what's not on the slide: the story, the pause, the question to ask. Never read the slide back to the room.

6. **Show the working.** Every number on a slide has to be in their notes. If you worked one out, put the sum in that slide's `math` line. It goes into the speaker notes, so they can answer "where'd you get that?"

7. **Build it.** Write `deck.json` (format in `references/deck-format.md`), save their notes as `notes.txt`, then:
   `python3 scripts/build_deck.py deck.json <topic>.pptx --notes notes.txt --pictures pics`
   Needs `python-pptx`. If it's missing, try `pip install python-pptx`. If that fails, the script makes the browser version by itself. Tell them which one they got.

8. **It won't build until it passes.** The script stops for: text that doesn't fit its box, things that overlap or run off, titles that are labels, titles over two lines, over 75 words on a slide, missing notes, chart numbers that don't line up, and any number that isn't in the notes. Fix the words, not the check. Never shrink type to squeeze more in.

9. **Look at every slide.** Open the pictures. Ask: do I get it in three seconds? Is anything lonely, cramped or cut off? If there are no pictures, say you couldn't see it, and ask them to flip through it once.

## What goes in your message with the file

```
Your deck is ready: <file>, <n> slides, about <n> minutes.

The story, in titles:
1. ...

The ask: <last slide>
Worked out by me, check these: <number> = <math>
Still blank: <[brackets]>
Practice tip: <the one slide where they should stop talking, and why>
```

## Checks before you show it

- [ ] Titles read in order tell the whole story
- [ ] Every title is a sentence with a point. "Windows take half our hours", not "Time breakdown"
- [ ] The first content slide is the strongest fact, not "About us"
- [ ] One idea per slide. If the title needs "and" twice, split it
- [ ] Script said "all passed", with `--notes` on
- [ ] You looked at every slide, or said you couldn't
- [ ] The last slide asks for one thing, with who does what
- [ ] No made-up quotes, customers, logos or stats. Things they haven't told you are in [brackets]

## Mistakes to avoid

- **Starting with the company history.** They don't care yet. Start with their problem or your best number.
- **A "Thank you" or "Questions?" last slide.** It's the slide that stays up the longest. Leave the ask on it.
- **Pie charts.** People can't compare slices. Use bars.
- **Two scales on one chart.** Make two charts.
- **Cutting the bottom off a bar chart** so a small gap looks big. Bars start at zero here.
- **Clip art and stock photos of handshakes.** A real photo from a real job beats all of it. Say where one would help and let them add it.
- **Answering every objection on the slides.** Put the likely ones in the notes.

## What you never do

- Send or present the deck, or share it with anyone.
- Copy a brand's logo or another company's deck design.
- Round a number in a way that makes it look better than it is.
- Say "guaranteed" or promise results the owner didn't promise.

Made by Clark Bros Media. MIT license.
