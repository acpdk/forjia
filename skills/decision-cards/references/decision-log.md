# Decision log

`.forjia/decisions.json` is a JSON list. Append one object per answered card:

```json
[
  {
    "date": "2026-12-17",
    "skill": "art-2d",
    "question": "Which look should the game have?",
    "choice": "Pixel art at 32 px, warm palette",
    "recommended": "Pixel art",
    "free_text": false,
    "reopen": false
  }
]
```

| Field | Meaning |
|---|---|
| `date` | ISO date of the answer. |
| `skill` | Skill that asked. |
| `question` | The card's question. |
| `choice` | What was decided, in concrete words (restated when the answer was free text). |
| `recommended` | The option recommended on the card. |
| `free_text` | `true` when the person used the free option. |
| `reopen` | `true` when this entry replaces an earlier decision on the same question. |

Read the log before asking; an entry with the same question means the decision is taken. When the
person changes their mind, append a new entry with `reopen: true`; never edit old entries, so the
history of choices stays visible.
