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
  },
  {
    "date": "2026-12-18",
    "skill": "lighting-and-mood",
    "question": "Which mood for level 03?",
    "choice": "Warm key light against blue fog",
    "recommended": "Warm key light",
    "auto": true,
    "reason": "Pillar P1-light-is-life; the brief asks for warm lamp light against storms"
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
| `kickoff` | `true` for a card answered in the one-shot kickoff round (`gamedev-start`). |
| `from_prompt` | `true` for a kickoff answer the opening message gave in so many words; the card was not shown. |
| `inferred` | `true` for a kickoff answer inferred from the opening message or decided from the goal it shows; the card was not shown. Needs a `reason` that quotes the person's words or names the goal. Read back on the start card. |
| `auto` | `true` when the AI took it during a one-shot run without asking. An `auto` question may repeat without `reopen`. The final report lists these so the person can change any. |
| `reason` | Why that option, in one sentence (required in spirit for `auto` entries). |

Read the log before asking; an entry with the same question means the decision is taken. When the
person changes their mind, append a new entry with `reopen: true`; never edit old entries, so the
history of choices stays visible.
