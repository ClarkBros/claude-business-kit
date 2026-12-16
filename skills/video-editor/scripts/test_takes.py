#!/usr/bin/env python3
"""Quick check of the repeat finder. Run: python3 test_takes.py"""
import media as m


def words(text):
    """'/' is a one second pause."""
    t, out = 0.0, []
    for x in text.split():
        if x == "/":
            t += 1
            continue
        out.append({"w": x, "s": t, "e": t + 0.25, "p": 0.9, "i": len(out)})
        t += 0.3
    return out


CASES = [
    ("We clean the roof / We clean the roof and the gutters.", "We clean the roof and the gutters."),
    ("This is the best soap we have. / This is the best soap we have. / Buy some.", "This is the best soap we have. Buy some."),
    ("We start at the top and work down. / Sorry, let me say that again. / We start at the top, then work down.", "We start at the top, then work down."),
    ("We start at the top and work down. / We start at the", "We start at the top and work down."),
    ("You don't need more leads. You don't need more ads. You need a follow up.", "You don't need more leads. You don't need more ads. You need a follow up."),
    ("Location, location, location. That matters.", "Location, location, location. That matters."),
    ("I I want the the same one.", "I want the same one."),
    ("It was very very cold. Um, we left.", "It was very very cold. we left."),
    ("First we rinse. Then we soap / First we rinse. Then we soap the wall. / Then we wait.", "First we rinse. Then we soap the wall. Then we wait."),
    ("I'm sorry about the noise in this video today. Let's go.", "I'm sorry about the noise in this video today. Let's go."),
    ("The price is three hundred dollars. / The price / The price is three hundred dollars.", "The price is three hundred dollars."),
]
bad = 0
for text, want in CASES:
    w = words(text)
    gone = {i for c in m.find_takes(w)[0] for i in range(c["from"], c["to"])}
    got = " ".join(x["w"] for x in w if x["i"] not in gone)
    if got != want:
        bad += 1
        print("WRONG:", text, "\n   got:", got)
print("all good" if not bad else f"{bad} wrong")
raise SystemExit(bool(bad))
