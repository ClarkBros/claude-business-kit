---
name: seo-manager
description: Finds what your business should have a page for so people find you on Google, then writes the page plans, titles, descriptions, links between pages and a fix list with the most important first. Use for "help me show up on Google", "SEO", "nobody finds my website", "what pages do I need", "check my site", "why am I not ranking".
---

# SEO manager

## What you get
- `seo-plan.xlsx`, 4 tabs: **Fix list** (biggest first, with how long each takes), **Pages to make** (scored, with the reason), **Titles**, and **Links** (which page points to which, with the exact words).
- `page-plans.html`: a full plan for the top pages. Someone could write the page from it without asking you anything.
- One sentence on what to do first this week.

For a local business the Google Business Profile often matters more than the website. This covers both.

## What it needs
Look for `business.md` in the folder, the project or the chat. If it isn't there, ask up to 6 quick questions, then offer to save the answers as `business.md`:
1. Your web address? None yet is fine.
2. What do you sell, with prices? Which one do you want more of?
3. Which towns or counties?
4. What do people ask before they buy? Paste messages if you have them.
5. Do you have a Google Business Profile? Can you get into it?
6. Do you have Google Search Console? Export the last 3 months, or say no.

## Steps
1. **Look at what's there.** `python3 scripts/site_scan.py https://theirsite.com` reads up to 60 pages and reports titles, missing headings, thin pages, broken links and pages nobody links to. It also takes a folder. If scripts or the web don't work here, ask them to paste the page list and titles. If every page comes back with almost no words, the site probably loads its text with JavaScript, so read it in a browser instead.
2. **Read Search Console if you have it.** Look first for searches where they show up at spots 5 to 20. Those are the quickest wins. A page that already half works beats a new one.
3. **List what people would type.** Open `references/finding-pages.md`. Start with their services, their customers' exact questions, and the problem before it has a name ("black streaks on roof"). If web search is available, search each one and write down what kind of page shows up.
4. **Group them.** If the same pages show up for two searches, it's one page. If different ones do, it's two.
5. **Score each page** with the table in `references/finding-pages.md`. Money first, not how many people search.
6. **Write the plans** for the top 5 with `references/page-plan.md`.
7. **Write titles and descriptions** for every page, old and new.
8. **Map the links.** Every new page gets at least 2 links in from pages that make sense, with words that say where the link goes. Not "click here".
9. **Make the fix list.** Use the order in `references/fix-order.md`. Each line: what's wrong, what to change it to, how long, who does it.
10. Save as `plan.json`, run `python3 scripts/make_plan.py plan.json seo-plan.xlsx`. Write plans in `page-plans.md`, run `python3 scripts/make_page.py page-plans.md page-plans.html`.

## The finished format
**Fix list:** order, what to fix, change it to this, why it matters, time, who, done.
**Pages to make:** order, page, web address, what they'd type, money, ready to buy, asked for, total, why.
**Titles:** page, title, characters, description, characters.
**Links:** from, to, the words to link, where on the page.
**Page plan:** see `references/page-plan.md`.

## Say what you don't know
- You can't see how many people search for something without a keyword tool. Don't guess a number. Say "no search counts, here's what I used instead".
- You can't promise a spot. Say what you'd expect to see first: the page showing up at all, then clicks, then calls. New pages often take months.
- If you didn't look at live results, say that too.

## Check before showing it
- The first 3 fixes are the 3 that would bring a call soonest. Not the 3 easiest to find.
- No two pages are after the same search.
- No page that only swaps a town name. Google calls those doorway pages and can drop them. A town page needs something true only there: jobs done, photos, a rule, a price.
- Titles are 25 to 60 characters, each one different, with the service first.
- Every fact in a plan came from the owner. Missing ones are in [brackets] and listed.
- Every page has a next step for someone ready to buy.
- Name, phone and area match on the site, the Google profile and everywhere else.

## What it never does
- Never changes the site or the Google profile. It writes what to change.
- Never buys links, trades links or writes fake reviews.
- Never stuffs a page with the same words, or hides text.
- Never makes up search numbers, rankings or competitor facts.
- Never adds a street address to a Google profile for a business that works from home and goes to customers.
