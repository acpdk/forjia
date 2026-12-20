---
name: design-pillars
description: >
  Turns a game idea into a design that decisions can be checked against: target aesthetics
  from the MDA framework, three design pillars, the core loop and a feature-to-pillar
  traceability table, written as the design section of the GDD and scaled by scope. Use when
  the user starts a game, asks "what should my game be about", "is this feature worth it",
  "write the GDD" or the game feels unfocused. Not for scope tiers and milestones (use
  scope-and-milestones) or story and lore (use narrative-structure).
---

# Design pillars

Deliver the design section of the game design document (GDD): what the player should feel, the
three pillars that protect that feeling, the loop the player repeats, and a table that ties every
feature to a pillar. A checker script proves the section is complete. Every later craft skill
(levels, combat, economy, story) reads this section to decide what to build and what to cut.

## When to use

- A new project after `gamedev-start` has written `game.yaml`, before any level, system or asset.
- The user proposes a feature and you must decide whether it belongs.
- The game feels unfocused, "has too much", or playtests say "I don't know what this game is".
- A milestone review (`scope-and-milestones`) needs the feature list re-prioritised.

**Not this skill:** scope tiers, milestones and schedules (`scope-and-milestones`); story,
characters and lore (`narrative-structure`, `worldbuilding-and-story`); numbers and economy
(`economy-and-balancing`); genre conventions (upstream genre skills such as `platformer`, `rpg`).

## Inputs

- `game.yaml`: `game.pitch`, `genre`, `scope`, `targets`, `multiplayer`. Validate with
  `forjia project validate`.
- Any existing `docs/design.md`, reference games the user named, and the game sheet from
  `game-sheet-template` if it exists.
- `.forjia/decisions.json`: read it first; ask only the cards in Decision points not recorded
  there. Reference games the person names go into the feeling card's options.
- Decide the rest yourself (loop shape, priorities) and say what you chose.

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
| What should players feel when they stop playing? | the one or two MDA aesthetics closest to the pitch first, from: Challenge (overcome something hard, like *Celeste*) / Discovery (explore and find secrets, like *Outer Wilds*) / Narrative (a story that moves them) / Expression (build and leave their mark, like *The Sims*) | *Always*, before step 1 |
| What must this game never become? | never unfair (failure always has a clear cause) / never grindy (no repetition without new choices) / never cluttered (one clear thing to do at a time) | before step 3 |
| How long is a typical play session? | short bursts of a few minutes / an evening session / long sittings of hours | before step 4, indie scope and above |
| This feature serves no pillar. What do we do? | cut it (keeps the game focused) / keep it as "could", only if time is left / add a pillar for it (changes what the game is about) | at step 6, when a feature maps to no pillar |
| Do these pillars and this loop describe your game? | yes, build on them (recommended once the checker passes) / change one pillar / rethink the feeling first | *Always*, at step 8 |

## Workflow

1. **Pick target aesthetics first.** Ask the feeling card (Decision points), then choose one to
   three of the eight MDA aesthetics (Sensation, Fantasy, Narrative, Challenge, Fellowship,
   Discovery, Expression, Submission) from the answer. Designers work from aesthetics back to
   mechanics; players meet them the other way round, so start where the player ends. See [MDA and
   aesthetics](references/mda-and-aesthetics.md).
2. **Write the player fantasy** in one sentence in the player's words ("I am a ... who ...").
3. **Write three pillars.** Ask the "never become" card; it sharpens them. Each is a short name
   plus one sentence that can reject a feature. Test each pillar: name a plausible feature it would
   cut. A pillar that cuts nothing ("fun combat", "great graphics") is a wish; rewrite it.
4. **Write the core loop** as three to five actions the player repeats every 30 seconds to a few
   minutes; the last action feeds the first. For indie scope and above, ask the session-length
   card, then add the session loop and the meta loop.
5. **Map mechanics to dynamics to aesthetics** in the MDA table: for each mechanic, the behaviour
   you expect and the aesthetic it serves. This is where you predict; playtests confirm.
6. **Fill the traceability table.** Every feature names the pillars it serves and a priority
   (must, should, could, cut). A feature that serves no pillar: ask the cut card.
   Every pillar needs at least one must or should feature, or the game does not deliver it.
7. **Copy [the template](assets/gdd-design-section.md)** to `docs/design.md` in the game project,
   fill it, and run `python scripts/check_pillars.py docs/design.md`.
8. **Show the user** the fantasy, aesthetics, pillars and loop in plain words (see Explain to the
   user) and ask the approval card. Vision decisions are theirs.
9. **Hand off.** Record the pillars in the game sheet; tell `scope-and-milestones` the must list.

## Defaults

| Item | Default | Source |
|---|---|---|
| Target aesthetics | 1–3 primary out of the eight MDA kinds | Hunicke, LeBlanc, Zubek 2004 |
| Pillars | 3, each one sentence that can reject a feature | common practice |
| Core loop | 3–5 actions, closes on itself, repeated every 30 s – few minutes | common practice |
| Feature priority | must / should / could / cut (MoSCoW) | common practice |
| Unmapped feature | cut, or justify by adding a pillar the user approves | common practice |
| First playable test | does the core loop alone produce the target aesthetic? | MDA method |
| Length | jam: half a page; indie: 1–3 pages; aa/aaa: a page per pillar plus appendices | common practice |

## Depth by scope

| Scope | What changes |
|---|---|
| jam | Fantasy, one or two aesthetics, three pillars, core loop, a must list of 3–5 features. One page. No meta loop. |
| indie | Full template: MDA table, session and meta loops, traceability for every feature; re-run the check each milestone. |
| aa | One page per pillar with reference games and anti-examples; traceability is the source of the backlog; second reviewer signs off pillars. |
| aaa | Pillars are frozen at concept sign-off and changed only by the person owning the vision; each feature team keeps its own traceability table that rolls up; pillar review at every milestone gate. |

## Review gate

| Check | Artifact | Pass |
|---|---|---|
| Section complete | `python scripts/check_pillars.py docs/design.md --json` | exit 0: known aesthetics (≤ 3), three pillars, loop ≥ 3 steps, every feature mapped, every pillar served, no placeholders |
| User approved the vision | the user's reply quoted in the game sheet | a yes, or changes applied and re-checked |
| Loop proven (indie and above, at prototype) | `forjia engine capture` of the loop running and `playtesting` issue log | players repeat the loop unprompted; observations name the target aesthetic |

## Gotchas

- **Pillars are adjectives** ("fun", "polished", "immersive") → they cut nothing → rewrite as a
  demand: "every room hides one secret worth backtracking for".
- **Starting from mechanics** ("a game with crafting") → the feeling is accidental → choose the
  aesthetic first, then the mechanics that cause it.
- **Too many aesthetics** → every feature serves something → keep three at most; the rest are
  side effects.
- **Five or more pillars** → nothing is ever cut → merge until three remain.
- **Features with no pillar kept "because they're cool"** → scope creep → cut them or let the user
  add a pillar knowingly.
- **A pillar nobody builds** → the game promises what it lacks → the checker fails until a must or
  should feature serves it.
- **Open questions like "what should it feel like?"** → a non-expert stalls → ask a card with
  concrete feelings and example games, plus "Other" for their own words.
- **Writing a 60-page GDD for a jam** → nobody reads it → follow Depth by scope.
- **Changing pillars silently mid-production** → earlier work stops fitting → pillar changes are a
  user decision, recorded with date and reason.

## Explain to the user

"I wrote down what your game is for: the feeling it should give (for example challenge and
discovery), three rules that every feature must follow, and the loop the player repeats. Every
feature now points to one of those rules, so when we're short on time we know what to cut first."

## Resources

- [MDA and aesthetics](references/mda-and-aesthetics.md): read at step 1 and step 5 to choose
  aesthetics, find mechanics that tend to produce them, and see example pillars.
- [Loops and traceability](references/loops-and-traceability.md): read at steps 4 and 6 for loop
  shapes per genre, session and meta loops, and how to prioritise and cut.
- [GDD design section template](assets/gdd-design-section.md): copy at step 7.
- `scripts/check_pillars.py`: run at step 7 and at every milestone. `--help`, `--json`; exit 0 pass,
  1 problems, 2 bad input.

## Related skills

- `mechanics-design`: the rules, verbs and systems that deliver the pillars.
- `fun-review`: turns the core loop into a card with reasons, references and anti-patterns before code.
- `find-the-fun`: proving the core loop is fun before production.
- `design-lessons`: proven patterns and anti-patterns to propose and avoid.
- `gamedev-start`: writes `game.yaml` and runs this skill for new projects.
- `scope-and-milestones`: turns the must list into milestones per scope tier.
- `narrative-structure`, `worldbuilding-and-story`: story and world that serve the Narrative and
  Fantasy aesthetics.
- `level-design`, `combat-design`, `economy-and-balancing`: build the mechanics; read the pillars first.
- `playtesting`: confirms whether the dynamics produce the target aesthetics.
- `decision-cards`: how every question here is asked.

## Sources

- Hunicke, LeBlanc, Zubek, "MDA: A Formal Approach to Game Design and Game Research", AAAI
  Workshop on Challenges in Game AI, 2004: https://users.cs.northwestern.edu/~hunicke/MDA.pdf
- Last verified: 2026-12-17.
