# deck.json format

```json
{"accent": "D4181F", "author": "Business name", "slides": [ ... ]}
```
`accent` is one color, six characters. Pick one dark enough to read white text on.

Every slide has `type`, `title`, `notes` (25 words or more). Optional: `source` (small line at the bottom) and `math` (how you worked out a number. It goes into the speaker notes).

| type | Use it for | What else it needs |
|---|---|---|
| `title` | First slide, always | `subtitle` |
| `chart` | Comparing or change over time | `chart`, and `side`: up to 3 short lines |
| `number` | One number that decides it | `number` ("15 of 71"), `label`, `points` (2 or 3) |
| `compare` | Before and after, they say and we say | `left` and `right`, each `{"head": "", "points": []}`. Right is the dark one, so put the winner there |
| `steps` | A plan in order | `steps`: 2 to 5 of `{"head": "", "text": ""}` |
| `table` | Exact numbers people will look up | `rows` (first one is the header), `widths`, `highlight` (first cell of the row to color) |
| `close` | Last slide, always | `ask`, `points` (who does what) |

## Chart
```json
"chart": {"kind": "bar", "labels": ["Roof", "Windows"], "series": [{"name": "Left per hour", "values": [102, 35]}], "format": "$#,##0", "highlight": "Windows"}
```
- `kind`: `bar`, `column` or `line`
- `format`: `$#,##0`, `$#,##0.00`, `#,##0`, or `0%` (for percent, write 0.32 for 32%)
- `highlight`: one label to color
- Up to 3 `series`, up to 12 bars. Lines with more than 5 points label the first, last, highest and lowest.

## Sizes it uses
Titles 28 to 32 (the same on every slide), body 16 to 22, big number up to 130, source line 12. Arial, so it looks the same on every computer.

A full example is in `example/deck-example.json`.
