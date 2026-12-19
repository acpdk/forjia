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
   both. Under the paragraph that names `decision-cards`, say what happens in a one-shot run
   (`collaboration.mode: oneshot` or `phased`): nothing is asked after the kickoff, the recommended option
   is taken and recorded with `"auto": true`, and steps that wait on the person go to a reviewer
   agent or a bot run. The validator checks that the section mentions one-shot runs.
5. `## Workflow`: numbered steps. Each step is an action, not an essay. Give the `forjia` command or
   the script path wherever one exists.
6. `## Defaults`: concrete numbers and choices a professional would start from (timings, budgets,
   ratios, sizes, loudness targets), each with its source when it comes from a published
   reference.
7. `## Depth by scope`: a short table for `jam`, `indie`, `aa`, `aaa` saying what changes.
8. `## Review gate`: the checks that must pass before the work is called done, each verified by an
   artifact (a render, a report, a compiled graph, a log), never by the model's own opinion.
   Give the command that produces the artifact and what a pass looks like.
9. `## Gotchas`: symptom → cause → fix. This is where the mistakes a model makes by default go.
10. `## Explain to the user`: two or three sentences of plain language the agent can adapt to tell
   a non-expert what was done and why it matters, said in the person's language.
11. `## Resources`: each reference and script, with when to read or run it.
12. `## Related skills`: each neighbour and what it owns.
13. `## Sources`: the published references the defaults and rules come from.

## Writing rules

- Imperative, short sentences. Numbered steps for procedures, tables for options.
- Explain the reason behind a rule in one clause instead of using capitals.
- Cut what a capable model already knows; keep what moves it off its defaults: traps, numbers,
  decisions it gets wrong.
- Never invent APIs, numbers or sources. If a value is a convention rather than a published
  figure, say "common practice".
- Version-sensitive facts go in a dated `Last verified` line inside `## Sources`.
- Keep project data out: no personal names, machines, paths or private project details.
- Reference files over 100 lines start with a contents line. References do not link to each other.

## Validation

```bash
forjia skills validate --strict
python -m pytest
```
