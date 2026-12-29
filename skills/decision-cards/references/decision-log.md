# Decision log

`.forjia/decisions.json` is a JSON list. Append one object per answered card:

```json
[
  {
    "date": "2026-12-17",
    "skill": "art-2d",
    "question": "Which look should the game have?",
    "choice": "<the option taken, in concrete words>",
    "recommended": "<the recommended option>",
    "free_text": false,
    "reopen": false
  },
  {
    "date": "2026-12-18",
    "skill": "lighting-and-mood",
    "question": "Which mood for level 03?",
    "choice": "<the option taken>",
    "recommended": "<the recommended option>",
    "auto": true,
    "reason": "The brief asks for '<their words>'"
  }
]
```

| Field | Meaning |
|---|---|
| `date` | ISO date of the answer. |
| `skill` | Skill that asked. |
| `question` | The card's question. |
| `choice` | What was decided, in concrete words (restated when the answer was free text). |
| `recommended` | The option recommended on the card; left out when there was none, as on a *Taste* row in a one-shot run. |
| `free_text` | `true` when the person used the free option. |
| `reopen` | `true` when this entry replaces an earlier decision on the same question. |
| `kickoff` | `true` for a card answered in the one-shot kickoff round (`gamedev-start`). |
| `from_prompt` | `true` for a kickoff answer the opening message gave in so many words; the card was not shown. |
| `inferred` | `true` for a kickoff answer inferred from the opening message or decided from the goal it shows; the card was not shown. Needs a `reason` that quotes the person's words or names the goal. Read back on the start card. |
| `auto` | `true` when the AI took it during a one-shot run without asking. One that changes an earlier `auto` choice carries `reopen`. The final report lists these so the person can change any. |
| `said` | `true` when the person said it in the chat and no card was shown. `reason` holds their words. |
| `task` | The plan task it is about; `orchestrate.py` writes it on what a worker decides. Left out when it holds for the whole game. |
| `reason` | Why that option, in one sentence (expected in `auto` entries; the task gate refuses a worker's decision without it). On a *Taste* row it quotes the words of the game it comes from. |

Read the log before asking; an entry with the same question means the decision is taken. When the
person changes their mind, append a new entry with `reopen: true`; never edit old entries, so the
history of choices stays visible.

Read the log with `forjia project context`: it leaves out what is no longer in force. If you open the
file itself, apply the same rules:

- An entry with `reopen: true` replaces the earlier ones on the same question. With `task`, only
  those of that task.
- An answer of the person (any entry without `auto`) stands against every `auto` entry on the same
  question, older or newer. Only the person changes it.
