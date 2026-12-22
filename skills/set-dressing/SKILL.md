---
name: set-dressing
description: >
  Dresses game places so they look lived in: who uses the place, what happened there, which things
  they left and where, wear and dirt with a cause, variants instead of copies, clusters and empty
  rest, clear paths. A script lays things out in believable groups and finds repeated copies,
  floating or crossing props, even spreading and blocked paths. Use for "the level looks empty",
  "too many identical boxes", "make it feel lived in", props, clutter or scenery. Not for the
  layout of the level (use level-design), light (use lighting-and-mood) or making one model (use
  model-sourcing).
---

# Set dressing

Delivers a dressing spec per place (`docs/dressing/<place>.json`: its story, groups of things, wear
and rest), a layout that passes `scripts/dress_place.py check`, and the place dressed in the engine:
a player who stops there can say who uses it and what happened, and sees no two equal copies.

## When to use

- A greybox that plays well and now needs its scenery, or a level that looks empty or generic.
- "The boxes repeat", "it looks like a demo", "nobody lives here".
- Giving a room, street, camp, ruin or ship its props, clutter, dirt and signs of use.

**Not this skill:** routes, gates and guidance (`level-design`), the stories to tell
(`worldbuilding-and-story`), light (`lighting-and-mood`), where the frame looks
(`composition-and-framing`), making or finding each model (`model-sourcing`, `free-assets`),
surface textures (`texture-painting`), plants over large ground (`vegetation-foliage`).

## Inputs

1. `game.yaml`: engine, `dims`, `scope`, targets; the brief's `style_family` and `visual_target`.
2. `docs/art-direction.md` and `docs/style-bible.md`: shapes, materials, how much detail the style
   wants. A minimal style gets fewer things, never careless ones.
3. The level that already plays: walls, paths, doors, landmarks (`docs/levels/level-<n>.json`).
4. The Environmental stories table of the story bible, when the game has a story. Without a story,
   the place still has a user and a use: write them.
5. `.forjia/decisions.json`.

## Decision points

Ask each as a decision card (`decision-cards`): the options below, recommended first, and always a
free "Other" option.

In a one-shot run (`collaboration.mode: oneshot` or `phased`) ask none of these: take the option
the brief, the style bible or the style family implies, else the recommended one, and record it
with `"auto": true`.

| Question | Options (recommended first) | Ask when |
|---|---|---|
| How full should the places be? | Lived in: groups of things with quiet space between / Sparse: a few telling objects / Packed: crowded and rich | *Always*, before step 2 |
| How worn should this world look? | Used: marks where hands, feet and rain reach / New and clean / Ruined | Before step 4 |

## Workflow

1. **Write the place's story** in three facts: `who` uses it and for what, what `happened` lately,
   what is true `now`. Facts, not moods: "she covered half the delivery and ran inside", not "a
   mysterious alley". Every object below must come from one of them.
2. **List groups, not objects.** A group is what one person left in one spot for one reason (`why`).
   Read `references/reading-a-place.md` for groups by type of place. Three to six groups per
   screen-sized space (common practice), one with `"trace": true` that shows what happened.
3. **Fill each group with three sizes**: one large or medium anchor, medium things it belongs with,
   and several small ones (tins, papers, tools). Use different objects for one activity (pallet,
   crate, cover, wrapping, crowbar) before adding a second copy of any of them. Give anything that
   appears twice real `variants`: open, broken, covered, half full, another colour.
4. **Write the wear** with its cause: where hands push, feet pass, water runs, things rub, sun
   fades. Wear without a cause looks like noise. Three or more per place.
5. **Protect play**: list `paths` with their walking width, doors as short paths, `fixed` things
   already in the level, and `rest` areas that stay empty on purpose (around the goal, the fight,
   the landmark).
6. **Lay it out**: copy `assets/dressing.json` to `docs/dressing/<place>.json`, fill it and run
   `python scripts/dress_place.py place docs/dressing/PLACE.json --seed 1 --out
   .forjia/dressing/PLACE.placed.json`. Problems "no room for": try another seed, then fewer things.
   `map` draws it from above.
7. **Build it in the engine** from that file (`references/engine-placement.md`): models from
   `docs/model-map.json`, instances for repeated ones, decals for wear, simple colliders only on
   what the player can touch.
8. **Adjust by eye from the game's camera**, then export the positions in the same format and run
   `python scripts/dress_place.py check SPEC.json EXPORTED.json`. Fix the spec, not the check.
9. **Capture** one wide view and one near view of the trace. A reviewer who has not read the spec
   says who uses the place and what happened. Wrong or "nothing" → fewer, clearer things in the
   trace group, and light on it (`lighting-and-mood`).

In a 2D game do steps 1 to 5 and 9 on the background and foreground layers: the same story, groups,
sizes, variants and wear. The script lays out a floor plan seen from above, so use it for top-down
and isometric games and skip it for side views.

## Defaults

| Decision | Default | Source |
|---|---|---|
| Groups | 3 to 6 per screen-sized space, with empty floor between them | Common practice |
| Copies | No equal copy within 4 m turned less than 20 degrees apart; one model is at most 35 % of the large and medium things | `dress_place.py` defaults, common practice |
| Things people line up (chairs, bollards, shelves) | `"aligned": true`; break the row once: one missing, one moved | Common practice |
| Spread | Nearest-neighbour ratio at most 1.2 (1 is random, above it is even) | Ratio by Clark and Evans (1954); the limit is common practice |
| Sizes | More small things than medium, more medium than large | Common practice (primary, secondary, tertiary shapes) |
| Loose turn | Large 4, medium 16 degrees off its wall or group; small any | Common practice |
| Purpose | A prop with no reason in the story is left out | Carson, "Environmental Storytelling" (2000) |

## Depth by scope

| Scope | Deliver |
|---|---|
| jam | The three facts and one group per screen; the check on the first place. |
| indie | A spec per level or main area; the check and two captures each. |
| aa | A spec per room or street block; variants made for every repeated prop; vertex paint or decals for all wear. |
| aaa | Kits per district and per owner, places that change with the story, physics on loose things, dressing review per area. |

In the first, playable delivery dress what the main path shows. Side areas wait for a polish round.

## Review gate

- **Rules** (always in 3D, top-down and isometric): `python scripts/dress_place.py --json check
  SPEC.json PLACED.json`. Pass: exit 0.
- **Reads without words** (indie and up): from the captures of step 9, a fresh reviewer names the
  user and the event. Pass: both match the spec's story.
- **Still plays** (always): the level's bot route passes after dressing (`forjia play run
  docs/levels/routes/level-<n>.json`).

## Gotchas

- Three equal crates in a corner → a crate is the first idea of every model → ask who left them;
  one open crate, a cover, packing straw and a tool say more than three crates.
- Copies turned by random degrees still look like copies → turning is not a variant → change state:
  open, broken, wet, covered.
- One object every two metres along the wall → even spreading looks like a shop → groups, then
  nothing.
- Props sunk in or hovering over uneven ground → placed at height 0 → drop each one on the surface
  under it and tilt it to match.
- Random dirt on everything → no cause → put it where water, hands and feet reach, leave the rest
  clean.
- The goal disappears among the props → the dressing is brighter or busier than the goal → `rest`
  around it, and check with `focal_check.py` (`composition-and-framing`).
- The player snags on small things → every prop got a collider → none on small things.
- Dressing a level that still changes → work thrown away → wait until the greybox passes its route.

## Explain to the user

"I gave each place an owner and something that just happened there, and every object comes from
that. Nothing is copied side by side, things sit in groups the way people leave them, and the way
through stays clear. A script checks it."

## Resources

- `assets/dressing.json`: a full spec to copy.
- `scripts/dress_place.py`: `place`, `check` and `map`; `dressing_checks.py` holds its rules.
- `references/reading-a-place.md`: read at steps 1 to 4 for groups, traces and wear by place.
- `references/engine-placement.md`: read at steps 7 and 8 for loading, instancing, decals and
  axes in each engine.

## Related skills

- `level-design`: the playable space this dresses.
- `worldbuilding-and-story`: the stories the places tell.
- `model-sourcing`, `free-assets`: where each object comes from.
- `texture-painting`, `materials-procedural`: wear inside a material.
- `lighting-and-mood`, `composition-and-framing`, `cinematography`: how the place is lit and seen.
- `vegetation-foliage`, `terrain-systems`: open ground.
- `decision-cards`: how every question here is asked.

## Sources

- Don Carson, "Environmental Storytelling: Creating Immersive 3D Worlds Using Lessons Learned from
  the Theme Park Industry" (2000): staged cause-and-effect scenes, every prop with a purpose.
  https://www.gamedeveloper.com/design/environmental-storytelling-creating-immersive-3d-worlds-using-lessons-learned-from-the-theme-park-industry
- Harvey Smith and Matthias Worch, "What Happened Here? Environmental Storytelling", GDC 2010: a
  chain of events the player can read. https://www.gdcvault.com/play/1012647
- P. J. Clark and F. C. Evans, "Distance to Nearest Neighbor as a Measure of Spatial Relationships
  in Populations", Ecology 35 (1954).
- Last verified: 2026-12-22.
