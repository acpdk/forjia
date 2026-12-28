# The record in the brief

`viability` in `.forjia/brief.json` is a list with one row per ask that is not `viable`. `[]` says that
every ask was judged and none carries a limit. `orchestrate.py check-brief` and `init` refuse a brief
without the field, and one where an ask that always carries weight (online play, aaa size, the AAA
look) has no row in `about`.

```json
"viability": [
  {
    "about": "multiplayer",
    "ask": "<their words>",
    "verdict": "conditional",
    "why": "<the one fact the verdict rests on, and where it comes from>",
    "needs": "<what has to be there, and who gives it>",
    "decided": "kept",
    "words": "<the person's answer>"
  }
]
```

| Field | Meaning |
|---|---|
| `about` | The brief's field it touches: `multiplayer`, `scope`, `visual_target`, `levels`, `voice`... or a short name of your own. |
| `ask` | The person's words, translated faithfully to English. |
| `verdict` | `conditional`, `unproven`, `oversized`, `conflicting` or `impossible`. A `viable` ask needs no row, except to say why one that always carries weight is viable here. |
| `why` | One sentence with the fact and its origin: looked up, measured or estimated. |
| `needs` | With `conditional`: what, and who gives it. |
| `test` | With `unproven`: the smallest test, and the result that says no. Make it an early task of the plan or an acceptance row. |
| `instead` | With `oversized`, `conflicting` and `impossible`: the version offered that keeps the goal. |
| `decided` | `kept` (built as asked, knowing the limit), `changed` (the version in `instead`) or `dropped`. An `impossible` ask is never `kept`. |
| `words` | The person's answer to the card, or "You decide the rest". |
| `result` | Filled by the final review of the run: what turned out to be true, with its evidence. |

The final report lists the rows under "What I told you before starting", with their results. When a row
is `changed` or `dropped`, the other fields of the brief already hold the new version.
