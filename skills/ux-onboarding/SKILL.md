---
name: ux-onboarding
description: >
  Designs the player's first hours and the game's usability from how the brain works (Celia
  Hodent's The Gamer's Brain): perception, limited attention and working memory, teaching by
  doing, one mechanic at a time with spaced reinforcement, and engagement through competence,
  autonomy and relatedness. Writes an onboarding plan a script checks. Use for tutorials, first-
  time user experience, "players quit in the first minutes", "nobody understands the controls"
  or a confusing menu flow. Not for HUD layout (use ui-hud-design) or level layout (use
  level-design).
---

# UX and onboarding

Deliver an onboarding plan (every mechanic, where it is first met, how it is taught, when it comes
back) checked by a script, prompts that respect the player's memory, and a first-session test with
people who have never seen the game. Good onboarding is invisible: players feel clever, not taught.

## When to use

- Designing the tutorial, the first level or the first-time user experience (FTUE).
- Adding a new mechanic, system or menu that players must learn.
- Playtests show early quits, repeated mistakes, ignored prompts, or "what am I supposed to do?".
- Reviewing usability of any flow (menus, crafting, inventory) against how attention and memory work.

**Not this skill:** HUD hierarchy, contrast and controller navigation (`ui-hud-design`); level
layout and environmental guidance (`level-design`); accessibility options (`accessibility`);
running the test sessions themselves (`playtesting`).

## Inputs

- `docs/design.md` (pillars, core loop), the level briefs, the list of mechanics and systems.
- `game.yaml` (`genre`, `scope`, `targets`: touch, pad and keyboard need different prompts).
- `docs/platform.json` from `platform-profile`: the input scheme of each device; teach the gesture
  on mobile and the key or button on PC.
- `.forjia/decisions.json`: read it first; ask only the cards in Decision points not recorded
  there. Decide the teaching plan yourself.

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
| Who is your player? | fan of this kind of game (knows the basics) / new to games (teach everything, slowly) / expert (teach only what is new) | *Always*, before step 1 |
| Should the game ever stop play to explain? | never: teach by doing, short prompts while playing / only for complex systems (menus, crafting) / a separate tutorial level | *Always*, before step 3 |
| Can returning players skip the teaching? | yes, a skip option for the tutorial parts / no, teaching is woven into the levels | before step 3 |
| Where can players look up controls and goals later? | in the pause menu at any time / a codex or help screen / nowhere (smallest scope only) | before step 5 |

## Workflow

1. **List what must be learned**: every mechanic, system and UI the player needs, marked core (needed
   to finish) or optional.
2. **Order it** for the player the player card describes: one new mechanic per segment, each built
   on known ones. Front-loading the first minutes overflows working memory. See [the gamer's
   brain](references/gamers-brain.md).
3. **Teach by doing**: ask the stop-to-explain and skip cards. For each core mechanic, design a
   moment where the player must use it, where failure is safe, before any test (with
   `level-design`). Text and videos only support.
4. **Plan reinforcement**: every core mechanic returns in a later segment, then in a new context, so
   it moves to long-term memory.
5. **Write prompts that fit memory**: short, verb first, shown when needed, with the bound input
   glyph (`{jump}`), dismissed by doing the action, and recallable later where the look-up card
   chose.
6. **Design for motivation**: competence (clear feedback, early wins, mastery headroom), autonomy
   (meaningful choices, optional depth), relatedness (characters, other players, a world that reacts).
7. **Write the plan** from [the template](assets/onboarding-plan.csv) to `docs/onboarding-plan.csv` and
   run `python scripts/check_onboarding.py docs/onboarding-plan.csv`.
8. **Review usability** of each flow with [the usability checklist](assets/usability-checklist.md).
9. **Test the first session** with three to five people who never saw the game (`playtesting`):
   observe without helping; record where they hesitate, fail repeatedly or ignore a prompt.

## Defaults

| Item | Default | Source |
|---|---|---|
| New mechanics per segment | 1 | Unity, Level design basics; common practice |
| Teaching method for core mechanics | doing, in a safe space, before the test | Hodent, *The Gamer's Brain*; Unity, Level design basics |
| Working-memory budget | about 4 new items at once | Cowan 2001 |
| Prompt length | ≤ 12 words, verb first | common practice |
| Prompt inputs | action tokens resolved to the current device's glyph | common practice; XAG 107 remapping |
| Reinforcement | each core mechanic reused in a later segment and in a new context | Hodent (spacing effect) |
| First-session testers | 3–5 new players per round | Nielsen 2000 |
| Help recall | controls and current objective available at any time | Game Accessibility Guidelines, intermediate |

## Depth by scope

| Scope | What changes |
|---|---|
| jam | Teach the core verb by doing in the first room; one prompt at most per mechanic. Plan optional. |
| indie | Full plan checked, usability checklist per flow, first-session test with 3–5 new players before each milestone. |
| aa | UX owner; onboarding funnels from telemetry (where players quit), A/B of tutorial variants, controls recall and objective recall in game. |
| aaa | Dedicated UX research: think-aloud lab tests per milestone, eye-tracking or heatmaps of the HUD, onboarding tuned per platform and audience segment. |

## Review gate

| Check | Artifact | Pass |
|---|---|---|
| Plan teaches by doing, one at a time | `python scripts/check_onboarding.py docs/onboarding-plan.csv --json` | exit 0 |
| Prompts show the right glyph | `forjia engine capture` of each prompt with keyboard and with pad | glyph matches the device; no hard-coded key names |
| First session works | `playtesting` issue log from 3–5 new players | no open severity 3–4 issue in the first 15 minutes |
| Flows usable | filled `docs/usability-checklist.md` | every item ticked or given a reason |

## Gotchas

- **A wall of text at the start** → nobody reads it, nobody remembers it → teach by doing, one thing.
- **Teaching everything in the first five minutes** → working memory overflows → spread mechanics
  over the first hours.
- **A prompt shown once, never again** → forgotten by the time it matters → show when needed,
  recall from the menu.
- **"Press X" written in the text** → wrong after remapping or on another device → action tokens.
- **Tutorial that cannot be failed and cannot be skipped** → bores experts, teaches nothing → safe
  but real; let returning players skip.
- **Testing with the developer or friends who saw it** → they already know → new players only.
- **Helping testers** → hides the problem → observe, note, ask afterwards.
- **"Who is your audience?" as an open question** → a non-expert stalls → ask a card with
  concrete kinds of player, plus "Other".
- **Fixing confusion with more text** → more load → change the space, the feedback or the order.

## Explain to the user

"I planned how players learn your game: one new thing at a time, learned by doing it somewhere
safe, then used again later so it sticks. On-screen hints are short and show the right button for
whatever controller they use. Then we watch a few people who have never seen the game play the
first minutes, without helping them, and fix what confuses them."

## Resources

- [The gamer's brain](references/gamers-brain.md): read at steps 2–6 for perception, attention,
  memory, motivation, the usability and engage-ability pillars, and prompt patterns.
- [Onboarding plan](assets/onboarding-plan.csv): copy at step 7.
- [Usability checklist](assets/usability-checklist.md): fill at step 8.
- `scripts/check_onboarding.py`: run at step 7. `--help`, `--json`; exit 0 pass, 1 problems,
  2 bad input.

## Related skills

- `platform-profile`: the input scheme of each device.
- `level-design`: the spaces where mechanics are taught safely and then tested.
- `ui-hud-design`: prompt placement, glyphs, readability, navigation.
- `accessibility`: interactive tutorials, recall of controls and objectives, text speed.
- `playtesting`: running the first-session tests.
- `game-feel`: feedback that tells the player an action worked.
- `decision-cards`: how every question here is asked.

## Sources

- Hodent, C. *The Gamer's Brain: How Neuroscience and UX Can Impact Video Game Design*. CRC Press, 2017.
- Ryan, R. M., Deci, E. L. Self-determination theory (competence, autonomy, relatedness), 2000.
- Cowan, N. "The magical number 4 in short-term memory", *Behavioral and Brain Sciences* 24, 2001.
- Nielsen, J. "Why You Only Need to Test with 5 Users", 2000:
  https://www.nngroup.com/articles/why-you-only-need-to-test-with-5-users/
- Unity Technologies, "Level design basics" (2026): https://unity.com/blog/level-design-basics
- Game Accessibility Guidelines: https://gameaccessibilityguidelines.com/
- Last verified: 2026-12-17.
