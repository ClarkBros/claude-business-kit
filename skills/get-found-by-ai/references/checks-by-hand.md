# The 15 checks, by hand

For each one write: Pass, Fix or Couldn't check, plus the words you saw and the page.

**Read these pages:** /robots.txt, /sitemap.xml, the homepage, about, contact, prices, questions, and every service page.

## Can they get in?

**1. AI search bots can get in.** Open /robots.txt. Find the group that names each bot. If no group names it, the `*` group applies. `Disallow: /` means shut out. An `Allow` that is longer or equal wins over a `Disallow`.
- Must be open: OAI-SearchBot, Claude-SearchBot, Claude-User, Googlebot, Bingbot.
- Owner's choice, not scored: GPTBot, ClaudeBot. These are for training.
- No robots.txt at all is a pass.
- A firewall can block bots too, and you can't see that from here. Say so.

**2. No page is hidden by accident.** Look in the page source for `noindex` or `nosnippet` in a robots tag. Thank-you, login and cart pages may be hidden. Home, service, price and contact pages may not. Needs page source.

**3. The sitemap lists the pages that matter.** Try /sitemap.xml, then the `Sitemap:` line in robots.txt. Pass if it opens, has every key page and has no dead links.

**15. Words show up without JavaScript.** Open the page with a tool that doesn't run JavaScript, or use View Page Source. Search for a sentence you can see on screen. Not there means Fix.

## Can they tell what you do?

**4. The first line says what, who and where.** Headline plus the first sentence or two. All three must be there. "Welcome" and "quality you can trust" count for nothing.

**5. Own title and description.** No two pages share one. None are blank. "Home" alone is not a title. Needs page source.

**6. City or service area in plain text.** On the homepage. A map, a picture or "near you" doesn't count. If they sell online, the words "online" or where they ship count.

**7. Prices in text.** One real price, range or "from" price on a page that sells. "$25 off", "insured for $1,000,000" and "call for pricing" don't count.

**8. A page for each service.** Copy their list of services. Find a page whose headline is about each one. Name the ones with none.

**9. Questions answered in the first sentence.** At least 3 real customer questions. Read only the first sentence of each answer. "Great question" and "it depends" are not answers.

## Can they trust it?

**10. Reviews in text.** At least 2, readable on the page, with a name. A picture or a box loaded from another company doesn't count.

**11. Schema matches the page.** Search the source for `application/ld+json`. It needs LocalBusiness (or a type under it, like Plumber) or Organization. The name, phone, street and any rating in it must also be readable on the site. Needs page source.

**12. Name, address, phone the same.** List every version on every page. Different dots, brackets or "St" for "Street" are fine. A different number, street or name isn't. A fax number is fine.

**13. A real person on the about page.** A name someone could ask for. "Our dedicated team of professionals" is not a person.

**14. Current dates.** Look for an old copyright year, an expired offer, last year's prices, and articles with no date. "Since 2011" is fine. An old article with its date on it is fine.

## Score

Count the passes out of 15. Say how many couldn't be checked. Fix in this order: 1, 2, 15, 4, 12, 11, 8, 7, 3, 6, 9, 5, 10, 13, 14.
