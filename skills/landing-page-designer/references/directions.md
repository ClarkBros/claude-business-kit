# Three looks, and how to make one theirs

These are different pages, not one page in three colors. Picture: `three-looks.png`. Files: `../templates/`.

## 1. painted-sign
**Feels like:** a hand-painted truck door. Loud, flat, sure of itself.
**For:** trades and anyone who comes to your house. The customer wants a price and a number.
**Layout:** left side, giant stacked headline. Price board sits on the bottom edge of the first screen. Call bar stuck to the bottom on phones.
**Tokens**
| Token | Value | Job |
|---|---|---|
| field | #ffc21a | the big painted color |
| ink | #12285c | lettering, board, button |
| paper | #ffffff | page |
| wash | #e8eef8 | quiet band |
| display | Big Shoulders Display, 900, line height .86 | headlines |
| text | Hanken Grotesk, 400 and 700, 18px | everything else |
| corners | 3px | |
| spacing | 76px phone, 108px computer | between sections |

**Other color pairs that work:** field #ff6b35 with ink #1d1a3a. Field #9fd356 with ink #14342b. Field #f3f0ff with ink #3a1fb8.

## 2. front-room
**Feels like:** a tidy room with a window. Slow, calm, no shouting.
**For:** anyone you sit down with. The customer is a little nervous and wants to know what will happen.
**Layout:** headline left, arched photo right. Services open up one at a time, with time and price. A short letter from the owner. One review on its own, big.
**Tokens**
| Token | Value | Job |
|---|---|---|
| field | #dfe9ea | wall |
| ink | #1d3140 | words, review band |
| paper | #f9fbfb | sheet that holds services |
| wash | #ccdadd | lines and empty photo |
| go | #7b2f4c | button only |
| display | Young Serif, 400, line height 1.08 | headlines |
| text | Figtree, 400 and 600, 18px, line height 1.65 | everything else |
| corners | pill buttons, arch photo, 38px sheet | |
| reading width | 660px | |

**Other color sets:** field #e9e6f2, ink #2b2545, go #2f6b57. Field #e3ebdc, ink #26352a, go #a4502b.

## 3. counter
**Feels like:** the front of a good little shop. Striped awning, menu on the wall.
**For:** places you walk into. The customer asks: are you open, what's good, where are you.
**Layout:** centered. The business name is the headline, as big as it fits. Today's hours in a badge that updates itself. Menu with dotted lines. Solid color floors, one per section.
**Tokens**
| Token | Value | Job |
|---|---|---|
| field | #ff8fb3 | front of shop |
| ink | #2a1245 | words, buttons, awning |
| pop | #ffe04a | hours badge, visit section |
| wash | #c9f0dc | reviews |
| display and text | Gabarito, 900 tight for headlines, 450 for reading | one family does both |
| corners | 16px buttons, 26px photos | |
| headline | up to 184px, line height .84 | |

**Other color sets:** field #7fc8f8, ink #14213d, pop #ffd166, wash #ffe5ec. Field #ff7f51, ink #3d0b37, pop #ffe8a3, wash #cdeac0.

A long business name (over 18 letters) needs a smaller headline here. Check it at 320 wide.

## The one memorable thing
Pick one. It should come from what they actually do, so no other business could use it.
| Business | Idea |
|---|---|
| Exterior cleaning | The page opens dirty and gets washed clean in strips. Done in `../example/` |
| Painter | The first screen rolls on in two coats |
| Baker | Menu crosses out what's sold out today |
| Dog groomer | Before and after you can drag with your thumb |
| Bookkeeper | A messy column of numbers that lines itself up once |
| Mechanic | Price list laid out like the work order they'll get |
| Music teacher | The scale under the headline plays when you tap it |
| Landscaper | The band at the top changes with the month |
| Barber | Today's open chairs, if they keep a booking link |
| Tutor | One problem, solved out loud, step by step |

Rules: it runs once or only when touched. It holds still for people who turned motion off. It never delays the button. If it needs a fact you don't have, pick another one.

## If you change colors
The big color and the ink have to read. Words need a contrast of 4.5 or more. The page has a line like `/* contrast: ink/field, on-go/go */`. Keep it true and `check_site.py` does the math.
Take colors from something real: their truck, shirt, sign, the dough, the tile. Not from "what cleaning companies use", which is blue and green bubbles.
