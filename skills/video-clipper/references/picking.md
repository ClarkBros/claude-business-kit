# Picking clips

Open this when you've read the transcript and you're ready to choose.

## Where good moments hide

Scan for these, in this order:

1. **A number with a story.** "The sign cost $4. The billboard was $2,000 and I got one call."
2. **An opinion people will argue with.** "Stop hiring people with experience."
3. **A mistake and what it cost.**
4. **A low point and the turn.** "I almost quit in my second winter."
5. **Steps someone can use today.** "The first thing you say should be nothing."
6. **A surprising answer to a common question.**

Skip greetings, thank-yous, plans ("we're looking at maybe doing some stuff"), inside jokes, and any answer that ends in "it depends".

## The scorecard

| | 0 | 1 | 2 |
|---|---|---|---|
| **cold_open** First line works cold | Needs the question, or starts with "so, yeah" | Clear but flat | A stranger wants the next line |
| **stands_alone** Makes sense on its own | "He", "that" or "it" points at something earlier | One small gap | Nothing missing |
| **one_idea** One idea | Two topics | One topic with a wander | You can say it in one sentence |
| **payoff** Has a payoff | Trails off | There's a point, but it's soft | Ends on a result, a rule or a laugh |

It needs 6 of 8 and no zeros. If you're unsure between two scores, give the lower one.

## Edges

- Read the first sentence out loud with nothing before it. If you'd say "wait, who?", move the start.
- If the answer only works with the question, start on the question, as long as it's short.
- Stop right after the payoff. One more sentence nearly always makes it weaker.
- If the person takes it back or adds "but" right after, include it or drop the clip.
- Under 20 seconds usually means the setup is missing. Over 60 usually means there are two ideas in it.

## Titles and post captions

- The title says what it's about, the way a person would. "The $4 ad that beat a billboard". No "you won't believe".
- The post caption is one to three short lines. Say the useful part, then ask one thing they can answer.
- Match how the owner writes in `business.md`. No hashtags unless they use them.
- Only facts from the clip. The checker stops numbers that weren't said. You stop everything else.

## picks.json

```json
{
  "clips": [
    {
      "start": "S81",
      "end": "S88",
      "title": "The $4 ad that beat a billboard",
      "post": "If your work is easy to see, put your name next to it.\n\nWhat's the cheapest ad that ever worked for you?",
      "why": "Two real prices side by side make the point without explaining it.",
      "scores": {"cold_open": 2, "stands_alone": 2, "one_idea": 2, "payoff": 2}
    }
  ],
  "passed_on": [
    {"start": "S91", "end": "S97", "why": "Answers with \"it depends\". Nothing to take away."}
  ]
}
```

Extra things a clip can have: `"skip": ["S84"]`, `"fix": [["heard", "Right"]]`, `"frame": "fit"` (or `center`, `left`, `right`), `"pause": 0.8` to leave longer pauses in, and `"tidy": false` to keep every um and repeat.

`passed_on` shows up on the review page. Put in the near misses and the real reason.
