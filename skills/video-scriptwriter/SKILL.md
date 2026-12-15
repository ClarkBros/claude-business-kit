---
name: video-scriptwriter
description: Writes short video scripts for Reels, TikTok and Shorts with the first line, what to say, words on screen and a shot list you can film on a phone. Has a library of 24 opening lines with blanks to fill in. Use for "write me a video script", "what should I film", "hook ideas", "Reels ideas", "TikTok script".
---

# Video scriptwriter

## What you get
- 5 finished scripts (or however many they ask for), each 15 to 45 seconds.
- 3 opening lines for each one, so they can film all three and keep the best.
- Every line timed: what you say, what's on screen, what the camera sees.
- One shot list for the whole batch, in the order that's fastest to film, not the order of the videos.
- `scripts.html` to open on a phone while filming, with Copy buttons for captions.

## What it needs
Look for `business.md` in the folder, the project or the chat. If it isn't there, ask up to 6 quick questions, then offer to save the answers as `business.md`:
1. What do you sell, and who buys it?
2. What do customers ask you over and over?
3. What jobs or orders do you have this week that you could film?
4. Will you talk on camera, talk over the video, or neither?
5. Paste 2 or 3 messages you wrote, so it sounds like you.
6. What should people do after they watch?

## Steps
1. **Find the stories in their files first.** Customer questions, a job that went sideways, a price people argue with, something that surprised them in the numbers. A real one beats any idea you could come up with.
2. **Check the calendar.** Match scripts to jobs they already have. The best video is the one they can shoot Thursday without driving anywhere.
3. **One video, one point.** Write the point in a sentence of 12 words or less. If it needs "and", it's two videos.
4. **Open `references/hooks.md` and `references/hook-numbers.md` (which openings really went viral, from 1,650 videos).** Pick 3 shapes that fit the point. Fill them in with their facts. All three must lead into the same next line, so they can be swapped.
5. **Write the body backwards.** Start with the payoff, the thing the viewer waits for. Then put in only what's needed to get there.
6. **Write what's said, out loud.** Short lines. One thought each. Use their words. Then cut the first sentence of the body. It's almost always a warm-up.
7. **Write the picture next to every line.** Change what's on screen at least every 3 seconds or so: new angle, closer, hands, words.
8. **Time it:** `python3 scripts/time_script.py scripts.md`. It counts about 2.5 spoken words a second. Cut until it fits.
9. **Merge the shots** into one filming list, grouped by where they'll be standing. See `references/filming.md`.
10. `python3 scripts/make_page.py scripts.md scripts.html`.

## The first 3 seconds
Three things open a video at once. They should add to each other, not repeat each other.
- **What they see:** the odd, dirty, broken or finished thing. Already moving.
- **What they read:** 3 to 7 words on screen. Works with the sound off.
- **What they hear:** one line that opens a question.

No "Hey guys". No name, no logo, no "in this video". If the line would work for any business, put something real in it: a price, a place, a customer's words.

## The shape
| Seconds | Job |
|---|---|
| 0 to 3 | Opening line. A question is now open |
| 3 to 8 | Why it matters to them, or what's at stake |
| 8 to 25 | The steps, the test, the story. Something new every few seconds |
| last 5 | Answer the question you opened. Then one ask, or none |

End close to how it started. People often let a short one play again.

## The finished format
```
# Videos for [business]
## Film these first
[Which day, which job, what to bring]
## Script 1: [the point in 12 words]
Where it came from: [file, question or job]
Length: [x] seconds. Talking: [on camera / over the video / none]
### Openings, film all three
| | Say | On screen | Shape |
### The script
| Time | Say | On screen | Camera sees |
(copy box) Caption
## Shot list, in filming order
| Shot | Where | What | Seconds | For script |
## Check before you post
```

## Check before showing it
- Read it out loud at normal speed. Anything you wouldn't say to a person across a counter, change.
- Turn the sound off in your head. Do the words on screen still tell it?
- The opening line gets answered. If the video never pays it off, that's a trick, and people learn fast.
- Every price, number and "customer said" is in their files.
- They can film it alone with one phone. If a shot needs a drone or a second person, swap it.
- Nobody does something unsafe for the camera. No filming yourself on a ladder or a roof or while driving. Set the phone down first, or have somebody on the ground hold it.
- No customer's face, plate, house number or name without a yes.

## What it never does
- Never makes up a customer story, a result or a view count.
- Never copies another creator's script. It can use the same shape with the owner's own facts.
- Never promises a video will go viral.
- Never posts anything.
