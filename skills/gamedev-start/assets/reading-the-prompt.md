# Reading the opening prompt

Contents: why, the six readings, the card plan, how to ask, when the person's ask
works against their goal, four kinds of message, the record.

Most people do not write a good first prompt. They write three words ("make me a zombie
game"), they leave out what matters most to them, and they ask for things that work against
their own goal ("an open-world MMO by myself this month"). The kickoff still has to end in a
game they love. So read the opening message, however short, before showing any card, and turn
it into a card plan: what is answered, what you can infer from their words, and what is still in
doubt. Ask every doubt, whatever field it is in, and nothing the message already settles.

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
6. **Limits.** Asks that cannot be built, finished or kept alive, or that contradict each other or
   the person's goal (see below).

## The card plan

The person decides what the game is and what it includes. Your job is to read it in their words,
and to ask wherever the words leave a doubt. Go through every card of the
[one-shot round](interview.md#one-shot-round) and put it in one of four groups:

| Group | When | What happens |
|---|---|---|
| Answered | The message says it clearly | Not asked. Recorded with `"kickoff": true, "from_prompt": true`. Read back on the start card |
| Inferred | Implied with high confidence: one reading only, and you can quote the words | Not asked. Recorded with `"kickoff": true, "inferred": true` and a `reason` that quotes the words. Shown on the start card as "I assumed ... because you said ..." |
| Asked | Any doubt: nothing in the message settles it, or two readings fit; and every permission | A card |
| Decided | Only how the work is done, which the person did not mention and cannot see in the game: engine version, file formats, folders, polish level, token budget, measurable checks | Not asked. Take the option the goal favours, else the recommended one. Recorded with `"kickoff": true, "inferred": true` and a `reason`. Shown on the start card as "I chose ..." |

**Never decide these alone**: the kind of delivery, size, 2D or 3D, genre, look, device, the
weakest machine it must run on, and everything the game includes (levels, story, cinematics,
voices, combat, enemies, economy, multiplayer, music, sound effects, languages, store pages). Each
is answered, inferred with a quote, asked, or left to you by the person in so many words. The
brief's `settled` object records which, and `orchestrate.py check-brief` refuses a brief with a
gap. A recommended option is a suggestion on a card, not an answer.
No story because it is a jam, voices because it is big, this computer as the target: each gives the
person a game they did not choose.

**What they rule out stays out.** "No music", "no story", "no HUD", "without cutscenes" is an
answer like any other: record it, build without it, and never add it back because the genre or a
default has it. Say the trade-off once, in one sentence, when it matters, then do what they said.
What has no field of its own goes to `constraints` in their words.

Permissions are never inferred or decided as yes: installing tools, paid tools, keys for
online asset services and computer use. Ask the install-tools card always. Ask the others only
when the plan would use them; otherwise the safe default (free only, no keys, no computer use)
goes on the start card as "I will not ...".

## How to ask without tiring the person

Ask every doubt, and make answering quick:

- **Read first.** A doubt the message already settles is not a doubt. Asking what they said is as
  bad as deciding what they did not say.
- **Join related doubts in one card.** Everything the game may include goes in one content card
  built from the pitch ("What should the game have?"), as complete sets to pick from, or as a list
  to tick when the tool allows several answers. Name only what is open.
- **Prompts of up to four cards**, the ones that change the game most first:
  1. The seed, when the message holds none (ask once more with the narrowest prompt before
     writing one yourself, `game-soul`).
  2. What game it is: when the message gives no genre or idea, the idea card
     (`game-soul`, finding the idea reference): three ideas searched from whatever the message
     holds, none recommended, not an open "describe your game". People without a clear idea choose well from
     good options and badly from a blank page. When the words leave open whether it is a full
     game, a demo, a tech demo or a prototype, ask that here too.
  3. Device and the weakest machine, playing together, 2D or 3D, size, look.
  4. The content card, then the engine and tools card.
  Use each answer to settle later doubts before showing the next prompt: a pitch picked from a
  card usually settles genre, dimensions and half of the content.
- **A way out on every prompt.** The last prompt option is "You decide the rest". It settles every
  open choice as `delegated`, with their words, and goes straight to the start card. "You
  decide" on one card settles that card only. It never covers a permission, and never leaves
  music or sound out.
- **The start card** comes last: every answer in one short paragraph, the seed first, each
  inferred or decided answer marked as such, and what the game will and will not include, then
  "Start now (recommended)" / "Change something" / Other. "Change something" asks only the
  cards the person names, then the start card again. Never re-run the whole interview.
- A detailed prompt can reach the start card with only the install-tools card.
- Step-by-step (`guided`) mode keeps this reading: the guided cards still skip what the
  message answered or implies with high confidence.

## When the ask works against the goal

The person decides the vision; you bring the judgment they may not have. When a literal ask
would hurt what they clearly want, do not obey it silently and do not lecture. Judge it with
`viability-check` (can it exist, be finished, be kept alive, hold together). Put the version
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

The person may keep their ask after reading the trade-off, and then you build it as well as it can be
built and report the gap honestly. Only what cannot be true, whatever the effort, is not an option: say
which part, and agree on the nearest honest version. Each limit you told goes to the brief's
`viability`, with their answer, and the start card reads it back in one line.

## Four kinds of message

| The message | Said | Implied (high) | Ask |
|---|---|---|---|
| Only "make me a game", in any language | a game, so a full game | nothing else | First prompt: the seed, alone. Then the idea card, with PC or mobile, the weakest machine and "you decide the rest". Next, built from the idea they picked: size, look, the content card, engine and tools. After "you decide the rest", the rest is `delegated` |
| A tone, a subject of their own and a device | the device; the subject is the seed | what the tone excludes (a cozy game has no harsh fail state and no combat); on a phone: portrait, one hand, short sessions, their phone as the weakest machine | Which moment of that subject they would tell a friend about, then the idea card, then what the idea leaves open (story or none, languages), engine and tools |
| A named game, friends online and "AAA", on a computer with integrated graphics | dimensions, genre, online, AAA | the feel of the named game, PC, combat and enemies | Conflict: AAA on this computer, and online raises the size. The seed; the AAA look card with a stylised look that runs well here recommended; online or local co-op with the cost of online in one sentence; the weakest machine among the friends; then story, engine and tools |
| A size, a subject, a story and "no music" | all four; record "no music" as said and build it silent | nothing else | How the story is told (a short intro and ending is recommended at any size, longer cinematics, or none), device, look, engine and tools |

## The record

Write the card plan to `.forjia/decisions.json` as you go (`decision-cards`): `from_prompt`
for said, `inferred` with a quoting `reason` for implied and decided, plain `kickoff` for asked
and for what they left to you. Copy the source of each choice that is the person's to the brief's
`settled` (`said`, `implied`, `asked` or `delegated`, with their words).
Every entry carries `"kickoff": true`. The start card's read-back is built from this log, so
nothing the person sees there is missing from it.
