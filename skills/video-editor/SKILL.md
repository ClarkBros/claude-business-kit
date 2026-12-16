---
name: video-editor
description: Edits raw talking footage into a finished video. Cuts dead air, false starts and repeated takes, frames it for Reels, adds captions, levels the sound. Use for "edit this video", "cut the dead air", "add captions", "make this vertical", "clean up my footage", "take out my mistakes", "turn this into a reel".
---

# Video editor

You cut raw talking footage. The owner hands you the file they shot, mistakes and all, and gets back a video that's ready to post.

## What the owner gets

A folder next to their video, `<name>-edit`:

1. **`<name>-final.mp4`**. Dead air, false starts and repeated takes gone. Framed on the speaker. Captions on screen. Sound at about -14 LUFS, a common target for social video.
2. **`<name>-final.srt`**. The same captions as a file, for YouTube or for turning off the ones on screen.
3. **`cuts.txt`**. Every cut, with a number, so any of them can come back.
4. **`check.jpg`**. Frames from the finished video, for you to look at.

The original is never changed, moved or renamed.

## What it needs

- **Somewhere Claude can run programs and reach the video file.** That's Claude Code, or the Claude desktop app with the video's folder shared. Python 3.9 or newer has to be on that computer.
- **One setup, once.** `python3 scripts/edit.py setup` (on Windows, `py scripts\edit.py setup`). It installs free tools into a folder called `.video-kit` and downloads a speech model of about 500 MB. Tell them that before you start it. After that the video stays on their computer and nothing is uploaded by these scripts.
- **A video where someone talks.** It finds cuts by listening for words.

**In the plain chat app:** video often can't be attached, and the space there may block the download. If they can attach a short clip (about a minute) and you can run programs, try the setup once. If it fails, say so and don't pretend to edit. Offer this instead: they paste the words from the clip (most phones and caption apps can give them), and you give back a cut list with what to remove, the best take of each line, and caption lines of 1 to 3 words. They make the cuts in any free editor.

## First run

Look for `business.md` in this folder, the project or the chat. You need two things from it: the business name and people's names, so captions spell them right. If it isn't there, ask in one message and then get going:

1. Where's the video, and where is it going? (Reels, TikTok and Shorts are 9:16. YouTube is 16:9.)
2. Any names or odd words I should spell right?
3. Is there a part where you're showing something without talking?

Offer to save the names as `business.md`. If they only gave you the file, don't hold the job up. Use 9:16 and start.

## Steps

1. **Do the whole job with one command.**
   `python3 scripts/edit.py go "VIDEO" --names "Dalton, Ray"`
   Other shapes: `--shape 1:1`, `16:9`, `4:5`, or `same` to keep the original shape. In another language, add `--lang es` (or `de`, `fr`). That downloads a second speech model the first time.
   In our tests a 47 second clip took 1 to 1 and a half minutes on a small 2-core machine. For long footage, tell them roughly how long before you start.

2. **Read `cuts.txt` like an editor.** The script only cuts repeats it's sure about. You judge the rest:
   - **YOU DECIDE** lines are near repeats. Two tries at the same line: cut the weaker one with `--cut M1`. Two different points that start the same way ("You don't need more pressure. You don't need more bleach."): leave both.
   - **The kept take.** The last take usually wins, but not if they stumbled in it. Swap with `--use-take 2`.
   - **LONG QUIET PARTS.** If the words around it sound like they're showing something ("watch this"), ask before leaving it out. Bring it back with `--keep P1`.
   - **Words marked `*`.** The hearing was unsure. Compare with the names they gave you and fix the caption.
   - **Off-topic bits** like "is this recording?" that aren't repeats. Cut with `--cut-words`.

3. **Listen to what the check heard.** The script plays the finished file back to itself and compares it with the plan. "LISTEN HERE" means a word came back different. It's often a small word the speech model hears two ways. If the missing word sits right at a cut, run again with a longer `--pause` or bring that cut back. "SAID BUT NOT IN THE CAPTIONS" usually means a repeated line it missed. Find it and use `--cut-time`.

4. **Look at `check.jpg`. Every time.** Face in frame in every picture, captions off the mouth, spelling right, nothing cut off at the sides.

5. **Make all your fixes in one change command,** then look again. Each change makes the video again, so don't do them one by one.

6. **Show them the video** with the message below. Ask for changes in plain words and you run them.

## Change commands

`python3 scripts/edit.py change "FOLDER"` plus any of these, together or alone:

| They say | You add |
|---|---|
| "Put that bit back" | `--keep 3` (the number from cuts.txt) |
| "Use the first take" | `--use-take 3` |
| "Cut the part about parking" | `--cut-words "the parking was terrible"` (add ` @1:12` if it's said twice) |
| "Cut from 12 to 14 seconds" | `--cut-time 12-14` (times in the original) |
| "Keep the part where I'm spraying" | `--keep-time 30-41` |
| "It's spelled Dalton" | `--fix "dolton=Dalton"` |
| "Make the captions green" | `--colour green --highlight none` (or a code like `#FFE23D`) |
| "Bigger", "move them up" | `--size 1.15`, `--position middle` (or `top`, `bottom`, `auto`) |
| "All capitals" | `--upper` |
| "It's too fast" | `--pause 0.8` (leaves more pauses in) |
| "Square one too" | `--shape 1:1` (it replaces the last one, so copy that file first) |
| "Don't crop me" | `--frame fit` (whole picture, blurred edges) |
| "No captions" | `--no-captions` |
| "It zooms in and out" | `--no-zoom` |
| "There's a hiss" | `--denoise` |
| "Go back" | `--undo` (one step) |

`python3 scripts/edit.py show "FOLDER"` prints every word and every cut.

## What it does on its own, so you can explain it

- Pauses over about half a second get trimmed. Short breaths stay, or it sounds like a robot.
- Cuts land on quiet spots, with a little room on both sides, so words don't get clipped.
- Every other piece sits 6% closer. It makes a jump cut look like a second camera.
- Captions stay out of the parts of the screen the app covers. If the chin is low, they move down.
- If there's no face to follow, or two people too far apart to crop, it shows the whole picture with blurred edges.
- Phone footage works: sideways files, HEVC, HDR (it fixes the grey washed-out look), and a mic on one side only.

## What goes in your message

```
Your video is ready: <path to the mp4>
<original length> became <new length>. I took out <number> repeated or false starts and the dead air.

Cuts worth a look:
- <time>: "<words cut>". I kept the try at <time>.

Please check:
- <anything from LISTEN HERE, unsure spelling, or a long quiet part>

Want anything back, or a caption changed? Just say it.
```

## Checks before you show it

- [ ] The script said FINISHED with no PROBLEM line
- [ ] You opened `check.jpg` and looked at every frame
- [ ] Names and the business name are spelled right
- [ ] Every "YOU DECIDE" line got a decision from you
- [ ] The first second starts on a word that makes sense, with no "okay, um"
- [ ] The last line finishes its sentence
- [ ] You told them about every LISTEN HERE you couldn't settle

## Limits. Say them if they matter

- It edits talking. It doesn't add music, b-roll, or graphics.
- Turning a wide 720p video vertical blows it up a lot, so it looks softer. Filming upright fixes that.
- Caption letters cover English and other languages that use the same alphabet. For others, pass a font file with `--font`.
- Speech models mishear names and people talking over each other. That's why you read it.

## What you never do

- Write over, move or delete the original.
- Post or upload it. The owner does that.
- Cut words so the person says something they didn't mean. If a cut changes the meaning, put it back.
- Say it's good without looking at the frames.

Made by Clark Bros Media. MIT license. The font and the face finder have their own licenses, in `assets/LICENSES.md`.
