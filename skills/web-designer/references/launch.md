# The parts nobody sees, and putting it live

## Title and description
- Title, 25 to 65 characters: service, place, name. `Roof, gutter and window cleaning in Dallas | Dalton`. Not "Home".
- Description, 70 to 160: what, where, one real reason, what to do. Google may swap it. Write it for the person reading results.
- One `h1`. It can be more human than the title.

## Business details for Google (the JSON-LD block)
- Use the closest type: `Plumber`, `Electrician`, `HVACBusiness`, `RoofingContractor`, `HousePainter`, `Locksmith`, `MovingCompany`, `HomeAndConstructionBusiness`, `HairSalon`, `NailSalon`, `DaySpa`, `Dentist`, `Bakery`, `Restaurant`, `CafeOrCoffeeShop`, `AutoRepair`, `ExerciseGym`, `PetStore`, `AccountingService`, `LegalService`. Nothing fits? `LocalBusiness`.
- Name, phone and address must match the page and the Google Business Profile, letter for letter.
- Works from home and goes to customers? Use the town, not the street, and list `areaServed`.
- Has a storefront? Add `streetAddress`, `postalCode` and `openingHours` like `"Tu-Sa 08:00-17:00"`.
- Don't mark up your own star rating. Google doesn't show stars a business gives itself on its own site.

## Share picture
1200 by 630, under about 1 MB, big words. `og:image` must be the full address: `https://yourdomain.com/share.png`. Apps remember old pictures, so if it changes, rename the file.

## Photos
- About 1600 pixels wide, JPG, under 400 KB each.
- Before and after: same spot, same time of day, same angle. Put your foot where it was.
- Take house numbers, plates and faces out unless the person said yes.
- Alt text says what's in the picture. "North side of a shingle roof after washing". Not "roof cleaning Dallas best".

## Privacy page
Edit `templates/privacy.html` so it's true. Name the tools that touch customer details. If you add a pixel, analytics, or a form service later, change the page that day. Some places and some kinds of business have extra rules. If you handle health, money or kids' details, ask a lawyer.

## Putting it live
The folder needs `index.html`, `privacy.html` and `share.png` side by side.
- **No site yet:** a static host that takes a dragged folder is the simplest. Netlify, Cloudflare Pages and GitHub Pages all host plain files. Then connect the domain in that host's settings. Prices and limits change, so check them on the day.
- **Already on Squarespace, Wix or Shopify:** they don't take a whole HTML file as your home page. Either point the domain at a static host, or use this as the plan and rebuild the sections there.
- **WordPress:** your host's file manager can hold it at a path like `/new/`. Test there before it replaces anything.
- Keep a copy of the old site before you change a domain.

## Right after it's live
1. Open it on your own phone, on data, not wifi. Press call. Press text. Send yourself one.
2. Text the link to a friend and look at the picture.
3. Put the address on your Google Business Profile, Facebook page and email signature.
4. Add the site in Google Search Console and ask it to look at the page.
5. Ask five customers for a review that week. Swap the first good one into the reviews spot.

## Checks by hand, if scripts can't run
- [ ] No [brackets] left
- [ ] One h1, title and description the right length
- [ ] Phone matches in the button, the Google details and the bottom of the page
- [ ] Every jump link lands somewhere
- [ ] Narrow window: nothing runs off the side, button shows first
- [ ] Tab key: you can see where you are
- [ ] Photos have alt text
- [ ] Privacy page linked and true
