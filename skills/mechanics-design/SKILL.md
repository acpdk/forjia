---
name: mechanics-design
description: >
  Designs the rules the player plays with: a small set of strong verbs, the core mechanic and
  supporting ones, an interactions table, goals and feedback per loop, meaningful choices with
  trade-offs, fair randomness, depth without clutter, difficulty with assists, and skill and
  power progression with ethical rewards, written as a mechanics sheet a script checks. Use
  for "design the gameplay", "what does the player do", "it's boring", "too random" or "one
  build wins". Not for pillars and core loop (use design-pillars), testing if it is fun (use
  find-the-fun) or numbers balance (use economy-and-balancing).
---

# Mechanics design

Turn the pillars and the core loop into rules a player can learn and keep finding new choices
in. Deliver a mechanics sheet (`docs/mechanics.json`) that a script checks: the verbs, each
mechanic with its rule, feedback, pillars and test status, how mechanics combine, the choices
and their trade-offs, randomness, difficulty, progression and rewards. Every core mechanic is
tested on paper or in a greybox before any content is built on it, so nothing gets built for
the sake of building.

## When to use

- After `design-pillars` has written the pillars and core loop, before levels, enemies or items.
- "Design the gameplay", "what does the player actually do?", "add a mechanic".
- "It's boring", "too random", "there is no reason to pick X", "one build wins everything".
- Choosing difficulty, assists, progression or how rewards work.
- A feature request: decide whether it is a new verb, a new object for an old verb, or a cut.

**Not this skill:** pillars, MDA aesthetics and the core loop (`design-pillars`); judging if a
prototype is fun and the keep/change/kill gate (`find-the-fun`); lessons from past games
(`design-lessons`); input timing and juice (`game-feel`); attack timings and damage
(`combat-design`); prices, curves and simulation (`economy-and-balancing`); level layout
(`level-design`); tutorials (`ux-onboarding`).

## Inputs

- `docs/design.md` from `design-pillars`: pillar ids, target aesthetics, core loop.
- `game.yaml`: `scope`, `genre`, `targets`, `multiplayer`. The genre skill (`platformer`,
  `rpg`, `roguelike`, `puzzle`, `fps-shooter`, `tower-defense`, `card-game`) for its verbs.
- `docs/platform.json` from `platform-profile`: the devices the game is designed for; give the
  values of every rule its `mechanics` changes on a device in `per_device`.
- `.forjia/decisions.json`: read first; ask only the cards below not recorded there.
- Any prototype brief from `prototype-fast` and playtest logs from `playtesting`.
- Decide yourself and say what you chose: sheet ids, stat names, the order of mechanics,
  which pairs go in the interactions table, mitigation technique per random element.

## Decision points

Decision cards (`decision-cards`). One-shot or phased run: ask none; take the option the brief or
pillars imply, else the recommended one, and record it with `"auto": true`. A reviewer agent or a
bot run stands in for the person.

A row marked *Taste* has no recommended option, whatever its order: take what the seed, the brief
and the style bible ask for, listed or not, and write why in `reason` (`decision-cards`).

| Question | Options (recommended first) | Ask when |
|---|---|---|
| How hard should the game be? | fair challenge with assists: hard but readable, assists for anyone who wants them, like *Celeste* / relaxed: little failure, like cosy farming games / punishing: failure costs a lot and mastery is the reward, like *Dark Souls* (narrower audience) | *Taste.* *Always*, at step 6, unless `combat-design` already recorded its difficulty card (then reuse that answer) |
| How should players grow? | mostly skill: the player gets better, new challenges and techniques, like *Celeste* / both: skill plus some upgrades, like *Hades* / mostly power: levels and gear, like many RPGs (risk of grind) | *Taste.* *Always*, at step 6 |
| How much should luck matter? | luck before decisions: random maps or hands you plan around, like *Slay the Spire* / almost none: same result every time, like chess or *Into the Breach* / luck on results too: hit rolls and drops, with protection against bad streaks | *Taste.* at step 5, when the game has any random element |
| Deep or quick to learn? | quick to learn, deep to master: few rules that combine / quick and light: few rules, short to master / deep and complex: many systems for players who want to study | *Taste.* at step 2, indie scope and above |
| A paid random reward (loot box) is proposed. What do we do? | remove it: sell a known item at a shown price, or nothing (no gambling-law risk) / keep it with shown odds, recorded in `allowed_by_owner` (some countries restrict or ban it; see `design-lessons`) | *Always*, at step 6, only when one is proposed and the `design-lessons` money card has not settled it. Pay-to-win and fake urgency are never offered: the checker always fails them |

## Workflow

1. **Read pillars and the core loop** from `docs/design.md`. Copy pillar ids into the sheet. If
   there are none, run `design-pillars` first; mechanics without pillars drift.
2. **Start from the game's own rule, then list verbs.** Read `docs/signature-rule.json`
   (missing: write it, `signature-rule`, steps 1 to 5) and make its mechanic core: the genre skill fills what is around
   it, never the centre. Read the session length from `docs/design.md` (`design-pillars` asks it).
   Ask the depth card. Write each loop step as a one-word verb; mark
   1–3 core. Keep the total within the scope cap (Defaults). Read
   [verbs and systems](references/verbs-and-systems.md).
3. **Write the mechanics sheet.** Copy [the blank sheet](assets/mechanics-sheet.json) to
   `docs/mechanics.json` ([format](assets/mechanics-sheet-format.md)). Per mechanic: verb, rule
   with trigger, effect, number and limit, feedback, pillar ids, test status. Mark the core.
   Hand feedback timing to `game-feel`.
4. **Build the interactions table.** For every pair of mechanics that share state, write what
   happens when they meet. Keep emergent tricks you want; cap the ones that break pillars.
5. **Check choices and dominant strategies.** Ask the luck card. Put every numbered choice in an
   option table with a trade-off per option. Mark each random element input or output and give
   output randomness a mitigation. Ask of the whole set two more questions and write the answers in
   `notes`: does one opening, repeated without looking, do as well as reading the game, and does
   losing or wasting something on purpose leave the player better off? A yes is a rule to change.
   When a gain can be lost, or two needs could share a resource, answer the questions of *Keep or
   risk* and *One resource, two uses* in
   [choices, randomness and dominance](references/choices-randomness-and-dominance.md).
6. **Define difficulty and progression.** Ask the difficulty and growth cards. List modes and
   assists; name the difficulty curve and how failure is made fair (telegraph, quick restart,
   and, where it helps, showing how close it was).
   Tag each progression track skill or power and each reward's ethics fields. Ask the paid
   random reward card only if one is proposed. Read
   [difficulty and flow](references/difficulty-and-flow.md) and
   [progression, rewards and ethics](references/progression-rewards-and-ethics.md).
7. **Test each core mechanic before content.** Paper test first (cards, dice, a sketch, a
   spreadsheet turn), then a greybox with `prototype-fast`: one room, boxes, the verb only.
   Update `test` to `paper`, `greybox` or `playtested`. Hand the build to `find-the-fun` for
   the keep, change or kill gate; on kill, remove the mechanic from the sheet.
8. **Run the checkers**: `forjia run mechanics-design/check_mechanics.py docs/mechanics.json --platform
   docs/platform.json` (without `--platform` when there is no plan), then the
   `design-lessons` review (`forjia run design-lessons/lessons.py review
   docs/design-review.json`): each known error of this kind of game gets the answer this design
   gives it, and `patent-check` for the core mechanics: one
   that does all that a patent in force claims is reached another way now, while it is still cheap.
   Fix every problem; read every warning.
9. **Record decisions.** Append each card answer to `.forjia/decisions.json` (`decision-cards`)
   and note sheet changes with a date in `notes`. Pass difficulty options to `accessibility`,
   combat numbers to `combat-design`, currency flows to `economy-and-balancing` and the
   order in which mechanics are introduced to `level-design` (its level progression).

## Defaults

| Item | Default | Source |
|---|---|---|
| Core verbs | 1–3 | common practice |
| Total verbs | jam ≤ 5, indie ≤ 7, aa ≤ 10, aaa ≤ 12 | common practice; checker cap |
| Rule shape | trigger, effect, number, limit | common practice |
| Interesting decision | trade-off, situational, informed, lasting effect | Meier, GDC 2012 |
| Meaningful play | action-outcome link discernable and integrated | Salen and Zimmerman 2003 |
| Option tables | no strictly dominated option; each lists a trade-off | common practice |
| Randomness | input first; output with a mitigation | Burgun 2014; common practice |
| Difficulty | player-chosen adjustment before hidden DDA | Chen 2007 |
| Flow conditions | clear goals, immediate feedback, challenge matched to skill | Csikszentmihalyi 1990 |
| Assists | at indie and above, at least one; available any time, no shaming | common practice; *Celeste* |
| Progression | at least one skill track | common practice |
| Motivation check | each core mechanic feeds competence, autonomy or relatedness | Ryan, Rigby, Przybylski 2006 |
| Player types | a lens to find gaps, never a rule | Bartle 1996 |
| Paid random items | none unless the owner records it; never pay-to-win or fake urgency | ForjIA rule; PEGI, ESRB notices |
| Test before content | every core mechanic at `paper` or beyond before `production` | ForjIA rule |

## Depth by scope

| Scope | What changes |
|---|---|
| jam | 1–2 core verbs, ≤ 5 verbs, 2–4 mechanics; paper test in minutes then straight to greybox; no progression track needed; difficulty options optional. |
| indie | Full sheet; interactions table for every pair; option tables for every numbered choice; at least one assist; greybox each core mechanic. |
| aa | Option tables backed by playtest pick rates; DDA, if any, logged; a mechanics owner reviews each new verb; sheet re-checked each milestone. |
| aaa | One sheet per feature team rolling up to the master sheet; telemetry on choices and failures; ethics review of rewards before each release; checker in CI. |

## Review gate

The design is reviewed before any code: a row marked *Once a build plays* is not asked of the
`mechanics` task; the tasks that build and test the game (`fun-gate`, `feature-qa`) prove it.

| Check | Artifact | Pass |
|---|---|---|
| Sheet complete | `forjia run mechanics-design/check_mechanics.py docs/mechanics.json --platform docs/platform.json --json` | exit 0; warnings read and answered in `notes` |
| Core mechanic tested | the paper test notes or a greybox capture (`forjia engine capture`) | every core mechanic at `paper` or beyond |
| *Once a build plays:* the core is fun | `.forjia/fun-gate.json` | the `find-the-fun` verdict |
| *Once a build plays:* choices are real | playtest log from `playtesting` with pick counts per option | no option almost never or almost always picked without a reason recorded |
| *Once a build plays:* difficulty is fair | playtest log of deaths, retries and quits per section | no unexplained spike; every failure cause was visible |
| *Once a build plays:* every rule works | `forjia run feature-qa/qa_cases.py check docs/qa/test-plan.json --only mechanic,limit,interaction` on the bot runs of each case (`feature-qa`) | exit 0 once the mechanics are built: each rule's numbers seen in the state before and after the verb |
| No known anti-pattern | `forjia run design-lessons/lessons.py review docs/design-review.json --json` | exit 0; every known error answered |
| Decisions recorded | `forjia run decision-cards/check_decisions.py .forjia/decisions.json` | exit 0; the *Always* cards are present |

## Gotchas

- **Many verbs, each used once** → shallow and costly → fewer verbs, more objects per verb.
- **Mechanic with no pillar** → building for the sake of building → cut it or ask the owner.
- **Content before the core is tested** → levels built on a dull verb → paper and greybox first.
- **A best option on every stat** → the choice disappears → add a cost or a unique strength.
- **Balancing by number tweaks only** → options stay the same in kind → make them orthogonal.
- **The sheet could be any game of the genre** → the verbs came from the genre skill → the core
  mechanic is the one that `docs/signature-rule.json` names; take it out and the sheet must fall.
- **Big output swings at key moments** → "the game cheated me" → small swings, shown odds,
  bad-luck protection, or move the luck before the decision.
- **Hidden state the player needs** → guessing, not deciding → show it, or add a verb that
  reveals it.
- **Hard means unreadable** → deaths feel random → telegraph every threat, show the cause.
- **Long runback after death** → players quit → checkpoint before the hard part, instant retry.
- **Hidden DDA the player notices** → success feels unearned → player-chosen options first.
- **Power-only progression with scaling enemies** → nothing changes → add new situations.
- **Loot boxes "because everyone does it"** → manipulative and regulated → sell known items.
- **Player types used as a quota** → a system per type → use them to spot gaps only.
- **Writing mechanics as prose** → nothing to check → write the sheet and run the checker.

## Resources

- [Verbs and systems](references/verbs-and-systems.md): read at steps 2–4 for strong verbs, the
  core mechanic, rule shape, orthogonality, the interactions table, emergence, loops and
  readable feedback.
- [Choices, randomness and dominance](references/choices-randomness-and-dominance.md): read at
  step 5 for interesting decisions, trade-offs, gains at stake, shared resources, information,
  input and output randomness, depth vs. complexity, mastery and dominant strategies.
- [Difficulty and flow](references/difficulty-and-flow.md): read at step 6 for flow, curves,
  difficulty styles, assists, dynamic difficulty, fair failure and showing how close it was.
- [Progression, rewards and ethics](references/progression-rewards-and-ethics.md): read at
  step 6 for skill vs. power, unlock pacing, reward schedules, self-determination theory,
  player types and the ethics line.
- [Blank sheet](assets/mechanics-sheet.json) and [format guide](assets/mechanics-sheet-format.md):
  copy and fill at step 3.
- `scripts/check_mechanics.py`: run at step 8 and after every sheet change. `--help`, `--json`;
  exit 0 pass, 1 problems, 2 bad input.
- `references/skill-sources.md`: where the numbers come from; only to check or update one.

## Related skills

- `fun-review`: the core-loop card checked before code, and the fun scores after play.
