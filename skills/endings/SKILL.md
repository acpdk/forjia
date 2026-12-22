---
name: endings
description: >
  Plans and checks how a game ends: decides the ending early, keeps the climax playable, gives
  perspective and room to digest, never judges the player's choice, offers multiple endings only
  when they can be delivered, and keeps the ending consistent with the mechanics. Verifies every
  ending is reachable and tied to recorded choices. Use for "how should my game end", final boss,
  epilogue, multiple or secret endings. Not for the branching layout (use narrative-structure)
  or credits and release (use release-checklist).
---

# Endings

Delivers an ending plan (one page per ending) and a story graph where every ending is reachable
and depends on flags the game actually records. The plan fixes the ending early so every act
builds towards it, keeps the climax in the player's hands, and gives the player time to take it
in. The rules come from developers interviewed in Game Informer's "The Art of Endings" (2014).

## When to use

- At the concept or prototype milestone, to fix the destination before content is built.
- When the user asks for a final boss, epilogue, credits sequence, multiple or secret endings.
- When players say the ending "came out of nowhere", "didn't respect my choices" or "felt like a
  cutscene".

**Not this skill:** the branching pattern that leads there (`narrative-structure`), the world and
arcs (`worldbuilding-and-story`), cutscene shots (`cinematics-and-camera`), music for the finale
(`adaptive-music`), release and credits paperwork (`release-checklist`).

## Inputs

1. The story bible (themes, protagonist arc) and the story graph if it exists.
2. `game.yaml`: `scope` and `milestone`.
3. `.forjia/decisions.json`: read it first; ask only the cards in Decision points not recorded
   there.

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
| How should the player feel when the game ends? | satisfied: the conflict and the hero's arc resolve (closed) / moved: the goal is reached at a cost (bittersweet) / thoughtful: the meaning is left to them (open) / surprised: a twist changes what came before, like *Braid* | *Always*, before step 1 |
| One ending or several? | one strong ending your choices colour (cheapest to do well) / two or three endings, each with its own scenes / several, plus a secret ending found by a hint in the world | *Always*, before step 7 |
| How does the final moment play? | the player does the decisive act with the game's core moves / a last choice between values / a quiet final walk, like *The Last of Us* / a cutscene (only for what the player cannot do) | before step 3 |
| What comes after the climax? | a short playable epilogue where the world shows the ending / epilogue slides, one per major choice / letters or messages from characters | before step 5 |
| Where does the player go after the credits? | back to the world with the ending applied (post-game) / new game plus / the title screen with a changed scene | before step 10, indie scope and above |

## Workflow

1. **Plan it now.** Ask the ending-feeling card (Decision points), then write the ending before
   building the middle: what is resolved, what changes for the protagonist, what question is left
   open. Corey May (Ubisoft) starts on the ending as soon as a game is discussed: "You want to
   avoid not knowing where you're going."
2. **Tie it to the theme.** The ending answers (or deliberately reframes) the theme question from
   the bible. If it answers a different question, change one of them.
3. **Keep it playable.** Ask the final-moment card. Put the decisive action in the player's hands:
   a final walk, a last choice, a boss that uses the core verbs. Naughty Dog turned a near-finished
   cutscene in The Last of Us into gameplay; Josef Fares said Brothers' ending would get no
   reaction as a cutscene. Use cutscenes for what the player cannot do.
4. **Give perspective.** Use control to set how the player sees the protagonist in the final
   moments (Druckmann on the walk before the final conversation in The Last of Us).
5. **Leave room to digest.** After a twist or climax, add the quiet space or epilogue the
   after-the-climax card chose, before credits. Jonathan Blow added Braid's epilogue because "there
   needs to be some space for digesting a surprise".
6. **Do not judge.** In choice-driven endings, show the good and the bad of each decision; never
   frame one as "the wrong choice" (Mary DeMarle on Deus Ex: Human Revolution).
7. **Multiple endings only if delivered.** Ask the how-many-endings card. Each ending gets its own
   resolution of the theme and its own content (scene, epilogue state, art). If the budget cannot
   pay for distinct endings, ship one strong ending and let choices colour it (Ken Levine on not
   repeating choice-driven endings until he could deliver them).
8. **Match the mechanics.** The ending must not contradict what the systems taught (a game about
   resource scarcity should not end with an unlimited power-up that trivialises its rules).
9. **Wire it in the graph.** In `story-graph.json`, mark endings with `"ending": true`, list the
   flags each needs in `requires` (use `!flag` for "must not be set"), and set those flags with
   `sets` on the nodes where the player chooses.
10. **Run both gates** (below). Fill `assets/ending-plan.md` per ending, with where the player
    goes after the credits (ask the after-credits card).

## Defaults

| Decision | Default | Source |
|---|---|---|
| When to write the ending | Concept or prototype milestone, before act two content | Corey May in Game Informer (2014) |
| Climax | Playable; cutscene only for what the player cannot do | Druckmann, Fares in Game Informer (2014) |
| After the climax | A quiet section or epilogue before credits | Jonathan Blow in Game Informer (2014) |
| Number of endings | jam 1; indie 1–3; aa/aaa as many as can each be fully delivered | Ken Levine in Game Informer (2014); counts are common practice |
| Tone of choice endings | Each ending shows costs and gains; no "bad choice" verdict | Mary DeMarle in Game Informer (2014) |
| Credits | Skippable after the first view; return the player to a meaningful place (post-game, new game plus or title) | Common practice |

## Depth by scope

| Scope | Deliver |
|---|---|
| jam | One ending, playable final beat, one screen of epilogue. Graph gate only. |
| indie | Ending plan per ending; both gates; epilogue reflects 1–3 recorded choices. |
| aa | Endings reviewed by a second writer; ending playtested by people who did not build it; epilogue states for major flags. |
| aaa | Endings locked at a milestone, with change control; localisation and rating review of each ending; all endings captured as video for review. |

## Review gate

- **Graph integrity** (always): `forjia review narrative-graph story-graph.json`. Pass: every
  ending reachable, no dead ends.
- **Endings tied to choices** (always when there are two or more endings):
  `python scripts/check_endings.py story-graph.json [--json]`. Pass: exit 0; every ending is
  reachable with its required flags, every required flag is set by some node, every ending
  requires at least one flag, and no two endings require the same flags.
- **Ending plan** (indie and up): `assets/ending-plan.md` filled for each ending, including the
  playable beat and the digest space.

## Gotchas

- Ending written last → themes do not resolve, set-ups dangle → plan it at concept; revise later.
- Final choice that ignores 20 hours of choices → players feel cheated → `requires` must include
  flags from earlier acts, not only the last node.
- "Bad ending" framed as failure → players reload instead of reflecting → show consequences
  without a verdict.
- Endings that differ only by a line of text → counted as several endings, delivered as one →
  merge them or give each its own content.
- Climax as a long cutscene → emotional distance → make the decisive act playable.
- Credits roll seconds after a twist → no time to process → add the digest space.
- "How should it end?" asked as an open question → a non-expert stalls → ask a card with
  concrete kinds of ending and example games, plus "Other".
- A flag set only on a path that also blocks the ending → unreachable ending → the script reports
  it; move where the flag is set.

## Explain to the user

"I planned your ending now so everything we build leads to it. The last big moment stays in the
player's hands, and there is a short calm moment afterwards so it can sink in. I also checked
that every ending can be reached and depends on choices the player really made."

## Resources

- `assets/story-graph.json`: example graph with flags and two endings.
- `assets/ending-plan.md`: one-page plan per ending.
- `scripts/check_endings.py`: the flag-aware reachability check; run after every graph change.
- `references/ending-patterns.md`: read when choosing the kind of ending (closed, open,
  bittersweet, cliffhanger, post-game) or designing epilogue slides.

## Related skills

- `narrative-structure`: the branching pattern and graph format.
- `game-completion`: whether this delivery owes an ending, and the bot proof it is reached.
- `worldbuilding-and-story`: theme question the ending answers.
- `cinematics-and-camera`: shots for the non-playable parts.
- `adaptive-music`: the musical arc of the finale.
- `release-checklist`: credits and shipping.
- `decision-cards`: how every question here is asked.

## Sources

- Kimberley Wallace, "The Art of Endings: Tales of Ending a Game", Game Informer, 9 April 2014,
  https://gameinformer.com/b/features/archive/2014/04/09/the-art-of-endings-tales-of-ending-a-game.aspx
- Last verified: 2026-12-17.
