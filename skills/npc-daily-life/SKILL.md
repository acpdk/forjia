---
name: npc-daily-life
description: >
  Builds characters and animals that live in the world without fighting: day plans that change with
  the weather, the date or the story, needs, memory of what the player did, reactions, talk between
  characters, and life that goes on off screen and survives a save. A script checks that everybody
  can arrive in time, that places are open and have room, and that no remembered fact goes unseen.
  Use for villagers, shopkeepers, animals, "the town feels dead", "NPCs just stand there" or "nobody
  notices what I did". Not for enemies and allies in a fight (use ai-behavior-design) or writing
  lines (use dialogue-writing).
---

# NPC daily life

Delivers characters with a life the player can notice: `docs/npcs.json` with where each one is and
why, what each one remembers and how it shows, checked by a script, then running in the game and
checked again from a bot run. How much life, whose, and what it says about this world come from the
design of this game; this skill only says how it is built and what usually breaks.

## When to use

- People, animals or creatures that live, work, trade or wander and are not there to be fought.
- "The town feels dead", "they stand there all day", "they repeat themselves", "nobody noticed".
- Characters that vanish, arrive late, pile up in one place or lose their day after loading a save.

**Not this skill:** enemies, guards and allies in a fight (`ai-behavior-design`, `stealth`); the
words they say (`dialogue-writing`) and branching talk (`dialogue-systems`); the choice of state
machine, tree or scores in code (`game-ai`, `ai-behavior-trees-utility-ai`); routes (`pathfinding`
and the engine's navigation skill); hundreds of passers-by (`crowd-simulation`); a language model
that talks (`local-ai-runtime`).

## Inputs

- `docs/story.md`, `docs/style-bible.md`, `docs/mechanics.md`: who lives here, and what the player can do to them.
- The level specs: places, doors, distances. The game's clock, if it has one.
- `.forjia/decisions.json`: read it first. Decide file formats, update rates and code structure
  yourself and say what you chose.

## Decision points

Decision cards (`decision-cards`). One-shot or phased run: ask none; take the option the brief or
pillars imply, else the recommended one, and record it with `"auto": true`. A reviewer agent or a
bot run stands in for the person.

A row marked *Taste* has no recommended option, whatever its order: take what the seed, the brief
and the style bible ask for, listed or not, and write why in `reason` (`decision-cards`).

| Question | Options (recommended first) | Ask when |
|---|---|---|
| How much life of their own do the characters have? | they stay in their place and react to you / they follow a day of their own, with or without you / they want things and decide for themselves, with surprises | *Taste.* *Always*, before step 1 |
| What do characters remember about you? | nothing, each meeting is new / the few things that matter in this story / most of what you do near them | *Taste.* before step 3 |

## Workflow

1. **Say what the player should notice.** For each character, one sentence: what a player who
   watches or comes back would see. A character with no such sentence needs no simulation: leave it
   simple.
2. **Choose the cheapest way that shows it**, one per character, never one for all by habit: fixed
   in a place, a day plan, or needs that pull. [How it is built](references/living-characters.md)
   says what each costs and how shipped games did it.
3. **List the facts** worth remembering: what sets each one, how long it lasts, who shows it and how.
   A fact nobody shows is work the player never sees.
4. **Write `docs/npcs.json`** in the format of [npcs-format.md](assets/npcs-format.md) and run
   `forjia run npc-daily-life/check_npcs.py docs/npcs.json`. It finds late arrivals, closed or full
   places, plans that can never be chosen and facts with no effect.
5. **Build one character whole**, through a day, an interruption and a save, before the rest. Keep
   the decision (where to be, what to do) apart from the walking, so a character off screen
   needs only the first.
6. **Handle the interruption**: the player talks, blocks the way, fights nearby or takes the thing
   the character was going to use. After it, the character works out what it should be doing *now*,
   and never replays what it missed.
7. **Show the reason.** Whatever a character decides needs something the player can see or hear before
   or while it happens; otherwise it reads as a bug.
8. **Check it running** with the review gate, at the game's speed and with the clock sped up.

## Defaults

| Item | Default | Source |
|---|---|---|
| Which day plan applies | The first whose condition holds, from the most special to the usual one, which always holds | *Stardew Valley* data format |
| Choice among wants | At random among the best few, never always the best | *The Sims*, PC Gamer 2025 |
| Which remark is said | The one with the most conditions met; a said one is not said again | *Left 4 Dead*, GDC 2012 |
| Decisions | 1 to 5 times per second near the player, less far away, never all in one frame | Common practice |
| Off screen | Place and activity worked out from the clock; no walking, physics or animation | Common practice |

## Depth by scope

| Scope | What changes |
|---|---|
| jam | One or two characters that react to one thing the player does. |
| indie | The characters the story needs, with their facts, an interruption and a save. |
| aa | Characters that affect each other; a clock-fast run of a whole week in the tests. |
| aaa | Background characters that gain a full life when the player pays attention to them; tools for designers. |

## Review gate

| Check | Command | Pass |
|---|---|---|
| The plan holds together | `forjia run npc-daily-life/check_npcs.py docs/npcs.json --json` | exit 0 |
| They live in the game | `forjia play run docs/levels/routes/npcs/*.json --out .forjia/bot-runs/npcs`, then `forjia run ai-behavior-design/check_ai_run.py .forjia/bot-runs/npcs --need docs/npcs.json` | both exit 0: nobody stuck, nobody flickers, every character was seen |
| The save keeps them | In one of those routes, save in the middle of a walk, load, and `expect` the same activity | the route wins |
| It shows | Two captures of the same place at different moments, and one of each reaction | a judge who has not read the plan says what changed |

## Gotchas

- **Everybody leaves at the same minute** → plans written in round hours → give each its own reason
  and time.
- **It arrives when the place has closed** → the plan says when it leaves, not when it is due →
  work the departure out from the real length of the route.
- **It walks through a day it slept through** → steps queued while it was off screen → place it where
  the clock says; never run the missed steps one by one.
- **It appears in front of the player** → moved from off screen to its place in view → choose a spot out of
  sight and let it walk in.
- **Two on one chair** → each checked that it was free → reserve before walking, and release on
  arrival, on failure and when it is removed.
- **It does the same two things for ever** → the best score always wins → choose among the best few,
  and lower what it has just done.
- **It stops for ever after talking** → the interruption replaced the plan → ask the plan again when
  it ends.
- **The needed character is not there** → its life sent it away → let a quest hold the character or say where it is.
  *Oblivion* had to tone its characters down after they killed one the player needed.
- **It knows what nobody could have seen** → facts are global → store who saw or was told.
- **One character's grudge changes another's rank or strength and the game shows it** → close to a
  patent → read `patent-check` before building on it.

## Resources

- [How it is built](references/living-characters.md): read at steps 2, 3, 5 and 6; what shipped games did, with sources, and the technique behind each part.
- [npcs-format.md](assets/npcs-format.md): the fields of `docs/npcs.json`; read at step 4.
- `scripts/check_npcs.py`: run after every change of the plan. `--help`, `--json`; exit 0 pass, 1
  problems, 2 bad input.
- `references/skill-sources.md`: where the facts come from; only to check or update one.

## Related skills

- `save-systems`: how the saved state is versioned.
