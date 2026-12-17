# Deciding keep, change, kill

Contents: the three decisions · decision rules · choosing the one change · time-boxes · kill
and pivot · the verdict card · recording the decision · after the verdict · anti-patterns

## The three decisions

| Decision | Meaning | Next step |
|---|---|---|
| `keep` | the round met the success signal; the hypothesis holds | ask the verdict card; on yes, verdict `passed`, move to the vertical slice |
| `change` | promising but not there; one specific cause is visible | write the one change, rebuild, retest with new first-time testers |
| `kill` | the loop does not produce the expected moment and no single change is likely to | verdict `killed` with the lesson, or a new hypothesis (pivot) |

## Decision rules

Start from the success signal chosen before the round.

1. **Signal met, and the explain-back count is high**: keep.
2. **Signal not met, observations name one cause** (oil too scarce, timing window too tight,
   goal unclear): change that one thing.
3. **Signal not met, observations scatter** (each tester bored by something else) or testers
   talk about everything except the loop's choice: the core may be dull; ask the not-fun card,
   leaning towards a different core idea.
4. **Same failure after a change aimed at it**: the cause was elsewhere; consider kill.
5. **Round limit reached**: ask the stop card; do not start another round by default.

These rules are common practice, drawn from the iterate-and-test loop in Fullerton's
*Game Design Workshop* and the "big changes" advice in Soren Johnson's 2009 summary of Sid
Meier's design lessons.

## Choosing the one change

- Pick the change the observations point to, not the one you wanted to build.
- Make it big enough to notice. Johnson's summary of Meier's lessons advises doubling a value
  or cutting it in half rather than nudging it, so each iteration teaches something.
- One change per round so the next round shows what helped. The RITE method (Medlock et al.,
  2002) changes the design as soon as a problem and its fix are clear; here a change waits for
  the round to end so the measures stay comparable.
- Removing something counts as a change and is often the best one.
- Not a change: adding a new feature to make a boring core interesting. That is a new
  hypothesis; write it as one.

## Time-boxes

Rounds before stopping to re-decide (common practice; the checker warns above these):

| Scope | Rounds | Typical round length |
|---|---|---|
| jam | 2 | hours |
| indie | 4 | a few days to a week |
| aa | 6 | a week or two |
| aaa | 6 per key question | per team plan |

At the limit, the stop card asks the person: decide now with what we have, try a different
core idea, or allow a set number of extra rounds with a written reason. The limit protects
against sunk-cost continuation: rounds already spent are not a reason to spend more.

## Kill and pivot

Killing is a normal outcome, not a failure of the person.

- Riot Games' R&D head described assuming most ideas will not work, building throwaway
  prototypes, and pivoting or cancelling when a playtest shows a direction does not work
  (Cadwell, 2020).
- Supercell's 2026 post on failures describes popping champagne when a project is killed, to
  mark the courage to try and the learning that follows.

A kill records:

- `verdict_reason`: what the rounds showed and what was learned ("players never weighed the
  detour; scarcity alone does not create the choice").
- Which parts may survive (a control scheme, a mood) for the next idea.
- The next step: a new hypothesis on the same pillars (pivot), a pillar rethink
  (`design-pillars`), or a new mechanic (`mechanics-design`).

A pivot starts a new gate file or resets this one: new hypothesis, rounds from 1, verdict
`open`. Keep the killed file as `docs/fun-tests/killed-<idea>.json` for the lesson.

## The verdict card

Always ask it; the verdict belongs to the person. Show:

1. The hypothesis in one sentence.
2. The last round's measures against the success signal, in plain words ("4 of 6 new players
   started another go on their own").
3. One quote or observation per finding.
4. The options: keep and move to the vertical slice (recommended when the signal was met),
   change one more thing, kill or pivot; plus "Other".

Write `owner_confirmed: true` only after the answer. If they pick change, the verdict stays
`open` and the next round starts.

## Recording the decision

- Each round: `decision`, `reason`, and for change rounds the one `change`.
- The gate: `verdict`, `verdict_reason`, `owner_confirmed`.
- `.forjia/decisions.json`: the verdict card as a decision entry (`decision-cards`).
- `docs/milestones.md`: the prototype milestone's exit criterion "fun gate passed" checked by
  `check_fun_gate.py --require-passed`.

## After the verdict

- **Passed**: hand the proven loop to `scope-and-milestones` for the vertical slice, then
  `game-feel` for juice. Keep the hypothesis in the design doc; re-check it at later
  `playtesting` milestones, because content can bury a good loop.
- **Killed**: no content work starts. Route back to design.

## Anti-patterns

| Anti-pattern | Why it fails | Instead |
|---|---|---|
| Polishing before the loop works | testers react to the look, and polish makes cutting harder | greybox until the gate passes |
| Adding features to fix a boring core | more surface, same dull centre | one change per round; a new feature is a new hypothesis |
| Testing only with friends or yourself | they know or like you; they cannot be newcomers | first-time testers every round |
| Asking "is it fun?" | polite yes | measure replay and unprompted play |
| Sunk-cost continuation | time spent is not evidence | respect the round limit; ask the stop card |
| Changing the success signal after the round | the test can no longer fail | set it before; change it only for the next round |
| The AI writing the verdict | the vision is the person's | the verdict card, `owner_confirmed` |
