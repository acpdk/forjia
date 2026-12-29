# Authoring standard

Every skill follows the [Agent Skills specification](https://agentskills.io/specification) and the
smallest portable subset of it, the same standard used by
[awesome-gamedev-agent-skills](https://github.com/gamedev-skills/awesome-gamedev-agent-skills/blob/main/docs/SKILL-FORMAT.md),
plus the additions below. Skills are written in English, for a language model, not for a person.
Every file a skill tells the agent to write (code, comments, `game.yaml`, the brief, the decision
log, docs, reports, commit messages) is in English too; only the chat and the decision cards use
the person's language (`gamedev-method`, Language).

## Folder

```text
skills/<skill-name>/
├── SKILL.md          # required, under 500 lines (~5,000 tokens)
├── references/       # depth loaded on demand, each linked from SKILL.md with when to read it
├── scripts/          # deterministic helpers (Python 3.10+ stdlib, or a forjia call)
└── assets/           # templates, schemas, engine-side check runners
```

Folders are flat: `skills/<skill-name>/`, never nested by category. The layer is recorded in
`catalog.yaml`.

## Frontmatter

Exactly two fields:

```yaml
---
name: level-design
description: >
  Designs and reviews game levels: player guidance (lighting, leading lines, landmarks,
  breadcrumbs), teaching one mechanic at a time, gating, pacing and environmental storytelling.
  Use when the user asks for a level, map, dungeon, mission layout, "players get lost" or
  "the level is boring". Not for building tilemaps in a tool (use tilemaps) or engine scene
  code (use the engine skill).
---
```

- `name`: lowercase, digits, single hyphens, equal to the folder name, unique in the repository.
- `description`: 300–700 characters, third person, what it does, the words users type, and a
  closing `Not for ...` clause naming the neighbouring skill.

## Body

Use these sections in this order. Omit a section only when it cannot apply.

1. **Title and outcome**: one paragraph saying what the skill delivers.
2. `## When to use`: bullets, then one `**Not this skill:**` line handing off nearby work.
3. `## Inputs`: what to read first (`game.yaml`, project files, earlier outputs, the decision log
   `.forjia/decisions.json`). Decide technical matters the person never sees yourself with the
   defaults below and say what you chose.
4. `## Decision points`: the choices that belong to the person, as a table
   `| Question | Options (recommended first) | Ask when |`. Every row is asked as a decision card
   (`decision-cards`): one question, two to four options with plain consequences, the recommended
   one first, and always a free "Other" option so the person can say exactly what they want.
   Mark a row *Always* when it is asked even with `collaboration.questions: few`. List what
   changes what the player sees, hears or feels, or the project's size, time or money; never
   engine versions, file formats, folder layout or code structure. "Ask when" names a real
   Workflow step. The section names `decision-cards` and holds the table; the validator checks
   both. Open the section with these words, which `decision-cards` and the autonomy contract of
   `game-orchestrator` explain in full: "Decision cards (`decision-cards`). One-shot or phased
   run: ask none; take the option the brief or pillars imply, else the recommended one, and record
   it with `"auto": true`. A reviewer agent or a bot run stands in for the person." Add only what
   is different in this skill. The validator checks that the section mentions one-shot runs.
   Start "Ask when" with *Taste* on a row about what the game looks, sounds or plays like, mark no
   option of it as recommended, and add the *Taste* sentence of the other skills above the table:
   the model then decides from the game, not from the order (`decision-cards`, Taste).
5. `## Workflow`: numbered steps. Each step is an action, not an essay. Give the `forjia` command or
   the script (`forjia run <skill>/<script>.py`, never `python <path>`: the interpreter's name and
   the skills folder change from computer to computer) wherever one exists.
6. `## Defaults`: concrete numbers and choices a professional would start from (timings, budgets,
   ratios, sizes, loudness targets), each with its source when it comes from a published
   reference.
7. `## Depth by scope`: a short table for `jam`, `indie`, `aa`, `aaa` saying what changes.
8. `## Review gate`: the checks that must pass before the work is called done, each verified by an
   artifact (a render, a report, a compiled graph, a log), never by the model's own opinion.
   Give the command that produces the artifact and what a pass looks like.
9. `## Gotchas`: symptom → cause → fix. This is where the mistakes a model makes by default go.
10. `## Resources`: each reference and script, with when to read or run it.
11. `## Related skills`: only a neighbour the body has not named yet, and what it owns. Omit the
   section when "Not this skill" and the workflow already name them all.

The published references behind the defaults and rules go in `references/skill-sources.md`, not in
`SKILL.md`: a worker pays for every word of `SKILL.md` on every task, and needs a source only to
check or update a number. How to tell the person what was done is one rule for every skill
(`gamedev-method`, Answers to the person), so a skill has no section for it unless it must say something special.

## Writing rules

- Imperative, short sentences. Numbered steps for procedures, tables for options.
- Explain the reason behind a rule in one clause instead of using capitals.
- One text for every model: never write a version per vendor or model. State the outcome, the
  limits and the check in full; the work order (`game-orchestrator`) opens or closes the steps by
  the model's tier. Keep an exact sequence only where another order breaks something.
- A rule a script can check becomes a check, and its text shrinks to the command. In a plan, write
  the check as a whole command that `exits 0`, so the plan runs it itself.
- Cut what a capable model already knows; keep what moves it off its defaults: traps, numbers,
  decisions it gets wrong.
- Never invent APIs, numbers or sources. If a value is a convention rather than a published
  figure, say "common practice".
- Version-sensitive facts go in a dated `Last verified` line in
  `references/skill-sources.md`.
- No invented game: templates are blank (`<what to write here>`), and a lesson about games comes
  from a shipped one with its source. Every new game drifts toward the example it reads. A filled
  template that a test needs lives in `tests/fixtures/`.
- A script that reads a file ends like the others: bad input is exit 2 with a message, never a
  traceback (`tests/skills/test_malformed_input.py`).
- Keep project data out: no personal names, machines, paths or private project details.
- `forjia skills read` gives a worker the skill without `When to use`, `Related skills` and the
  `Depth by scope` rows of bigger games. Never put a rule or a step only there.
- Say each rule once. A rule that every task needs lives in the role briefs or in one skill; the
  others name that skill.
- When only some tasks need a part (making a plan, not building to it), put it in a reference and
  open the skill with a table that says who reads it (`game-soul`, `platform-profile`).
- Reference files over 100 lines start with a contents line. References do not link to each other.

## Validation

```bash
forjia skills validate --strict
python -m pytest
```
