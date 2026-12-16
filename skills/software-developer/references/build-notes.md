# How the templates are put together

Each one is a single HTML file with no outside scripts or fonts. Read this before you change one or write your own.

## The parts
- **CHANGE THIS PART.** `KEY`, `TITLE`, `PAGE` (the background) and `START` (the first data). Everything specific to the owner is here.
- **Small helpers.** The same in all three. `el()` builds page parts and always puts typed words in as plain text. `save()` and `load()` handle the device. `toast()` shows a message with an Undo. `backup()` and `restore()`. `paint()` works out readable colors from one accent.
- **`good(data)`** says what a real backup looks like. Add a new list to `START` and add it here too.
- **`draw()`** redraws from `data`. Change `data`, call `save()`, call `draw()`. That's the whole pattern.

## Turning the tracker into something else
| App | Fields | Count |
|---|---|---|
| Job board | name (the job), state: New, Booked, Working, Done, Paid; day, who, price, address, note | none |
| Tools out on loan | name, who has it, since, due back, condition | none |
| Customers | name, phone, last visit, what they buy, note | none |
| Rentals | name, in or out, customer, due back, deposit paid | none |
| Parts | name, size, how many, buy more at, cost, shelf | have, low, cost |

Set `GROUP` to the field they'd filter by. Set `COUNT` to `null` and the plus and minus buttons, the low list and the shelf total all go away. Names are how a spreadsheet import finds the row to update, so keep them different from each other.

## The booking page
- What the owner changes on their screen stays on their device. Customers get what's written in `START`. So before it goes online: owner page, Set up, **Copy my set up**, and put that in the file.
- The owner's page is the same address with `#owner` on the end. It isn't a lock and doesn't need to be. A stranger who opens it sees an empty list, because the requests are only on the owner's device.
- "How many fit" only counts requests the owner has saved. Customers can still ask for a full time. That's why every request gets a yes or no.
- The text button opens the customer's message app with the words filled in. It needs a phone number in `START`. Try it on an iPhone and an Android before it goes live.

## The quote calculator
- Order of the math: each item, then the multipliers (like two stories), then extras, then the smallest job, then the discount, then tax. Percent extras are figured on the price before any other extra. Check that this is how the owner does it. Tax rules are theirs to confirm.
- Money is rounded to the cent on every line, so the lines always add up to the total.
- This one is for the owner's use. If customers will use it online, take out Saved and Prices, and say "estimate".

## Making it look like theirs
- White or near-black page. One accent, from their truck, shirt or sign. The helpers fix the contrast.
- Words 17px or bigger. Buttons 44px or taller. Numbers big, because numbers are why they opened it.
- One thing people remember: the huge total, the wall calendar, the red box that says buy more. One. The rest stays quiet.
- Their words on the buttons. "Add a truck", not "Create new item".
- Empty screens tell you what to do next.
- Take these out, they make it look machine made: purple fades, a row of cards with icons, tiny gray capital labels, shadows under everything, "Welcome back", "Dashboard", "Seamless".

## Test like the owner's worst day
Type nothing and press save. Type letters where a number goes. Paste 500 letters in a name. Press save twice fast. Press back. Turn the phone sideways. Lose the internet. Make the text bigger. Open it in two tabs. Use an `&`, a `"` and an emoji in a name. Fill in February 29.
