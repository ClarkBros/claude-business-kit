# What does AI say about you right now?

8 questions, 3 apps, about 20 minutes. Do it before the fixes go live, then once a month.

## Rules that keep it fair

- New chat for every question. Memory off, or a temporary chat, so it doesn't answer from what it knows about you.
- Use the words exactly as written. Change the words and you can't compare months.
- Turn web search on if the app has a switch. Use the same setting each month.
- Don't correct it and don't hint. Write down the first answer.
- Same day for all three apps.

## The questions

`fixes/ai-test.csv` has them with your details filled in. To write them by hand:

1. What is [business name]?
2. Who does [main service] in [city]?
3. Who is a good choice for [second service] near [city], and why?
4. How much does [business name] charge?
5. How much does [main service] cost in [city]?
6. What do customers say about [business name]?
7. What is the phone number and address for [business name]?
8. Is [business name] any good, and what should I know before I hire them?

2, 3 and 5 never name you. Those are the ones new customers ask. The rest show if it has your facts right.

## Scoring each answer

| Column | Score |
|---|---|
| Named you? | 1 if your business is in the answer, 0 if not. For questions that already say your name, 1 only if it knew who you are |
| Facts right? | 2 all right, 1 some right, 0 wrong or nothing |
| Linked to your site? | 1 if your website is a source, 0 if not |
| What it got wrong | Copy the wrong line |
| Who else it named | Their names. Look at what their pages say that yours doesn't |

## Reading it

- **Wrong phone, price or hours:** find where it got that. Open the sources it lists and fix it there.
- **Knows you by name, but not in 2, 3 or 5:** look at the first line, the service pages and the city (checks 4, 6, 8).
- **Doesn't know you at all:** look at the doors (checks 1, 2, 15) and claim the listings.
- **Went up or down by one or two:** answers change from day to day. Look for the same change two months in a row before you believe it.
