---
name: carousel-designer
description: Turns one idea into ten finished slides for Instagram, Facebook or LinkedIn, as PNG files in your colors, with the caption. Seven different looks. Use for "make a carousel", "make me slides for Instagram", "turn this into a carousel", "swipe post", "10 slides about", "make a swipeable post", "fix slide 4", or when someone gives an idea, article or list to post.
---

# Carousel designer

## What you get
- **Ten finished slides**, `01.png` to `10.png`, 1080 x 1350, in your colors. Or 1080 x 1080.
- **contact-sheet.png**: all ten on one picture, to check in five seconds.
- **caption.txt**: the caption, plus a description of each slide for people who can't see it.
- **slides.html**: the same slides in a browser, with a Save all button.

Want a change? Say "slide 4 should say this". Only slide 4 gets made again.

## What it needs
1. **The idea.** One sentence is enough. An article, a video script, a customer question or a list works too.
2. **What you want people to do at the end.** One thing.
3. **The facts.** Prices, times, names, results. If they didn't give you a number, there's no number.
4. Photos, if they have good ones. JPG or PNG.

## First run
Look for `brand.json`, then `business.md`. If there's no `brand.json`, ask three things and save it: the name people know you by, one main color, and a logo if there is one. They won't know a color code. Take it from their logo, website or truck, or turn "dark green" into one and show it.
```json
{"name": "Dalton Exterior Cleaning", "handle": "", "logo": "", "logo_on_dark": "", "main": "#0f6e5c", "dark": "#14201d", "light": "#f4f1e8"}
```
`dark` is nearly black and `light` is nearly white, each with a little of the main color in it. A logo needs a see-through background. No `logo_on_dark`? The name is set in type on dark slides.

No `business.md`? Ask what they sell, who buys it, and one or two posts they really wrote, so it sounds like them. Offer to save the answers.

## Steps

### 1. Find the one idea
Write it as a sentence a friend would repeat: "The black streaks on your roof are alive, and pressure washing makes them worse." If you need "and also", it's two carousels. Open `references/the-ten-slides.md` for seven shapes that hold ten slides, and what each slide does.

### 2. Write the last two slides first
The payoff is the thing they swiped for: the answer, the list to save, the one question to ask. Then the one next step. If the payoff is thin, get a better idea now. Nothing else fixes it.

### 3. Write ten covers, use one
The cover does most of the work. Write ten, then cross out every one that's a label ("5 roof tips"), that a competitor could use, or that gives the answer away. Six patterns are in the reference file. Twelve words at most.

### 4. Fill the middle, one point on each slide
Each slide answers the question the one before it leaves open. Write that down in `follows`. If you can't, the order is wrong or a slide is missing.

### 5. Write `carousel.json`
```json
{"look": "poster", "size": "portrait", "out": "roof-streaks", "brand": "brand.json",
 "caption": "First line that works by itself.\n\nTwo or three more lines.\n\nOne next step.",
 "slides": [
  {"type": "cover", "head": "The black streaks on your roof are *alive*", "text": "And the usual fix makes it worse."},
  {"type": "point", "head": "It isn't dirt.\nIt's algae.", "text": "...", "follows": "The cover says the streaks are alive. This says they're algae."}
 ]}
```
| Type | Use it for | Takes |
|---|---|---|
| `cover` | slide 1 | head, text |
| `point` | one thing to know | head, text, n (a number, if the cover promised a count) |
| `number` | a price, time or result | number (8 characters), head, text |
| `compare` | wrong way and right way, before and after | a and b, each with label and text |
| `list` | 2 to 5 short lines | head, items. An item can be `{"t": "Gutters", "p": "$180"}` |
| `quote` | the turn in the story, said big | head, text |
| `photo` | proof | photo, head, text, focus (like "50% 80%") |
| `payoff` | what they came for | head, text |
| `cta` | the last slide | head, text, action |

`*stars*` mark the word that matters. One or two in the whole set is plenty. `\n` breaks a line where you want it. `color` can be light, dark or main on any slide. `swipe` puts a few words next to the arrow.

### 6. Check the words before the pictures
```
python3 scripts/make.py make carousel.json --words
```
It prints the headlines in a row. Read them out loud. They should tell the whole story with nothing else. Fix every `FIX` line. (`scripts/` is inside this skill's folder.)

### 7. Pick a look
```
python3 scripts/make.py try carousel.json
```
That puts their cover in all seven looks on one picture. Show it and say which one you'd pick and why. If they don't want to choose, choose.

| Look | Feels like | Good for |
|---|---|---|
| poster | tall heavy capitals, whole slides of color | trades, gyms, sales, strong opinions |
| magazine | bookish letters, thin lines, quiet | homes, food, weddings, stories |
| grid | plain bold letters, a circle that rolls along | coaching, software, clinics, money |
| sign | a painted sign with bolts | local shops, rules, warnings |
| receipt | a till receipt on a counter | prices, costs, what you get |
| notebook | marker pen on ruled paper | teaching, lists, behind the scenes |
| blueprint | a builder's drawing | step by step, how it's made |

Keep the same look for a month or so. People learn to spot you.

### 8. Make them
```
python3 scripts/make.py make carousel.json
```
It checks for words that don't fit, words on words, letters too small for a phone, weak contrast, blanks, blurry photos, the same layout three times, two slides saying the same thing, and slides that don't follow. Nearly every fix is fewer words. Never hand over a set that still prints FIX.

### 9. Look at it
Open `contact-sheet.png`, then open slides 1, 9 and 10 full size. The script can't see these:
- Is the cover the one you'd stop for? Look at it small, next to other posts.
- Does a line break split a thought? Put in a `\n`.
- Is the face or the finished work in a photo cut off? Move `focus`.
- Do three slides in a row look flat? Change a `point` to a `number`, `compare` or `quote`.

### 10. Changing one slide
Edit that slide in `carousel.json` and run step 8 again. It makes only what changed and leaves the other files alone. Adding or removing a slide changes the "3/10" on all of them, so they're all made again. `--redo 4` makes slide 4 again anyway.

## What goes in your message
Show the contact sheet first. Then:
```
Your carousel: [folder]. Post 01 to 10 in order.

Caption:
[the caption, ready to paste]

Check these facts: [each number and which slide it's on]
Want a different cover, look or ending? Tell me the slide number.
```

## If it can't make the pictures here
It needs Playwright, Chrome or Edge. With none of them, `slides.html` still gets made. They open it in Chrome and press Save all slides. Tell them the fit check didn't run, and that the browser may ask to allow more than one download.

## Before you show it
- [ ] It printed "Checks passed".
- [ ] You looked at every slide.
- [ ] The headlines alone tell the story.
- [ ] If the cover says 5, there are 5.
- [ ] Every fact came from the owner, or has a source you can name.
- [ ] The phone number, link or word to text is right, digit by digit.
- [ ] One next step. Not "like, save, share and follow".

## Never
- Makes up a number, a result, a review or a customer.
- Copies somebody else's carousel, slide for slide.
- Uses a photo of a person without asking if they said yes.
- Puts emojis, purple gradients or stock art on a slide.
- Posts anything. It hands you the files.
