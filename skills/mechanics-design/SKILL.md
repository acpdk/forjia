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
- `docs/platform.json` from `platform-profile`: the devices the game is designed for; give a rule
  per-device values where the plan changes it (aim help, timing windows, simultaneous actions on
  mobile).
- `.forjia/decisions.json`: read first; ask only the cards below not recorded there.
- Any prototype brief from `prototype-fast` and playtest logs from `playtesting`.
- Decide yourself and say what you chose: sheet ids, stat names, the order of mechanics,
  which pairs go in the interactions table, mitigation technique per random element.

## Decision points

Ask each as a decision card (`decision-cards`): the options below, recommended first, and always
a free "Other" option.

In a one-shot run (`collaboration.mode: oneshot` or `phased`) ask none of these: take the option the
brief or the pillars imply, else the recommended one, and record it with `"auto": true`.
Any step that waits on the person (a confirmation, a listen or play test, a second
reviewer) is done by a fresh reviewer agent or a bot run instead (autonomy contract in
`game-orchestrator`).

| Question | Options (recommended first) | Ask when |
|---|---|---|
| How hard should the game be? | fair challenge with assists: hard but readable, assists for anyone who wants them, like *Celeste* / relaxed: little failure, like cosy farming games / punishing: failure costs a lot and mastery is the reward, like *Dark Souls* (narrower audience) | *Always*, at step 6, unless `combat-design` already recorded its difficulty card (then reuse that answer) |
| How should players grow? | mostly skill: the player gets better, new challenges and techniques, like *Celeste* / both: skill plus some upgrades, like *Hades* / mostly power: levels and gear, like many RPGs (risk of grind) | *Always*, at step 6 |
| How much should luck matter? | luck before decisions: random maps or hands you plan around, like *Slay the Spire* / almost none: same result every time, like chess or *Into the Breach* / luck on results too: hit rolls and drops, with protection against bad streaks | at step 5, when the game has any random element |
| Deep or quick to learn? | quick to learn, deep to master: few rules that combine / quick and light: few rules, short to master / deep and complex: many systems for players who want to study | at step 2, indie scope and above |
| A paid random reward (loot box) is proposed. What do we do? | remove it: sell a known item at a shown price, or nothing (no gambling-law risk) / keep it with shown odds, recorded in `allowed_by_owner` (some countries restrict or ban it; see `design-lessons`) | *Always*, at step 6, only when one is proposed and the `design-lessons` money card has not settled it. Pay-to-win and fake urgency are never offered: the checker always fails them |

## Workflow

1. **Read pillars and the core loop** from `docs/design.md`. Copy pillar ids into the sheet. If
   there are none, run `design-pillars` first; mechanics without pillars drift.
2. **List verbs.** Read the session length from `docs/design.md` (`design-pillars` asks it).
   Ask the depth card. Write each loop step as a one-word verb; mark
   1–3 core. Keep the total within the scope cap (Defaults). Read
   [verbs and systems](references/verbs-and-systems.md).
3. **Write the mechanics sheet.** Copy [the example](assets/mechanics-sheet.json) to
   `docs/mechanics.json` ([format](assets/mechanics-sheet-format.md)). Per mechanic: verb, rule
   with trigger, effect, number and limit, feedback, pillar ids, test status. Mark the core.
   Hand feedback timing to `game-feel`.
4. **Build the interactions table.** For every pair of mechanics that share state, write what
   happens when they meet. Keep emergent tricks you want; cap the ones that break pillars.
5. **Check choices and dominant strategies.** Ask the luck card. Put every numbered choice in an
   option table with a trade-off per option. Mark each random element input or output and give
   output randomness a mitigation. Read
   [choices, randomness and dominance](references/choices-randomness-and-dominance.md).
6. **Define difficulty and progression.** Ask the difficulty and growth cards. List modes and
   assists; name the difficulty curve and how failure is made fair (telegraph, quick restart).
   Tag each progression track skill or power and each reward's ethics fields. Ask the paid
   random reward card only if one is proposed. Read
   [difficulty and flow](references/difficulty-and-flow.md) and
   [progression, rewards and ethics](references/progression-rewards-and-ethics.md).
7. **Test each core mechanic before content.** Paper test first (cards, dice, a sketch, a
   spreadsheet turn), then a greybox with `prototype-fast`: one room, boxes, the verb only.
   Update `test` to `paper`, `greybox` or `playtested`. Hand the build to `find-the-fun` for
   the keep, change or kill gate; on kill, remove the mechanic from the sheet.
8. **Run the checkers**: `python scripts/check_mechanics.py docs/mechanics.json`, then tag the
   mechanics' risky features and run the `design-lessons` review (`python
   <skills>/design-lessons/scripts/lessons.py review docs/design-review.json`) for known
   anti-patterns such as grind, cheap deaths or pay-to-win. Fix every problem; read every
   warning.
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

| Check | Artifact | Pass |
|---|---|---|
| Sheet complete | `python scripts/check_mechanics.py docs/mechanics.json --json` | exit 0; warnings read and answered in `notes` |
| Core mechanic tested | the paper test notes or a greybox capture (`forjia engine capture`) | every core mechanic at `paper` or beyond; `find-the-fun` verdict recorded |
| Choices are real | playtest log from `playtesting` with pick counts per option | no option almost never or almost always picked without a reason recorded |
| Difficulty is fair | playtest log of deaths, retries and quits per section | no unexplained spike; every failure cause was visible |
| Every rule works in the game | `python <skills>/feature-qa/scripts/qa_cases.py check docs/qa/test-plan.json --only mechanic,limit,interaction` on the bot runs of each case (`feature-qa`) | exit 0 once the mechanics are built: each rule's numbers seen in the state before and after the verb |
| No known anti-pattern | `python <skills>/design-lessons/scripts/lessons.py review docs/design-review.json --json` | exit 0; every hit fixed or accepted with a reason |
| Decisions recorded | `python <skills>/decision-cards/scripts/check_decisions.py .forjia/decisions.json` | exit 0; the *Always* cards are present |

## Gotchas

- **Many verbs, each used once** → shallow and costly → fewer verbs, more objects per verb.
- **Mechanic with no pillar** → building for the sake of building → cut it or ask the owner.
- **Content before the core is tested** → levels built on a dull verb → paper and greybox first.
- **A best option on every stat** → the choice disappears → add a cost or a unique strength.
- **Balancing by number tweaks only** → options stay the same in kind → make them orthogonal.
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

## Explain to the user

"I designed the rules of your game: what the player does, what happens when they do it, and
how each action makes them choose between real options. Every rule serves one of your pillars,
the main ones were tested on paper or in a rough prototype before we build levels around them,
and difficulty, upgrades and rewards are fair, with no tricks to push people to pay."

## Resources

- [Verbs and systems](references/verbs-and-systems.md): read at steps 2–4 for strong verbs, the
  core mechanic, rule shape, orthogonality, the interactions table, emergence, loops and
  readable feedback.
- [Choices, randomness and dominance](references/choices-randomness-and-dominance.md): read at
  step 5 for interesting decisions, trade-offs, information, input and output randomness,
  depth vs. complexity, mastery and dominant strategies.
- [Difficulty and flow](references/difficulty-and-flow.md): read at step 6 for flow, curves,
  difficulty styles, assists, dynamic difficulty and fair failure.
- [Progression, rewards and ethics](references/progression-rewards-and-ethics.md): read at
  step 6 for skill vs. power, unlock pacing, reward schedules, self-determination theory,
  player types and the ethics line.
- [Example sheet](assets/mechanics-sheet.json) and [format guide](assets/mechanics-sheet-format.md):
  copy and fill at step 3.
- `scripts/check_mechanics.py`: run at step 8 and after every sheet change. `--help`, `--json`;
  exit 0 pass, 1 problems, 2 bad input.

## Related skills

- `feature-qa`: a bot case per mechanic, limit and interaction of this sheet, played in the
  running game.
- `platform-profile`: what each device (PC, mobile) changes in the rules.
- `fun-review`: the core-loop card checked before code, and the fun scores after play.
- `design-pillars`: pillars, aesthetics and the core loop this sheet traces back to.
- `find-the-fun`: judges each prototype and owns the keep, change or kill gate.
- `design-lessons`: what past games got right and wrong, to borrow or avoid.
- `game-feel`: input timing, buffering and feedback intensity for each mechanic.
- `combat-design`: attack phases, telegraph timings, damage and encounter difficulty.
- `economy-and-balancing`: currencies, prices, curves and the pacing simulation.
- `level-design`: teaches mechanics one at a time in space and paces the difficulty curve.
- `ux-onboarding`: the first hours, teaching by doing and motivation in onboarding.
- `playtesting`: sessions and issue logs that confirm choices and difficulty.
- `accessibility`: owns assist and difficulty requirements and the full checklist.
- `prototype-fast` (upstream): builds the greybox for one mechanic.
- `decision-cards`: how every question here is asked.

## Sources

- Hunicke, LeBlanc, Zubek, "MDA: A Formal Approach to Game Design and Game Research", AAAI
  Workshop on Challenges in Game AI, 2004: https://users.cs.northwestern.edu/~hunicke/MDA.pdf
- Koster, R., *A Theory of Fun for Game Design*, 2004; 2nd ed., O'Reilly, 2013:
  https://www.oreilly.com/library/view/theory-of-fun/9781449363208/
- Schell, J., *The Art of Game Design: A Book of Lenses*, 3rd ed., CRC Press, 2019:
  https://www.routledge.com/The-Art-of-Game-Design-A-Book-of-Lenses-Third-Edition/Schell/p/book/9781138632059
- Salen, K., Zimmerman, E., *Rules of Play: Game Design Fundamentals*, MIT Press, 2003
  (meaningful play: https://en.wikipedia.org/wiki/Meaningful_play).
- Csikszentmihalyi, M., *Flow: The Psychology of Optimal Experience*, Harper & Row, 1990.
- Chen, J., "Flow in Games (and Everything Else)", *Communications of the ACM* 50(4), 2007,
  31–34: https://khoury.northeastern.edu/~lieber/courses/csu670/f08/materials/p31-chen-flow-in-games.pdf
- Ryan, R. M., Rigby, C. S., Przybylski, A., "The Motivational Pull of Video Games: A
  Self-Determination Theory Approach", *Motivation and Emotion* 30, 2006, 344–360:
  https://doi.org/10.1007/s11031-006-9051-8
- Meier, S., "Interesting Decisions", GDC 2012 (https://gdcvault.com/play/1015756/Interesting);
  report: https://www.gamedeveloper.com/design/gdc-2012-sid-meier-on-how-to-see-games-as-sets-of-interesting-decisions
- Burgun, K., "Randomness and Game Design", Game Developer, 2014:
  https://www.gamedeveloper.com/design/randomness-and-game-design; and
  https://keithburgun.net/three-types-of-bad-randomness-and-one-good-one/
- Kahneman, D., Tversky, A., "Prospect Theory: An Analysis of Decision under Risk",
  *Econometrica* 47(2), 1979, 263–291.
- Ferster, C. B., Skinner, B. F., *Schedules of Reinforcement*, Appleton-Century-Crofts, 1957:
  https://doi.org/10.1037/10627-000
- Bartle, R., "Hearts, Clubs, Diamonds, Spades: Players Who Suit MUDs", 1996:
  https://mud.co.uk/richard/hcds.htm
- *Celeste* Assist Mode, Game Accessibility Guidelines: https://gameaccessibilityguidelines.com/celeste-assist-mode
- PEGI paid random items notice: https://pegi.info/bg/node/67; ESRB "In-Game Purchases
  (Includes Random Items)", 13 April 2020: https://www.esrb.org/blog/in-game-purchases/
- Last verified: 2026-12-17. Not verified: who first coined "input/output randomness" (Burgun
  popularised it; Engelstein's GameTek also covers it); the Meier GDC Vault page itself (the
  talk is verified through the Game Developer report); the Chen article on the ACM site (read
  through a course copy); current national loot box laws.
