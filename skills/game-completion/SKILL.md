---
name: game-completion
description: >
  Makes a game the thing the person asked for, with a real end: tells a full game, a demo, a tech
  demo and a prototype apart, writes before any code what that delivery owes (opening, middle,
  climax, ending, win, lose, the pieces its genre asks for) and proves with bot runs that it can
  be played from the title to the ending. Use for "the game has no ending", "it never finishes",
  "it feels like a demo", "make a tech demo", or a roguelike with no boss. Not for writing the
  ending's scenes (use endings) or the core loop (use fun-review).
---

# Game completion

A model stops when the loop is fun, so games come out good and unfinished. This skill delivers
`docs/completion.json`, the contract of what this delivery owes, written before any code, and the
proof that the build honours it. `check_completion.py plan` refuses a contract with a hole and
`check_completion.py play` refuses a game whose ending the bot never reached. It works for any
genre, and it asks only for what the person asked for: a tech demo owes no story and a jam game
owes a small ending, not a missing one.

## When to use

- After the core-loop card and the mechanics, before game code: write the contract.
- When a build is wired from title to end, and before every delivery: prove it.
- When someone says a game has no ending, feels like a demo, or lacks what its genre has.
- When the person wants a demo turned into the full game.

**Not this skill:** what the ending says and its scenes (`endings`); acts and branches
(`narrative-structure`); the loop and its depth (`fun-review`); whether one level can be finished
(`playthrough-bot`); genre systems (the genre skill).

## Inputs

- `.forjia/brief.json`: `deliverable`, `deliverable_asked`, `reach`, `scope`, `genre`,
  `content.narrative`. In guided mode `game.yaml` holds `game.deliverable`. Missing means a full
  game, the strictest.
- `docs/core-loop.json`: its `progression` ids are the steps the arc names.
- `docs/story.md`, `docs/story-graph.json` and `docs/menu-flow.json` when they exist.
- `.forjia/decisions.json`: never re-ask a recorded card.

## Decision points

Ask each as a decision card (`decision-cards`): the options below, recommended first, and always
a free "Other" option.

In a one-shot run (`collaboration.mode: oneshot` or `phased`) ask none of these: the kickoff
already settled the deliverable; take the recommended option for the rest and record it with
`"auto": true`.

| Question | Options (recommended first) | Ask when |
|---|---|---|
| What do you want to have at the end? | a full game: it starts, grows and ends, at the size you chose / a demo: one part, polished, that closes by inviting to the rest / a tech demo: one technical thing shown working, with no story or levels / a prototype: a rough test of whether an idea works | *Always*, at step 1, unless the person's words settle it |
| How should the game end? | the player wins a last challenge and sees what changed / the story closes on the answer to its first question / it has no end: each run closes with a result and a record | At step 3 |
| The genre usually has a piece your idea does not need. What do I do with it? | replace it with something of your game that does the same job / build the usual one / drop it, if it is not core to the genre | At step 4 |

## Workflow

1. **Read what was asked.** Use the person's words, not the size: a jam game is a full game that
   is small. The table in [deliverables](references/deliverables.md) maps words to kinds. Never
   lower a full game to a demo because time or context runs short.
2. **List the genre's pieces.** `python scripts/check_completion.py pieces "GENRE"` takes any
   wording and mixes ("roguelike deckbuilder"). With no list for the genre, name shipped games
   that define it and write the pieces players expect from them, each with `from`.
3. **Write the contract.** Copy [the example](assets/completion.json) to `docs/completion.json`
   and fill it as [the contract format](references/contract-format.md) says. Full game and demo:
   arc, win, lose, endings and what comes after. Tech demo and prototype: `shows`.
4. **Answer every piece.** `how` it appears in this game, or `cut` with the reason. A core piece
   may leave a full game only when `replaced_by` names the built piece that does its job.
5. **Check it.** `python scripts/check_completion.py plan --root .` exits 0 before game code.
   `forjia flow` holds game code until it does.
6. **Build the ending early.** Wire title, last challenge, ending and the screen after it in
   grey boxes as soon as the core loop works, then fill the middle. An ending left for last is
   the first thing cut.
7. **Log it.** The game logs `ending`, `piece` and `shown` through the bot hooks
   (`playthrough-bot`), at the moment the player sees each one.
8. **Prove it.** Write the route whose `level` is `game`, from the title to the state after the
   ending; its `goal` is that last state with `"goal_at": "end"`. Run it with `forjia play run`,
   plus one run that loses, then `python scripts/check_completion.py play --root .`. Several
   endings need one route each.
9. **Look at it.** A fresh reviewer watches the captures of the opening, the climax and the
   ending and answers: does it read as an end, and does the middle lead to it?

## Defaults

| Item | Default | Source |
|---|---|---|
| Deliverable when nothing says otherwise | full game | this skill |
| Arc | opening, middle and climax, on three different progression steps, in that order | common practice |
| Time an ending stays before the next screen | jam 3 s, indie 6 s, aa and aaa 10 s | common practice |
| Own pieces for a genre with no list | jam 2, indie 3, aa 4, aaa 5 | common practice |
| Pieces a jam must answer | only the core ones | common practice |
| Endless game | only with the person's words; each run still ends with a result and a record | this skill |

## Depth by scope

| Scope | What changes |
|---|---|
| jam | One ending of one screen; core genre pieces only; the arc may last five minutes. |
| indie | Every piece answered; one to three endings; the ending has its own scene and music. |
| aa | As indie, plus an epilogue or post-game state, and one route per ending in CI. |
| aaa | As aa, plus every ending captured on video and reviewed by a second reviewer. |

## Review gate

| Check | Command | Pass |
|---|---|---|
| Contract | `python scripts/check_completion.py plan --root .` | exit 0 |
| Played to the end | `python scripts/check_completion.py play --root .` | exit 0: title, opening, middle, climax, ending and the state after it in one run without cheats; lose screen and pieces met |
| Reads as an end | the reviewer's verdict on the captures, in `docs/final-review.md` | accept |

The delivery gate (`release-checklist`) and `forjia flow` rerun the second check.

## Gotchas

| Symptom | Cause | Fix |
|---|---|---|
| Waves go on until the player dies | The loop was the whole design | Name the last wave or boss in `win`, build it first, then the waves that lead to it |
| "Thanks for playing" after the last level | The ending was written as a text screen | Show what changed because of the player; `endings` for the scene |
| A small project ends abruptly | Jam size read as "demo" | A small game shortens the middle, never the ending |
| The contract says demo and the person asked for a game | The model lowered the target | `plan` compares it with the brief; `deliverable_asked` must quote the person |
| The `play` check says the opening was never reached | The route starts in a test scene | Start the `game` route at the title |
| The ending is reached and the game hangs on it | No state after the ending | Return to the title, the results or the world after the ending |
| A tech demo grows menus and a story | Habit from full games | Build only `shows`; the plan has no other tasks |

## Explain to the user

"Before building I wrote down what you asked for and how it ends: how you win, how you lose and
what you see at the end. The game is not finished until a test player goes from the title screen
to that ending. If you wanted a demo or a technical test, I check only what that needs."

## Resources

- `scripts/check_completion.py`: the contract and play checks, and the genre lists; `--help`.
- `assets/completion.json`: a filled contract for a small roguelike with a story.
- `assets/genre-pieces.json`: the pieces of 30 genres; read through `pieces`.
- `references/deliverables.md`: read at step 1, to tell the four kinds apart.
- `references/contract-format.md`: read at step 3, when filling the contract.

## Related skills

- `gamedev-start`: asks or infers the deliverable. `endings`: what the ending says and shows.
- `fun-review`: the core-loop card and its progression. `playthrough-bot`: routes and hooks.
- `release-checklist`: the delivery gate. `prototype-fast`: how to build a prototype quickly.

## Sources

- The genre lists, times and counts are common practice, not published figures; correct them in
  `assets/genre-pieces.json` when a project proves one wrong.
- Planning the ending before the content: interviews in "The Art of Endings", cited in `endings`.
