---
name: game-sheet-template
description: >
  Fills the game sheet, the one page of rules every agent reads before working on a specific
  game: what it is and for whom, 2 to 4 pillars in priority order, guarantees linked to tests,
  zones, reference hardware, phases with exit criteria, metrics and decisions reserved for the
  person, plus an optional project skill named after the game. Use after gamedev-start, when
  pillars or guarantees change, or for "write the project rules". Not for the general method
  (use gamedev-method) or a design document (use game-docs).
---

# Game sheet

Produce `docs/game-sheet.md`: the rules this particular game is built by, filled from
`game.yaml` and the person's answers, complete enough that a fresh agent can work on the game
without asking what matters. The sheet overrides `gamedev-method` where they differ; the
person's words override both.

## When to use

- Right after `gamedev-start` for indie, aa and aaa scope (jam: the one-page pitch only).
- A milestone starts and its exit criteria must be written.
- Pillars, guarantees, zones or reference hardware change.
- An existing project has no sheet: propose one from what the repository shows and ask the
  person to confirm the pillars.

**Not this skill:** how changes are made and reviewed (`gamedev-method`), the design document
and feature notes (`game-docs`), choosing pillars through design exercises (`design-pillars`),
milestone planning and cutting (`scope-and-milestones`).

## Inputs

- `game.yaml`: name, pitch, scope, targets, engine, milestone, budgets.
- The interview answers from `gamedev-start`, especially the references the person loves.
- The engine project layout (for zones and shared files) and `docs/debt.md` if it exists.
- `.forjia/decisions.json`: choices already taken. Ask the cards in Decision points that are not
  recorded there; propose answers first so the person confirms or corrects. In a one-shot run,
  take the answers from `.forjia/brief.json` and confirm nothing.

## Decision points

Ask each as a decision card (`decision-cards`): the options below, recommended first, and always a
free "Other" option.

In a one-shot run (`collaboration.mode: oneshot` or `phased`) ask none of these: take the option the
brief or the pillars imply, else the recommended one, and record it with `"auto": true`.
Any step that waits on the person (a confirmation, a listen or play test, a second
reviewer) is done by a fresh reviewer agent or a bot run instead (autonomy contract in
`game-orchestrator`).

| Question | Options (recommended first) | Ask when |
|---|---|---|
| Which qualities must the game never sacrifice, in order? | 2–3 ordered sets of 2–4 pillars built from their pitch and references, the closest fit first | *Always*, at step 3 |
| What must never happen to a player? | Losing progress (recommended for any game that saves) / a crash or freeze mid-session / stutter in the busiest moment | At step 4 |
| Which computer must the game run well on? | Your own computer (recommended for indie) / your computer plus an older, cheaper one (minimum spec, from aa up) / a device you name, like a handheld or a phone | At step 6 |
| Which decisions stay yours only? | The default list in the template (recommended) / the defaults plus story, art or prices / fewer: let the AI decide more | At step 9 |
| Add a small project skill so every AI tool reads this sheet automatically? | Yes (agents follow your rules without being told) / no, the sheet in `docs/` is enough | At step 11 |

## Workflow

1. **Copy the template.** `assets/game-sheet.md` → `docs/game-sheet.md` in the game repository.
2. **What and for whom**: two lines from `game.pitch` and the audience the person described.
3. **Pillars**: propose 2–4 qualities no decision may lower, ordered (common game pillars:
   smoothness, safe saves, fun of the core verb, portability, accessibility, a specific feeling
   from their references). Use `design-pillars` for the experiential pillars. Ask the pillars
   card (Decision points); earlier wins when two clash.
4. **Guarantees**: turn "must never happen" into testable sentences
   (see [guarantee catalogue](references/guarantees.md)); ask the never-happen card first. Each row links test files or says
   `Planned: D-NNN` / `Not tested: D-NNN` with a row in `docs/debt.md`.
5. **Zones and shared files** from the engine project's folders. A zone is a part that can move
   forward without touching others; shared files are those every zone edits.
6. **Reference hardware**: ask the hardware card, then write the person's machines and, from aa
   up, a minimum-spec machine. Add
   reference seeds and a benchmark scene with a camera path for captures and performance.
7. **Phases**: one row per milestone from `scope-and-milestones`, with exit criteria for at
   least the current one, written as checks someone can verify.
8. **Metrics**: 3–5 numbers that never change meaning (worst 1 % frame time, critical debt rows,
   guarantees without tests, PR lead time).
9. **Documents and reserved decisions**: ask the reserved-decisions card.
10. **Check**: `python scripts/check_sheet.py docs/game-sheet.md --scope SCOPE --repo . --debt docs/debt.md`.
11. **Optional project skill**: ask the project-skill card; on yes, copy `assets/method-skill.md` to the agent's project skills
    folder as `GAMENAME-method/SKILL.md` (for example `.agents/skills/lantern-keeper-method/`),
    replacing `GAME` with the game's name, so agents load the sheet automatically.
12. **Show the person** the pillars, guarantees and reserved decisions in plain words; record
    their confirmation in the PR.

## Defaults

| Item | Default | Source |
|---|---|---|
| Location | `docs/game-sheet.md`, English, in the game repository | this method |
| Pillars | 2–4, ordered | common practice |
| Guarantees, every game with saves | no crash on tampered saves; interrupted save never loses the previous one; round trip; old versions load | `gamedev-method` saves reference |
| Guarantees, long sessions | memory stable after warm-up over a soak run | common practice |
| Guarantee, performance | worst 1 % frame time within budget on reference hardware | common practice |
| Reference hardware | indie: the person's machine; aa/aaa: minimum and recommended specs | common practice |
| Metrics | 3–5, unchanged across the project | common practice |
| Status file | `docs/status.md`, under 2 KB, read first by every agent | common practice (token economy) |

## Depth by scope

| Scope | What changes |
|---|---|
| jam | No sheet: a one-page pitch (what, for whom, one pillar, the jam's rules). `--scope jam` checks only what and pillars. |
| indie | Full sheet; guarantees for saves and crashes at least; one reference machine. |
| aa | Full sheet; minimum and recommended hardware; frame budget split by zone; reviewed every milestone. |
| aaa | As aa, plus per-platform reference hardware (each console devkit target), certification requirements tracked as guarantees, sheet changes approved in writing by the person. |

## Review gate

| Check | Command | Pass |
|---|---|---|
| Complete | `python scripts/check_sheet.py docs/game-sheet.md --scope SCOPE` | exit 0 |
| Guarantees linked | same command with `--repo . --debt docs/debt.md` | every test file exists; every debt ID exists |
| Debt list valid | `python <skills>/gamedev-method/scripts/check_debt.py docs/debt.md` | exit 0 |
| Person confirmed | PR or conversation shows their confirmation of pillars and reserved decisions | present |

## Gotchas

- **Pillars that are features** ("crafting", "open world") → they cannot settle conflicts →
  pillars are qualities ("calm tension", "smoothness").
- **Six pillars** → nothing is a priority → keep 2–4, ordered.
- **Guarantees as wishes** ("saves are robust") → untestable → write the failure that must never
  happen and the test that tries it.
- **Guarantee rows with no tests and no debt** → silent gap → `Planned: D-NNN` with a real row.
- **Reference hardware "a good PC"** → no baseline → exact CPU, GPU, RAM, OS and target fps.
- **Exit criteria "polished"** → nobody can check it → numbers, counts, or a playtest result.
- **Copying the example's numbers** → wrong targets → derive from this game's targets and scope.

## Explain to the user

"I wrote a one-page rulebook for your game: the three qualities we will never sacrifice, in
order, the things that must never happen to a player (like losing a save), and how we will know
each stage is finished. Every AI that works on the game reads it first, so decisions stay
consistent with what you want."

## Resources

- [game sheet template](assets/game-sheet.md): copy at step 1.
- [worked example](references/example-sheet.md): a fictional indie game; read before step 3 to calibrate detail.
- [guarantee catalogue](references/guarantees.md): guarantees by game type with the test that proves each. Read at step 4.
- [project skill template](assets/method-skill.md): optional step 11.
- `scripts/check_sheet.py`: completeness and links. `--help`, `--json`; exit 0 complete, 1 problems, 2 bad input.

## Related skills

- `gamedev-method`: the general method the sheet specialises.
- `design-pillars`: finding experiential pillars.
- `scope-and-milestones`: phases and exit criteria.
- `gamedev-start`: the answers this sheet starts from.
- Upstream `game-docs`: the GDD and feature notes.
- `decision-cards`: how every question here is asked.

## Sources

- Derived from the method in `gamedev-method` (pillars, guarantees linked to tests, zones,
  reference environment, phases with exit criteria, fixed metrics).
- Last verified: 2026-12.
