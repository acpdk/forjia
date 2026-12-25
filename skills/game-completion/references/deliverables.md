# The four deliverables

## Which one was asked for

| Kind | The person says | What they want to hold at the end |
|---|---|---|
| `full-game` | "a game", "a small game", "a jam game", "a roguelike", a pitch with no other word | Something a stranger can start, finish and talk about, at any size |
| `demo` | "a demo of my game", "a Steam demo", "a vertical slice", "the first level to show" | One polished part that closes on purpose and makes people want the rest |
| `tech-demo` | "a tech demo", "show the water shader", "test how many enemies it holds", "a benchmark" | One technical thing, seen or measured |
| `prototype` | "a prototype", "is this fun?", "try the mechanic", "a quick test" | An answer to a question; it may be thrown away |

- "Demo" alone is ambiguous: it can mean a part of a bigger game, a technical test or a small
  game. If the rest of the message does not settle it, ask the card.
- Size words ("small", "simple", "short", "jam") set `scope`, never the deliverable.
- `reach` is a different answer: a trial (`one-level`, `few-levels`) builds the first part of a
  full game. It closes like a demo until `extend` grows it, and then it owes the full game.

## What each one owes

| | full-game | demo or trial | tech-demo | prototype |
|---|---|---|---|---|
| Opening, middle, climax | the whole game's | the slice's own | no | no |
| Ending | win or story; one per planned ending | a closing that says what the whole game holds | no | no |
| Win and lose | yes; no-lose needs its reason | yes | no | no |
| Genre pieces | every core one | core ones, or `later` | no | no |
| Story resolved | when the brief has a story | the question raised, not answered | no | no |
| Levels, depth, feature QA, music | yes | yes | no | no |
| Fun gate | yes | yes | no | yes |
| Each item of `shows` working, with its measure | no | no | yes | yes |
| Opens, can be left, credits | yes | yes | yes | yes |

## Growing one into another

The person asks for the full game after a demo, tech demo or prototype: write the new
`deliverable` in the brief with the date in `notes`. A trial uses `orchestrate.py extend`. For the
other kinds make a new plan (`orchestrate.py init --force`), because most of the work of a full
game was never planned; keep the code that proved itself.
A three.js prototype moves to the engine of the finished game first (`gamedev-start`,
prototype-to-engine reference): its decisions, numbers and assets go across, its code is rewritten.
