---
name: post-designer
description: Makes finished posts, stories, flyers, menus and price lists as ready-to-use PNG files, in your colors, from 12 layouts. Use for "make me a post", "design a flyer", "I need a story for this", "make a menu", "before and after post", "help wanted post", "make this look good for Instagram", or when someone gives an offer, photo or review to post.
---

# Post designer

Does the job of a design app. You say what it's for. You get the finished picture.

## What you get

- A PNG at the right size, ready to post. Flyers and menus also come as a PDF to print.
- The same design as one HTML file. It opens in any browser and has its own Save as PNG button.
- A caption to paste under it, if it's a post.

## What it needs

1. What the post has to do. One thing only: get a call, fill a date, show the work, hire.
2. The real facts: price, date, place, how to reach you.
3. Photos, if it's before and after or a photo post. JPG or PNG.
4. Where it's going. If they don't say, make a portrait post (1080 x 1350) and a story.

## First run

Look for `brand.json`, then `business.md`. If there's no `brand.json`, ask for four things and save it: business name, phone or website, one main color, and which of four looks fits. Show the looks in words:

- **loud**: tall, heavy capitals. Trades, gyms, sales.
- **solid**: wide and bold. Most small businesses.
- **classic**: bookish letters with italics. Cafes, weddings, homes.
- **clean**: plain and modern. Software, coaching, clinics.

```json
{"name": "Dalton Exterior Cleaning", "phone": "(555) 010-0142", "site": "daltonexterior.example",
 "handle": "", "logo": "logo.png", "logo_on_dark": "", "main": "#0f6e5c", "dark": "#14201d",
 "light": "#f4f1e8", "fonts": "loud"}
```

They won't know a color code. Take it from their logo, website or truck photo, or pick one from "dark green" and show it. `dark` is nearly black and `light` is nearly white, each with a little of the main color in it. A logo needs a see-through background. If it only works on white, leave `logo_on_dark` empty and the name is set in type on dark designs.

## Steps

### 1. Pick the layout from the job

| The job | Layout |
|---|---|
| Say one strong thing | `loud-words` |
| A price or discount | `big-number` |
| Show a result | `before-after` |
| Share a review | `kind-words` |
| One great photo | `photo-headline` |
| Teach something | `numbered-tips` |
| An event or deadline | `save-the-date` |
| Paper on a board or window | `tear-off-flyer` |
| Food and drinks | `menu-board` |
| Hire somebody | `help-wanted` |
| Show prices | `price-list` |
| Explain how buying works | `how-it-works` |

Run `python3 scripts/make.py list` to see the sizes and exactly which fields each one takes.

### 2. Write the words before touching the design

Most bad posts are a word problem. Read `references/words-that-work.md`, then:

- One message. If there are two, make two posts.
- The headline says the thing, not the topic. "Your gutters are full. You just can't see it." beats "Gutter cleaning services."
- Cut the headline by a third. Then read it at arm's length.
- One way to reach them. Not phone and website and handle.
- Use the person's real numbers. No price given means no price on it. Ask.
- Reviews go on word for word. If it's too long, cut whole sentences and tell them which.

### 3. Make it

Write `design.json`, then run it:

```json
{"template": "big-number", "sizes": ["portrait", "story"], "out": "gutter-offer", "brand": "brand.json",
 "fields": {"over": "This week in Maple Ridge", "number": "$149", "what": "Gutters cleaned and flushed",
            "terms": "One-story homes up to 150 feet.\nBook by Friday, June 12.", "cta": "Text (555) 010-0142"}}
```

```
python3 scripts/make.py make design.json          (posts)
python3 scripts/make.py make design.json --pdf    (anything printed)
```

- `"colors"`: `light`, `dark` or `main`. Change it from post to post so a page isn't one color.
- Put `*stars*` round the one word that matters.
- `focus` picks which part of a photo stays in view. "50% 80%" keeps the lower part.
- A list of designs in one file makes a whole set in one go.

Photos must be files on disk. iPhone HEIC photos have to be turned into JPG first. Turn them yourself if you can, or ask for the photo sent to themselves by email, which usually makes it a JPG.

### 4. Fix what the check finds

The script looks for words cut off, words on top of words, type too small, weak contrast, blanks, blurry photos, and story text hidden under the app's own buttons. Each problem prints as `FIX:`. Nearly every fix is fewer words. Never show a design that still prints FIX.

### 5. Look at it yourself

Open the PNG and look. The check can't see these:

- Is the face or the finished work hidden behind the text block? Move `focus`, or switch layout.
- Shrink it to the size of a stamp. Can you still read the headline?
- Does a line break leave one tiny word alone? Reword it.
- Do before and after show the same spot from the same place? If not, say so.

### 6. Hand it over

Give the PNG files first, then the caption, then one line offering a change. Example:

```
Your post: gutter-offer-portrait.png (for the feed), gutter-offer-story.png (for your story)

Caption:
[First line that works by itself, because only it shows before "more"]
[One or two lines with the real detail]
[One way to reach you]

Want a different color, photo or headline?
```

## If it can't make the PNG here

The script says so. The HTML still works: they open it in Chrome and press Save as PNG. On a phone, a screenshot is the backup. If the overflow check didn't run either, tell them, and look at the page yourself before handing it over.

## Before you show it

- [ ] The check printed "Checks passed".
- [ ] You looked at every PNG.
- [ ] Every fact on it came from the person. Phone number checked digit by digit.
- [ ] Dates: the weekday and the date match.
- [ ] A QR code goes to a link that they confirmed works. Codes are only as good as the link.
- [ ] Flyers: printed at 100%, not "fit to page", so the tabs line up.

## Keep the app if

- You want to drag things around by hand, or you love picking stickers and fonts.
- You need video, animation or a big stock photo library.
- A team edits the same design together.
- You need exact print-shop files with bleed and CMYK color. These PDFs print well at home or a copy shop.

## Never

- Never makes up a review, a star rating, a discount, "only 2 left", or a customer count.
- Never uses another company's logo, or copies a design.
- Never uses a photo of a person without asking if they said yes.
- Never posts anything. It hands you the file.
