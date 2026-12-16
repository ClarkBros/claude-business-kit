# Where should it live?

Answer top to bottom. Stop at the first yes.

1. **Does a tool they already pay for do it?** Their booking app, Square, Google Sheets. If it's 90 percent there, say so. Free and done beats new.
2. **Is it for one person on one device?** One HTML file. (A)
3. **Do customers only send something in?** One HTML file online. (B)
4. **Do two or more people need the same live list?** Small app with a database. (C)
5. **Do customers log in to see their own stuff?** Small app with a database and logins. (C)
6. **Does money move, or does it hold health, legal or kids' information?** Read `security-and-data.md` before anything. Often the answer is a ready-made service, not a build.

## A. One file on this device
- **Good for:** quote calculators, trackers, checklists, price lookups, label makers.
- **Runs on:** any browser, even with no internet.
- **Costs:** nothing.
- **Saves:** in that browser on that device. Around 5 MB, which is thousands of rows but not photos.
- **Backups:** the owner presses the button. Nobody else can.
- **Phones:** opening a saved HTML file on an iPhone is clumsy. For phone use, put the file online like B. The data still stays on the phone.
- **Stops working when:** a second person needs the list.

## B. One file, online, that sends you a message
- **Good for:** booking requests, intake forms, quote requests, RSVPs.
- **How it gets to you:** the page writes a text or email on the customer's phone and they press send. No server. The owner pastes the message into their own list. That's how `booking-request.html` works.
- **Or:** a form service that emails you each entry. Easier for the owner. The customer's details then sit with that company, so it goes on the privacy page.
- **Or:** link to the booking tool they already use.
- **Costs:** plain file hosting is often free. A web address is usually 10 to 20 dollars a year.
- **Where:** Cloudflare Pages, Netlify and GitHub Pages all host plain files. Read the plan rules first. Some free plans, like Vercel's Hobby plan, are for personal use, not a business.
- **Limit:** the page can't know what's already booked. So it's a request, not a booking. Say that on the page.

## C. Small app with a database and logins
- **Good for:** customer portals, crew job boards, shared stock, anything with "everyone sees the same thing".
- **A setup that works:** a hosted database with logins built in (Supabase and Firebase are two), and pages on a normal host. Let the service handle passwords, resets and emails.
- **Costs:** you can often start free. For a real business, plan on roughly 25 to 50 dollars a month for a paid database plan and hosting. Prices change. Open the price page that day and write the real number in the plan.
- **Free database plans have a catch.** Some pause when nobody uses them for about a week, and some don't include backups. Fine for trying it. Not fine for the only copy of your customer list.
- **Backups:** paid plans usually make daily copies and keep them for a limited time. Check how long. Also save a spreadsheet copy every month, somewhere else. Try bringing one back before you trust it.
- **Takes:** more than one sitting. Same session: the screens working with sample data. Next: accounts in the owner's name, the database, logins, the two-person test, then going live.
- **Accounts go in the owner's name and email,** never yours. With two-step sign-in turned on.

### Build order for C
1. Make it work as one file with sample data. Let them press it. Change the cheap version, not the expensive one.
2. Write the tables down: what each row is, who owns it, who can see it.
3. Turn on row rules for every table before any data goes in. "Only the owner of the row can read it" is the starting point.
4. Logins by email link or by a big company's sign-in. No password box of your own.
5. Every rule gets checked on the server. Hiding a button isn't a rule.
6. Do the two-person test. Then put it online.

## Moving from A to C later
The backup file holds everything. Keep the field names the same and it loads straight in. That's another reason to start small.
