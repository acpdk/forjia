---
name: scope-and-milestones
description: >
  Sizes a game to its scope tier (jam, indie, aa, aaa) and runs it through milestones
  (concept, prototype, vertical slice, alpha, beta, release) with written exit criteria,
  a risk list, budgets and feature cuts decided by pillar, then moves game.yaml to the next
  milestone. Use for "how big should this be", "plan the project", "are we ready for alpha",
  "we are behind, what do we cut" or a milestone review. Not for a timed jam schedule (use
  game-jam) or the list of individual assets (use asset-production-plan).
---

# Scope and milestones

Keep the game the size the person can finish, and make progress measurable. The outcome is a
milestone plan in `docs/milestones.md` with exit criteria per milestone, a risk list, cuts
recorded by pillar, and `game.yaml` `milestone` moved forward only when the current criteria pass.

## When to use

- After `gamedev-start`, to plan from concept to release.
- At the start of every milestone (write its exit criteria) and at its end (review and move on).
- The project is late, over budget, or the person adds features faster than they ship.
- The person asks whether the game is "AAA-ready" or how long it will take.

**Not this skill:** jam deadlines and submission (`game-jam`), a throwaway test of one mechanic
(`prototype-fast`), the asset to-do list (`asset-production-plan`), shipping steps
(`release-checklist`), how each change is built (`gamedev-method`).

## Inputs

- `game.yaml`: `scope`, `milestone`, `targets`, `budgets`, `multiplayer`.
- The game sheet (pillars order, phases) and `docs/debt.md`.
- The person's available time and team (interview question 10 in `gamedev-start`).
- `.forjia/decisions.json`: choices already taken. Ask the cards in Decision points that are not
  recorded there; decide the rest.

## Scope tiers

| Tier | Typical team / time | Documents | Review gates | Testing |
|---|---|---|---|---|
| jam | 1 person, days | One-page pitch | Gates marked *always* | Play it |
| indie | 1–5 people, months | Short GDD, asset list | All gates of the skills in use | Unit tests on logic, playtests each milestone |
| aa | 5–50 people, 1–2 years | GDD per pillar, bibles for story and art | All gates, second reviewer for story and art | CI per engine, performance budgets enforced |
| aaa | 50+ people, years | Full documentation set, milestone reviews | All gates, external reviewers | Full CI, soak tests, platform certification |

An AI does not build a AAA game in one session. AAA scope means the skills apply in full depth,
milestone by milestone, with the person making the vision decisions. Explain the tier in plain
words and confirm it: most first games are jam or indie, and a small team that wants online
multiplayer or an open world should plan one tier up.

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
| How big should this game be? | The tier that fits your time and team from the table (recommended) / one tier smaller: finish sooner, fewer features / one tier larger: more content, months longer | *Always*, at step 1 |
| Is there a date the game must be ready by? | No fixed date: move on when each milestone's checks pass (recommended for a first game) / a fixed date: we cut features to fit / an event date, like a festival or a store sale | At step 1 |
| Which features must be in the first release? | The core action and features of your top pillar only (recommended: finishable) / those plus one or two favourites / everything on the list (longer, more risk) | At step 5 |
| A milestone check failed: what now? | Fix it before moving on (recommended) / move on and record the gap as debt with the milestone that fixes it / drop the check if it no longer matters to the game | At step 8 when a criterion fails |
| We are behind: what gives? | Cut the features that serve no top pillar (recommended: quality stays) / move the date / drop to a smaller tier | *Always*, at step 9 |

## Workflow

1. **Confirm the tier**: ask the size card (Decision points) with the table above and the
   person's time and team. Then ask the deadline card.
2. **Write the plan.** Copy [milestone plan](assets/milestone-plan.md) to `docs/milestones.md`.
   Fill each milestone's exit criteria from [milestones](references/milestones.md), adapted to the
   game. Criteria are checks with an artifact (a build, a capture, a test, a playtest result).
3. **Risk list.** Copy [risk list](assets/risk-list.md) into the plan; name the top 5 risks
   (technical, content, design, people, platform) with the milestone that retires each.
   The prototype answers the biggest design risk; the vertical slice the biggest production risk.
4. **Budgets.** Set starting `budgets` in `game.yaml` (see Defaults), then refine with
   `performance-budgets` once the vertical slice is measured.
5. **Feature list by pillar.** Ask the first-release features card. Every feature names the pillar it serves. Features that serve no
   pillar are cut first. See [cutting](references/cutting.md).
6. **Run the milestone.** Work proceeds through `gamedev-method`. Keep `docs/status.md` current.
7. **Review at the end.** Check each exit criterion with its artifact; run
   `python <skills>/gamedev-method/scripts/check_debt.py docs/debt.md --closing CURRENT`;
   play the build (or ask the person to) with a concrete task; from vertical slice on, run
   `playtesting` with people outside the project. In a one-shot run the review is a checkpoint,
   not a pause: `game-orchestrator` moves the milestone when every task of the phase is done
   and reviewed, bot playtests replace people, and the run continues.
8. **Move on.** Only when the review passes (if a criterion fails, ask the failed-review card):
   `python scripts/set_milestone.py --to NEXT --dry-run`, then without `--dry-run`, then
   `forjia project validate`. Write the next milestone's exit criteria before starting it.
9. **Late or over scope?** Ask the behind-schedule card: cutting by pillar (step 5) first, with
   the features it would cut named, before moving dates.

## Defaults

| Item | Default | Source |
|---|---|---|
| Milestone order | concept → prototype → vertical slice → alpha → beta → release | common practice; `schemas/game.schema.json` |
| Prototype timebox | jam: hours; indie: 1–2 weeks; aa/aaa: weeks per key question | common practice |
| Vertical slice | One short section at final quality in every discipline, on target hardware | common practice |
| Alpha | Feature complete; all content playable start to end (placeholders allowed) | common practice |
| Beta | Content complete; only bug fixing, tuning, localisation, certification work | common practice |
| Estimates | Measured from the vertical slice cost per minute of content, never from guesses alone | common practice |
| Contingency | Reserve a share of the schedule for unknowns and say how much (common practice: about 20 %) | common practice |
| Hero character triangles (`triangles_hero_character`) | jam: none; indie: 10,000–30,000; aa/aaa PC/console: set from the slice | common practice; refine with `performance-budgets` |
| Build size (`build_size_mb`) | Set from the target store and platform limits | platform documentation |

## Depth by scope

| Scope | What changes |
|---|---|
| jam | No milestones beyond prototype → release; the jam's deadline is the plan (`game-jam`). |
| indie | All six milestones, short criteria lists, a playtest at each milestone from prototype on. |
| aa | Criteria per discipline, risk list reviewed every two weeks, budgets enforced from vertical slice, external playtests. |
| aaa | Milestones split into sub-milestones per discipline, formal milestone reviews with external reviewers, certification passes planned from alpha, publisher or platform-holder milestones mapped onto these. |

## Review gate

| Check | Command | Pass |
|---|---|---|
| Plan exists | `docs/milestones.md` | every milestone up to the current one has criteria with an artifact each |
| Debt allows closing | `python <skills>/gamedev-method/scripts/check_debt.py docs/debt.md --closing CURRENT` | exit 0 |
| Criteria met | each criterion's artifact (build, capture, test run, playtest notes) | present and passing |
| Milestone moved | `python scripts/set_milestone.py --to NEXT` then `forjia project validate` | both exit 0 |

## Gotchas

- **Starting with the full game** → nothing playable for months → prototype the core verb first.
- **Vertical slice treated as a demo** → it must prove the production pipeline and cost, not just look good.
- **"Alpha" with missing systems** → the term loses meaning → alpha means feature complete.
- **Cutting quality instead of features** → the pillars erode → cut whole features that serve no top pillar.
- **Dates moved silently** → the person loses trust → present cut options and their consequences first.
- **Skipping milestones in `game.yaml`** → the script refuses → close each milestone, or `--force` with a reason in the sheet.
- **Estimating from intuition** → measure the slice's cost per minute of content and extrapolate.
- **Online multiplayer added in beta** → architecture rewrite → decide at concept.

## Explain to the user

"We build your game in stages. First a rough version to check the main idea is fun, then one
small part made to final quality, then the whole game with placeholders, then polish. Each stage
ends with checks you can see, so we always know where we are. If time gets short, we cut whole
features that matter least to your game's core qualities instead of making everything worse."

## Resources

- [milestones](references/milestones.md): exit criteria per milestone and scope. Read at steps 2 and 7.
- [cutting](references/cutting.md): how to cut by pillar and present options. Read at steps 5 and 9.
- [milestone plan](assets/milestone-plan.md), [risk list](assets/risk-list.md): copy at steps 2–3.
- `scripts/set_milestone.py`: moves `game.yaml` one milestone forward. `--help`, `--json`,
  `--dry-run`, `--force`; exit 0 moved, 1 refused, 2 bad input.

## Related skills

- `find-the-fun`: the fun gate that must pass before the vertical slice.
- `gamedev-method`, `game-sheet-template`: how work runs; phases in the sheet.
- `asset-production-plan`: per-milestone asset targets.
- `release-checklist`: the release milestone's gate.
- `playtesting`, `design-pillars`, `performance-budgets`: inputs to reviews.
- Upstream `game-jam`, `prototype-fast`, `game-docs`.
- `decision-cards`: how every question here is asked.

## Sources

- Scope tiers: `docs/ARCHITECTURE.md` in this repository.
- Milestone names: `schemas/game.schema.json` in this repository.
- Milestone definitions and contingency: common industry practice; no single published standard.
- Last verified: 2026-12.
