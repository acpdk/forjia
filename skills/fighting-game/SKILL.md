---
name: fighting-game
description: >
  Designs and builds fighting games: frame data (startup, active, recovery, hitstun,
  blockstun), frame advantage on hit and block, punishable and safe moves, links, true
  blockstrings and infinite loops, hitboxes and hurtboxes, input buffers and motion inputs,
  cancels, throws, juggles with limits, character archetypes, training mode and rollback
  netcode. A script computes advantage for a move list and flags loops and punishable moves.
  Use for fighting games, beat 'em ups with versus, "this move is broken", frame data,
  combos. Not for single-player combat design (use combat-design) or the network layer
  (use rollback-netcode).
---

# Fighting game

Delivers a fighting game whose interactions are readable and fair: move lists in
`docs/moves/<character>.json` checked by `scripts/frame_advantage.py`, hitbox rules, input
handling with buffers and motion inputs, a combo system with limits, a training mode that shows
the data, and rollback-ready simulation.

## When to use

- One-on-one or small-team versus fighting games, platform fighters, versus modes inside other
  games.
- "This move is broken", "I can't punish that", "infinite combo", "inputs get eaten", "motion
  inputs are hard", "frame data", "how do combos work".

**Not this skill:** single-player melee, enemy telegraphs and encounters (`combat-design`);
hit-stop, shake and juice (`game-feel`); animation principles for attacks (`animation`); the
network session (`rollback-netcode`); input remapping menus (`input-systems`).

## Inputs

1. `docs/game-sheet.md`, `docs/pillars.md`, `.forjia/decisions.json`: 2D or 3D, roster size,
   input style.
2. `game.yaml`: engine, fixed frame rate (60 fps simulation is the genre standard).
3. Choose data formats, buffer sizes and box layouts yourself and say what you chose; ask only
   the card below.

## Decision points

Ask each as a decision card (`decision-cards`): the options below, recommended first, and
always a free "Other" option.

In a one-shot run (`collaboration.mode: oneshot` or `phased`) ask none of these: take the
recommended option, record it with `"auto": true`, and let scripted bot matches in training
mode stand in for the person's play tests in step 9.

| Question | Options (recommended first) | Ask when |
|---|---|---|
| How are special moves entered? | Simple buttons plus a direction, motion inputs optional for a small bonus (easy to start) / Classic motion inputs (quarter circles, charge) / One-button specials, auto combos (party) | *Always*, at step 5 |

## Workflow

1. **Character archetypes**: rushdown, zoner, grappler, all-rounder; each with a game plan and
   a weakness written in one line.
2. **Move list** in `docs/moves/<character>.json` from `assets/moves.json`: startup, active,
   recovery, hitstun, blockstun, damage, guard (high, mid, low, throw), cancels.
3. **Check**: `python scripts/frame_advantage.py docs/moves/<character>.json`. Fix infinite
   loops, check that every character has a safe option and that big moves are punishable.
4. **Boxes**: hurtboxes follow the body and extend with attacking limbs (so pokes can be
   whiffed and punished); hitboxes only on active frames; throw boxes separate; pushboxes keep
   characters apart.
5. **Inputs**: read input every simulation frame; buffer presses for a few frames; motion
   input parser with leniency (a quarter circle within about 10 to 15 frames); priority rules
   when inputs overlap (specials over normals); mirror directions when sides switch.
6. **Combos**: links from on-hit advantage, cancels (normal → special → super), juggles with a
   gravity or juggle-point limit, damage scaling per hit, a hitstun decay or combo limit so no
   loop is infinite.
7. **Defence**: blocking high and low, throws and throw techs, a defensive option against
   pressure (pushblock, burst, parry) with a clear cost.
8. **Simulation**: fixed 60 fps, deterministic, state saved and loaded for rollback
   (`rollback-netcode`, `deterministic-simulation`).
9. **Training mode**: frame advantage display, hitbox view, input history, recording and
   playback of the dummy; bots replay recorded sequences to test punishes.

## Defaults

| Decision | Default | Source |
|---|---|---|
| Simulation | 60 fps fixed | Common practice in the genre |
| Fastest normal | 3 to 5 frames startup | Common practice |
| Input buffer | 3 to 6 frames for button presses | Common practice |
| Advantage formula | Stun - (active frames left after the hit + recovery); hits on the first active frame | Common practice frame data convention |
| Safe on block | Advantage above minus the fastest normal's startup | Common practice |
| Damage scaling | 10 % less per hit after the second, floor around 20 to 30 % | Common practice |

## Depth by scope

| Scope | Deliver |
|---|---|
| jam | 2 characters, 5 moves each, checked list, simple specials. |
| indie | 4 to 8 characters, checked lists, combo limits, training mode, local versus, rollback online. |
| aa | Larger roster, ranked online, replays, spectating, balance patches from match data. |
| aaa | Esports features, frame data in game, extensive tutorials, cross-play. |

## Review gate

- **Move lists** (always): `python scripts/frame_advantage.py docs/moves/<character>.json
  --json` exits 0 for every character.
- **Punish test** (indie and up): a bot blocks each move marked punishable and punishes it with
  the fastest move in training mode; a log shows the punish lands every time.
- **Input test** (always): scripted motion inputs at the leniency edge are recognised; inputs
  one frame outside are not.

## Gotchas

- Infinite combo → on-hit advantage covers the move's own startup with no decay → hitstun
  decay or juggle limits.
- Endless pressure → a move plus on block enough to repeat itself → the script flags it; cut
  blockstun or add pushback.
- Specials come out by accident → motion window too long or no priority rules → shorter window,
  normals win when the last direction is neutral.
- Inputs dropped online → input read at render rate or lost on rollback → read per simulation
  frame and store in the input log.
- Whiffed moves cannot be punished → hurtbox does not extend with the limb → extended hurtboxes
  during active and recovery.
- Side switch breaks motion inputs → directions not mirrored per side at read time → mirror
  when the character faces left.

## Explain to the user

"Every attack now has exact timing numbers, and a script works out who can act first after it
hits or is blocked. It catches moves that could be repeated forever and checks that big
attacks can be punished, and the training mode shows these numbers so players can learn
them."

## Resources

- `assets/moves.json`: example move list for one character.
- `scripts/frame_advantage.py`: advantage on hit and block, punishable moves, true
  blockstrings and infinite loops; run after every frame data change.
- `references/fighting-recipes.md`: read when writing the input parser, hitbox data, combo
  limits or training mode.

## Related skills

- `rollback-netcode`, `deterministic-simulation`: online play.
- `combat-design`: shared ideas about telegraphs and risk.
- `animation`: frame data from animation.
- `game-feel`: hit-stop and impact.
- `input-systems`: device handling and remapping.
- `decision-cards`: how every question here is asked.

## Sources

- Frame data conventions as published by the community (for example the Street Fighter and
  Tekken frame data sites) and in official training modes.
- Infil, "Fighting Game Glossary": https://glossary.infil.net/
- Tony Cannon, GGPO (rollback for fighting games): https://github.com/pond3r/ggpo
- Buffer sizes, scaling and startup ranges are common practice.
- Last verified: 2026-12-19. `frame_advantage.py` is tested on fixtures.
