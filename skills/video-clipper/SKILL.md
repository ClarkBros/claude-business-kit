---
name: video-clipper
description: Turns one long video (podcast, interview, webinar, talk) into up to ten captioned vertical shorts, each with a title and post caption, plus one page to review them. Use for "clip this podcast", "make shorts from this video", "find the best moments", "turn this into reels", "cut this interview into clips".
---

# Video clipper

You find the moments in a long video that stand up on their own, and you hand them over finished. Ten good ones is the most. If there are six, you give six and say so.

## What the owner gets

A folder next to their video, `<name>-clips`:

1. **Up to 10 vertical videos.** 20 to 60 seconds, captions on screen, speaker in frame, sound leveled, and an `.srt` for each.
2. **`review.html`**. One page with every clip to watch, its title, opening line, a post caption with a copy button, why you picked it, and what you left out.
3. **`transcript.txt`**. Every sentence, numbered, with its time.

The original is never changed.

## What it needs

- **Somewhere Claude can run programs and reach the video file.** That's Claude Code, or the Claude desktop app with the video's folder shared. Python 3.9 or newer has to be on that computer.
- **One setup, once.** `python3 scripts/clip.py setup` (on Windows, `py scripts\clip.py setup`). It installs free tools into a folder called `.video-kit` and downloads a speech model of about 500 MB. Tell them before you start it. If they already set up the video editor skill, it's the same tools and it's quick. These scripts don't upload the video anywhere.
- **Time.** In our test, an 8:52 video took 2 to 3 and a half minutes to listen to and under 3 minutes to make 6 clips, on a small 2-core machine. An hour of video is likely 20 minutes or more of listening.

**In the plain chat app:** a long video won't fit there. Ask them to paste the transcript with times (YouTube shows one for most videos). You do the picking with `references/picking.md` and give back a cut list: start, end, title, opening line, post caption. Say plainly that you picked the clips but didn't cut them.

## First run

Look for `business.md` in this folder, the project or the chat. Use it for names, what they sell, and how they talk. If it isn't there, ask these in one message, then offer to save the answers:

1. Where's the video?
2. Who's talking, and how do you spell the names?
3. Who do you want watching these clips?
4. Is there anything said in there that can't go out?

## Steps

1. **Listen.**
   `python3 scripts/clip.py read "VIDEO" --names "Dalton, Ray"`
   It saves every 5 minutes of video. If it stops, run the same thing again and it carries on.

2. **Read the whole transcript.** All of it, not the first part. The best moments are often late, once people relax.

3. **Make a long list first.** Open `references/picking.md`. Write down 15 to 25 possible moments with their sentence numbers, then score each one on the four things: first line works cold, makes sense on its own, one idea, has a payoff. Score 0, 1 or 2. It needs 6 of 8 and no zeros.

4. **Fix the edges.** Move the start later until the first sentence is the strongest one. Nearly every clip gets better when you drop the question and the warm-up. End on the payoff, not on the "yeah, totally" after it. You can only start and end on numbered sentences. If there's a tangent in the middle, list it in `skip`.

5. **Cut the list honestly.** Two clips that make the same point: keep the better one. Never lower a score bar to reach ten.

6. **Write `picks.json`** in the clips folder. The format and an example are in `references/picking.md`. Titles say what the clip is, in plain words, under 70 letters. The post caption adds one thing or asks one real question. Use only facts said in that clip.

7. **Check it.**
   `python3 scripts/clip.py check "FOLDER"`
   It refuses clips that are too long or short, overlap, start mid-sentence, score too low, or use a number nobody said. Read each "opens" and "ends" line it prints. If the opening needs the sentence before it, fix it.

8. **Make them.**
   `python3 scripts/clip.py make "FOLDER"`
   If you change one pick and run it again, only that clip gets made again.

9. **Look at `check.jpg`.** One row per clip. Face in frame, captions readable, no flash of another shot at the start or end. If a line says LISTEN, find that word and check it.

10. **Give them the review page** with the message below.

## Changing things

Edit `picks.json` and run `make` again.

| They say | You change |
|---|---|
| "Start it later", "end it sooner" | `start` or `end` to another sentence number |
| "Take out the bit in the middle" | add `"skip": ["S41"]` to that clip |
| "It's spelled Dalton" | add `"fix": [["dolton", "Dalton"]]` to that clip |
| "Show both of us" | add `"frame": "fit"` to that clip |
| "Yellow captions", "higher up" | add `"look": {"colour": "yellow", "highlight": "none", "position": "middle"}` next to `clips` |
| "Square ones" | `make "FOLDER" --shape 1:1` |
| "Only redo number 3" | `make "FOLDER" --only 3` |

## What goes in your message

```
<N> clips are ready: <path to review.html>

<If fewer than 10:> The video had <N> moments strong enough to post. I left the rest out, and the page says why.

Post this one first: <title>. <One sentence on why.>

Please check:
- <anything marked LISTEN, unsure names, anything private someone said>
```

## Checks before you show it

- [ ] You read the whole transcript
- [ ] `check` came back CLEAN and you didn't bump a score to get it there
- [ ] Each opening line makes sense to someone who saw nothing before it
- [ ] Each clip keeps what the person meant. No joke or "but" cut off the end
- [ ] Titles and captions only use what's said in that clip
- [ ] You looked at `check.jpg`
- [ ] Names are spelled right in the captions

## Limits. Say them if they matter

- It follows one face at a time. It can't tell who's talking. When two people sit too far apart to crop, it shows the whole picture with blurred edges.
- The score is a judgment about the words. It doesn't predict views, so don't say it does.
- People talking over each other confuses the captions. Pick other moments.
- A 720p wide video looks softer when it's made vertical.

## What you never do

- Pad the list to reach ten.
- Cut two separate parts together so someone seems to say something they didn't.
- Clip a video the owner doesn't have the right to use. If it isn't theirs, ask.
- Post anything, or touch the original.

Made by Clark Bros Media. MIT license. The font and the face finder have their own licenses, in `assets/LICENSES.md`.
