# Reading the opening prompt

Contents: why, the six readings, the card plan, the question budget, when the person's ask
works against their goal, worked examples, the record.

Most people do not write a good first prompt. They write three words ("make me a zombie
game"), they leave out what matters most to them, and they ask for things that work against
their own goal ("an open-world MMO by myself this month"). The kickoff still has to end in a
game they love. So read the opening message, however short, before showing any card, and turn
it into a card plan: what is answered, what you can infer, what you decide, and the few things
you must ask. Ask few questions, and make each one count.

## The six readings

Read the whole message, word by word, and write each finding into the card plan below. A
one-line prompt still gives an answer for most rows.

1. **Said.** Answers the person wrote in so many words: "3D", "for my phone", "pixel art",
   "with my friends online", "one shot". These are `from_prompt`.
2. **Implied.** Answers the words point to without saying them. Infer each one only from
   evidence you can quote, and give it a confidence: high (one reading only) or low (two
   readings fit).
   - "for my son, he is 7" → audience a child: no gore, simple controls, short sessions,
     readable text or none.
   - "to play on the bus" → mobile, portrait, sessions under 10 minutes.
   - "like the games I played as a kid on the SNES" → 2D, faithful 16-bit style family.
   - "scary", "creepy" → horror tone; "cozy", "relaxing" → no fail state or a soft one.
   - "with my girlfriend on the sofa" → local co-op, two gamepads or one keyboard.
   - "for a jam this weekend" → jam size, the jam's theme is the seed's first source.
   - "I want to sell it on Steam" → PC, Steam store card, indie size at least.
   - A named game ("like Hollow Knight") → its genre and the feel the person names, never a
     copy of its characters, world, art or levels: take the mechanics and the feeling only.
3. **Why.** The goal behind the request: a gift, learning, selling, a jam, fun with friends,
   a portfolio piece, a memory to keep. The goal decides the recommended option of every card
   the prompt does not answer: a gift for a child favours short and bright, a portfolio piece
   favours one polished level (`reach: one-level`), selling favours a proven genre with a
   clear hook.
4. **Soul seed.** Anything true and personal in the message: a place, a person, a pet, a job,
   an obsession, a memory. It is the most valuable word in the prompt (`game-soul`). Keep it
   verbatim; never paraphrase it into something generic.
5. **What they want to hold at the end.** A full game, a demo, a tech demo or a prototype
   (`game-completion`, deliverables reference). "A game", "a small game", "a jam game" → a full
   game with an ending, however small. "Show the water", "test 500 enemies" → a tech demo.
   "See if this is fun" → a prototype. "A demo" alone fits several: ask. Quote the words.
6. **Conflicts.** Asks that contradict each other or the person's goal (see below).

## The card plan

Go through every card of the [one-shot round](interview.md#one-shot-round) and put it in one
of four groups:

| Group | When | What happens |
|---|---|---|
| Answered | The message says it clearly | Not asked. Recorded with `"kickoff": true, "from_prompt": true`. Read back on the start card |
| Inferred | Implied with high confidence, quoted evidence | Not asked. Recorded with `"kickoff": true, "inferred": true` and a `reason` that quotes the words. Shown on the start card as "I assumed ... because you said ..." |
| Decided | Not in the message, and a different answer would not change the game the person pictures (engine, polish, token budget, screens, languages, store pages, finished checks, content counts) | Not asked. Take the option the goal favours, else the recommended one. Recorded with `"kickoff": true, "inferred": true` and a `reason`. Shown on the start card as "I chose ..." |
| Asked | Not answered or inferable, and a different answer would change the game the person pictures; or a permission | A card in the key-questions prompt |

Permissions are never inferred or decided as yes: installing tools, paid tools, keys for
online asset services and computer use. Ask the install-tools card always. Ask the others only
when the plan would use them; otherwise the safe default (free only, no keys, no computer use)
goes on the start card as "I will not ...".

## The question budget

- **One key-questions prompt**, before the start card, with at most four cards, grouped in one
  prompt when the tool shows several at once. Rank the cards in the "Asked" group by how much
  each changes the game and keep the top ones:
  1. The seed, when the message holds none (ask once more with the narrowest prompt before
     writing one yourself, `game-soul`).
  2. What game it is: when the message gives no genre or idea, one card with three concrete
     pitches built from whatever the message holds (each a genre, a hook and an example
     game), not an open "describe your game". People without a clear idea choose well from
     good options and badly from a blank page.
     When the words leave open whether it is a full game, a demo, a tech demo or a prototype,
     ask that card here too: it changes what gets built more than any other answer.
  3. Device (PC or mobile), when nothing implies it.
  4. Playing together, when nothing implies it and the pitch could go either way.
  5. 2D or 3D, size and reach, when the pitch does not settle them.
  The install-tools card counts toward the four. Everything that did not fit is decided and
  shown on the start card.
- **The start card** comes next: every answer in one short paragraph, the seed first, each
  inferred or decided answer marked as such, then "Start now (recommended)" / "Change
  something" / Other. The person can change anything there, so a wrong guess costs one tap,
  not a lost game.
- **"Change something"** asks only the cards the person names, then the start card again.
  This is the only second round. Never re-run the whole interview.
- A detailed prompt can reach the start card with no key questions at all, or only the
  install-tools card. That is the goal, not a shortcut.
- Step-by-step (`guided`) mode keeps this reading: the guided cards still skip what the
  message answered or implies with high confidence.

## When the ask works against the goal

The person decides the vision; you bring the judgment they may not have. When a literal ask
would hurt what they clearly want, do not obey it silently and do not lecture. Put the version
that serves their goal as the recommended option, keep their literal ask as the second option,
and give the trade-off in one sentence.

| The ask | The problem | Recommended option |
|---|---|---|
| "An open-world MMO" for one person | Years of work, servers, moderation | The same world and feeling, single-player or small co-op, one region first (`reach: one-level`) |
| "Like Minecraft but better" | A copy of a named game, no own idea | Its core feeling with an odd rule from their seed (`game-soul`) |
| "Realistic, AAA" on a laptop with no dedicated GPU | The editor and the game will not run well | A stylised realism or toon family that runs on the computer, with the reason |
| "Pixel art" and "photorealistic" in one message | Two looks that cancel out | Ask the look card with both, each described, and a blend (HD-2D) as the third |
| "Every genre in one game" | No core loop | One genre for the core loop, the others as short moments |
| "For tomorrow" with an aa-size pitch | The run cannot finish in time | The same idea at jam size, the rest as a later extension |

Never turn this into a refusal: the person may keep their ask after reading the trade-off, and
then you build it as well as it can be built and report the gap honestly.

## Worked examples

**"hazme un juego"** (make me a game). Said: nothing. Implied: nothing. Ask: the seed, three
concrete pitches (each a genre, a hook, an example game), PC or mobile, install tools. Decide
the rest (one shot, the whole game, 2D, indie, Godot, balanced budget) and show it on the start
card.

**"a cozy game about my grandmother's bakery, for my phone"**. Said: device mobile, seed
"my grandmother's bakery". Implied (high): cozy tone, no harsh fail state, portrait one hand,
short sessions, 2D. Ask: what game it is (three pitches: a bakery management sim, a recipe
puzzle, a slice-of-life story), install tools. Decide the rest.

**"Quiero un shooter 3D tipo Doom para jugar con mis amigos online, AAA"** on a laptop with
integrated graphics. Said: 3D, shooter, online multiplayer, AAA. Implied (high): fast arena
FPS feel, PC. Conflict: AAA on this computer; online raises the size. Ask: the seed, the AAA
look card with "a stylised look that runs well here" recommended, online or local co-op with
the cost of online in one sentence, install tools.

## The record

Write the card plan to `.forjia/decisions.json` as you go (`decision-cards`): `from_prompt`
for said, `inferred` with a quoting `reason` for implied and decided, plain `kickoff` for asked.
Every entry carries `"kickoff": true`. The start card's read-back is built from this log, so
nothing the person sees there is missing from it.
