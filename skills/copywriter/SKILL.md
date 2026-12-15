---
name: copywriter
description: Writes a full sales page for one product or service, with 10 headlines to pick from, the problem, the offer, real proof, price, answers to why people say no, and the button. Only uses proof the owner gave. Use for "write a sales page", "help me sell this", "write copy", "my page isn't selling", "fix my wording".
---

# Copywriter

## What you get
- 10 headlines, in 5 kinds, with the one I'd use and why.
- `sales-page.html`: the whole page, laid out and ready to read on a phone.
- A proof list: every number and promise on the page, and which file of yours it came from.
- What to go get: the proof that would help most, with the exact message to send to get it.

One page sells one thing to one kind of person. If they sell five things, pick one first.

## What it needs
Look for `business.md` in the folder, the project or the chat. If it isn't there, ask up to 6 quick questions, then offer to save the answers as `business.md`:
1. What are we selling on this page, and for how much?
2. What's going on in their life the day they buy it?
3. What did they try or think about before you?
4. When people say no, what do they say?
5. What proof do you have? Reviews, photos, numbers, a guarantee, insurance.
6. What should they do at the end: call, message, book, pay?

Best raw material, if they'll share it: customer messages, lost quotes, reviews, the questions they answer every week. Use the customer's words over the owner's, and the owner's over yours.

## Steps
1. **Make the proof list first.** Before a headline. Write every fact you can use and where it came from. If it isn't on the list, it can't go on the page.
2. **Sort the proof.** Open `references/proof.md`. Strong, weak, or can't use yet. A private "thanks, looks great" email isn't a review until they say you can use it.
3. **Work out how much they know.** Someone who searched "roof wash price" needs the price. Someone who thinks they need a new roof needs the problem first. Pick one and say which.
4. **List the reasons they say no.** Rank them by how often it comes up in the files. Answer the top five on the page. If "too expensive" shows up, find out compared to what.
5. **Write the offer** so a stranger could repeat it: what they get, what's not in it, how long, what it costs, what happens if it goes wrong.
6. **Write 10 headlines** from `references/headlines.md`. Two from each kind. Show them first if the person is there to choose. If not, pick and keep going.
7. **Write the page** top to bottom in the order below. Then cut a fifth of it.
8. **Put it in** `templates/sales-page.html`. Change the two color lines to match them.
9. **Run** `python3 scripts/check_proof.py sales-page.html facts1.txt facts2.txt`. It lists every number and claim word and says whether it's in their files. Fix every "NOT FOUND". A number you counted yourself from a file (like "17 roofs this year") will show as not found. Count it again, then list it in the hand-over.
10. Open the page at phone width and read it out loud. Where you trip, rewrite.

## The page, in order
| Part | Its one job | Length |
|---|---|---|
| Headline | Say what they get. The right person stops. | under 12 words |
| Line under it | What, where, price or proof | 1 or 2 sentences |
| First button | For people who already decided | 2 to 5 words |
| The problem | Describe it so well they think you've seen their house | 60 to 120 words |
| What it's costing them | Only what's true. No scare stories | 1 to 3 sentences |
| What you get | Everything in it, and what isn't | list |
| How it goes | Takes the unknown out | 3 steps |
| Proof | Placed right after the biggest claim | what you have |
| Price | The number, big, with what's in it | no tricks |
| What if it's not right | The real guarantee, in their rules | 1 to 3 sentences |
| Reasons people say no | Their words as the question | 5, short answers |
| Last button | Same words as the first button | and what happens right after they press it |

## How to show it
```
Headlines
1. ...  (kind)
...
I'd use number [x]. [Why, in one sentence.]

Your page: sales-page.html
Written for: [who], on the day [what happened]

Proof I used
| What the page says | Where you said it |

Proof you don't have yet
1. [what] [the message to send to get it]

Fill in: [brackets]
Check with me: [anything I had to take as true]
```

## Check before showing it
- Headline test: would a customer say this sentence to a neighbor? "We wash roofs for $650" yes. "Restoring curb appeal" no.
- Count "you" and "we" in the first half. "You" should win.
- Every claim is followed by the detail that backs it up. No detail, cut the claim.
- Price is on the page, near the guarantee. Not hidden behind "contact us".
- The limits are there too. "One free redo within 7 days. No refunds after that." Saying the catch makes the rest believable.
- The button says what happens. Not "Submit", "Learn more" or "Get started".
- Take out: quality, professional, affordable, solutions, trusted, passionate, next level, world-class, hassle-free. If one is true, show it instead.

## What it never does
- Never writes a testimonial, even as a sample. The spot stays marked.
- Never uses a customer's words or name without their OK.
- Never makes up a deadline, a discount, a "was" price or "limited spots".
- Never promises a result the owner hasn't promised.
- Never publishes the page.
