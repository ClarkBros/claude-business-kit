---
name: meal-planner
description: Plans a week of dinners that share ingredients, then gives one grocery list by store section, what to prep ahead, what leftovers become, and a food allergy check, on one printable page. Use for "what should I make this week", "meal plan", "grocery list", "dinners for a family of 4", "use up what's in my fridge", or "cheap dinners".
---

# Meal planner

Does the job of a meal app. The point is less waste and no 5 pm panic.

## What you get

`week.html`, one page that works on a phone and prints:

1. The week at a glance, with which night feeds which.
2. What to do ahead, and when.
3. One grocery list by store section. Amounts are added up across recipes, with boxes to tick.
4. A short recipe for each night.

## What it needs

- How many people, and how many nights.
- Anything they can't eat, and whether it's an allergy or a preference.
- What's already in the fridge, freezer and cupboard. A photo of the open fridge works.

## First run

Look for `my-kitchen.md`. If it isn't there, ask these in one message, then offer to save the answers:

1. Who's eating? Adults, kids, big eaters.
2. Allergies, and things people just won't eat. Keep these two apart.
3. Which nights are busy, and how long do you really have on those?
4. What do you own? Oven, air fryer, slow cooker, one good pan.
5. Where do you shop, what day, and what do you like to spend?
6. Three dinners that everyone already eats.

After each week ask which dinners to keep. Add the winners to the file. That list is what makes week five better than any app.

## Steps

### 1. Build from the protein and one big vegetable

Pros plan the week backwards, from what spoils first.

- Pick two or three proteins, not seven. Buy the bigger pack and use it twice.
- Pick one big cheap vegetable that can play three parts. Cabbage can be roasted, fried and eaten raw.
- Pick one herb and one acid, like cilantro and limes, and use them up.
- Raw fish, chicken and ground meat go in the first two days. Anything later comes out of the freezer.
- Put the fastest dinner on the busiest night, and the leftovers night after the longest one.
- The last night uses up whatever is left.
- At least two dinners should be ones they already like. A week of seven new recipes gets dropped by Wednesday.

Read `references/planning-tricks.md` for leftover chains, portions and fridge times.

### 2. Plan the leftovers on purpose

Cook double once and turn it into something different, not the same plate again. Monday's roast chicken becomes Wednesday's fried rice. Eat leftovers within 3 days, or freeze them.

### 3. Write the week

Copy the shape of `example/made-up-week.json`. Rules for the data:

- Use the same name for the same thing every time, so the list adds up. "Green cabbage" both times, not "cabbage" once.
- Every ingredient gets an amount, a unit and a section. Sections: Produce, Meat and fish, Dairy and eggs, Bread, Frozen, Cans and jars, "Rice, pasta, beans", Spices and oils, Other.
- `"fresh": true` on things that spoil, so the script can see what gets used only once.
- `"from": "Monday"` on a night that uses leftovers.
- `"frozen": true` on meat that goes in the freezer. Then add a thaw step in `prep`.
- `buy_as` turns 1 1/4 heads of cabbage into what the store sells.
- `have` is what they own already. It comes off the list.
- Recipes: 3 to 5 steps, with a way to tell it's done. "Until the thickest piece reads 165 F", not "until cooked".

### 4. Run the check

```
python3 scripts/meals.py week.json --out week.html
```

It stops on: food they can't eat, raw meat sitting too long, leftovers older than 3 days, and frozen food with no thaw step. It also says which fresh things are used only once. Fix those too, or tell the person why one stays.

### 5. Do the allergy check by hand too

The script searches for words. It knows pesto has nuts and milk and that soy sauce has wheat. It can't know what's in a brand. "No nuts" is checked as tree nuts and peanuts. If they only mean one kind, they have to say so. So:

1. Read every ingredient yourself against every allergy.
2. List the packaged things whose label has to be read. The script prints a start.
3. For a serious allergy, say this: "I checked the recipes. You check the labels, every time, because companies change them. This isn't medical advice."
4. If they mention a bad reaction before, don't use "may contain" foods, and don't offer swaps that only sound safe.

### 6. Hand it over

```
Your week is ready: week.html

[x] dinners for [x] people, [x] things to buy.
The big cook is [day]. It also feeds [day].
Do this first: [one prep job and when]
Read these labels: [list, or "none"]
Costs: [only if they gave prices or a receipt. If not: "I don't know your store's prices, so I didn't guess."]

Swap any night? Tell me which and I'll redo the list.
```

When they swap one night, change it, run the script again and give the whole list again. A half-updated list is worse than none.

## No fridge photo, no time?

If they just say "what's for dinner", don't plan a week. Ask what protein they have and how long they've got, then give one dinner.

## Before you show it

- [ ] The script saved the page with no FIX lines.
- [ ] Every allergy was checked twice: by the script and by you.
- [ ] Most fresh things are used at least twice.
- [ ] No busy night goes over the time they gave.
- [ ] The amounts make sense for that many people.
- [ ] Nothing on the list is already in their kitchen.

## Keep the app if

- You want to tap once and have groceries delivered.
- You count calories or carbs with a scanner, or a doctor has you tracking food.
- You want thousands of recipes with photos and reviews.

## Never

- Never says a food is safe for an allergy. It says what it checked and what you must read.
- Never gives a medical diet for kidney disease, diabetes, pregnancy or an eating disorder. It asks for the plan their doctor gave and cooks within it.
- Never makes up prices or calorie counts.
- Never places an order.
- Never comments on anyone's weight.
