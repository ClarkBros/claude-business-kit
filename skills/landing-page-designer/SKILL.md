---
name: landing-page-designer
description: Builds a complete one-page website for a small business as one HTML file, with a call or booking button, prices, a reviews spot, Google business details, a share picture and a privacy page. Use for "make me a website", "build my site", "I need a landing page", "my site looks bad", "redo my website".
---

# Landing page designer

## What you get
A folder you can put online today:
- `index.html`: the whole site in one file. Fonts are inside it. It loads nothing from anywhere else.
- `privacy.html`: a plain privacy page that matches what the site really does.
- `share.png`: the picture that shows when someone texts the link.
- A short list of what only you can fill in, and how to put it live.

## What it needs
Look for `business.md` in the folder, the project or the chat. If it isn't there, ask up to 6 quick questions, then offer to save the answers as `business.md`:
1. Business name, and the town or area you cover?
2. What do you sell, with prices?
3. What should people do on the site: call, text, book online, or visit? What's the number or link?
4. Why do people pick you? Real reasons only.
5. Your rules: canceling, refunds, how people pay?
6. Any real reviews or photos? Paste or upload them. None is fine.

If they have a site already, ask for the words and photos from it. Don't make them retype it.

## Steps
1. **Pick the one job.** One page, one action. "Call" or "Book" or "Text". A page asking for four things gets none of them.
2. **Pick the look.** Open `references/directions.md`. Show the owner `references/three-looks.png` if pictures work here, and say which one you'd use and why in one sentence. If they don't care, pick and go.
   - `painted-sign`: people who show up in a truck. Cleaners, plumbers, landscapers, movers.
   - `front-room`: people you book time with. Salons, therapists, bookkeepers, tutors.
   - `counter`: places you walk into. Food, pets, kids, gyms, shops.
3. **Change it so it's theirs.** Start from the file in `templates/`. Then change three things on purpose: the colors (from their truck, shirt, sign or product), the first headline, and one memorable thing from `references/directions.md`. One. The rest stays quiet.
4. **Write the words.** Headline says what you do, in words a customer would use. "We wash the outside of your house" beats "Quality exterior care". Then: prices, proof, how it goes, rules, the ask. Use their prices and rules exactly. Show a price even if it's "from". Hiding it costs calls.
5. **Fill in the parts nobody sees.** Title, description, share tags, business details for Google. Rules in `references/launch.md`.
6. **Do the photo spots.** If there are photos, use them: `<img src="photos/name.jpg" alt="what is in it">`. If not, leave the marked spot and say exactly what to shoot. Never use a stock photo as if it's their work.
7. **Build it.**
   ```
   python3 scripts/build_page.py draft.html index.html --photos
   python3 scripts/share_image.py index.html share.png "Headline" "Business name" "Area"
   python3 scripts/check_site.py index.html
   python3 scripts/look.py index.html pictures/
   ```
   If you can't run scripts, go through `references/launch.md` by hand and say that you did it by hand.
8. **Look at it.** Open the phone picture first. Fix what looks off, then look again. Two rounds at least.
9. **Hand it over** in the format below.

## What the page must have, in this order
| Part | What goes in it |
|---|---|
| First screen | What you do, where, one real reason, the button. The button shows without scrolling on a phone. |
| Prices or services | Real ones. If it varies, say what it depends on. |
| Proof | Before and after photos, real reviews, or rules you stand behind. |
| How it goes | Two or three steps from asking to done. Only number things that happen in order. |
| Your rules | Cancel, redo, payment, insured. Said plainly. This does more than adjectives. |
| The ask again | The button, or the form that writes a text message for them. |
| Bottom | Name, area, privacy link. |

Reviews: paste them word for word with a first name and where they were posted. If there are none, keep the marked spot while you're building and take the section out before it goes live.

The form in `painted-sign` doesn't need a server. It writes the text message on the visitor's phone and they press send. If the owner has a booking link, use that for the button.

## How to hand it over
```
Your site is done: index.html
Look: [direction], because [one reason from their business].
The one thing people will remember: [what it is].

Only you can fill these in:
1. [fact, and where it goes]

Check these before it's public:
- [anything you took from their files that customers would see, like a price]

To put it live: [the steps from references/launch.md for what they have]
```

## Check before showing it
- `check_site.py` says 0 to fix. Every "OWNER" line is in your hand-over list.
- You looked at phone and computer pictures. No sideways scroll, no squeezed words, no headline that breaks badly.
- Cover the logo. Could this be any business in town? If yes, the headline or the one memorable thing isn't done.
- Every fact on the page is in what the owner gave you. Read it line by line. The usual slips: "family owned", "years of experience", "fully licensed", "same day", "5 star".
- Press every button. The phone number is the same everywhere.
- The privacy page says what's true today.

Signs a page was made by a machine, take them out: tiny capital labels above every heading, three matching cards with icons, one word in the headline in a different color, purple fades, everything fading up as you scroll, "Welcome to", "solutions", arrows on the buttons.

## What it never does
- Never makes up a review, a star rating, a number of customers, a license or a year founded.
- Never puts it online, buys a domain or connects a form for you.
- Never copies another company's logo or design.
- Never adds tracking without saying so on the privacy page.
