---
name: character-design
description: >
  Designs game characters that read at a glance: silhouette first, a read hierarchy (team, role,
  current action), a carrier for each read (shape, value, colour, motion) chosen for this game's
  style and camera, shape language, and interior shapes that echo the silhouette. Checks that silhouettes are distinct with a side-by-side render.
  Use for character concepts, enemy designs, classes, heroes, NPC looks. Not for building the 3D
  mesh (use character-modeling) or drawing sprites (use art-2d).
---

# Character design

Delivers a character sheet per character (`assets/character-sheet.md`), a set of silhouettes the
team agrees on, and a review sheet image from `forjia review silhouettes` proving no two
characters share a shape. The method: solve the design with silhouette alone, then carry the read
hierarchy with whatever the game's own style offers. How it looks comes from the style bible and
the art direction, never from this skill.

## When to use

- Designing heroes, enemies, classes, NPCs or creatures before any modeling or sprite work.
- Players confuse characters or enemy types in play.
- A roster grows and needs to stay readable.

**Not this skill:** building the 3D mesh (`character-modeling`), drawing or pixelating sprites
(`art-2d`), generating or sourcing art (`create-game-assets`), rigging and motion (`animation`),
personality and arc (`worldbuilding-and-story`), voice (`dialogue-writing`).

## Inputs

1. `game.yaml`: `dims`, `art_style`, camera distance implied by `genre`, `budgets`.
2. The story bible cast entry: role, want, three voice words.
3. The gameplay role: what the player must know about this character in the first second (friend
   or foe, what it does, what it is about to do).
4. `.forjia/decisions.json`: read it first; ask only the cards in Decision points not recorded
   there. Games or artists the person names go into the style card's options.
5. The style family's profile for this stage: `docs/art-direction.md`, or `python
   <skills>/art-style-profiles/scripts/style_profile.py show STYLE_FAMILY --device DEVICE` before
   it exists (`art-style-profiles`). Follow its rules and budgets; record any change with its
   reason.

## Decision points

Decision cards (`decision-cards`). One-shot or phased run: ask none; take the option the brief or
pillars imply, else the recommended one, and record it with `"auto": true`. A reviewer agent or a
bot run stands in for the person.

A row marked *Taste* has no recommended option, whatever its order: take what the seed, the brief
and the style bible ask for, listed or not, and write why in `reason` (`decision-cards`).

| Question | Options (recommended first) | Ask when |
|---|---|---|
| Do you have concept art or reference images? | no, generate references for you to pick from (`create-game-assets`) / yes, I will share mine / no references, design from the story bible alone | *Always*, before step 1 |
| What style should the characters have? | the `game.yaml` art style first, plus two that fit the pitch, each with an example game (e.g. stylised like *Team Fortress 2*, cute and round like *Kirby*, realistic) | *Taste.* *Always*, before step 2, unless recorded |
| How should this character feel at first sight? | friendly and soft (round shapes) / strong and steady (square shapes) / dangerous or fast (pointed shapes) | *Taste.* before step 2 |
| How do players tell teams or factions apart? | by colour over large areas / by shape and outfit / they do not need to (one side only) | *Taste.* before step 7, when the game has teams or factions |
| Which silhouette do you like best? | the 2–3 thumbnails that read best at play size, each with one line on what it says | *Taste.* at step 3, after the thumbnails |

## Workflow

1. **Write the read hierarchy** for the character: 1) team or allegiance, 2) role or class,
   3) current action or weapon; drop a level the game does not have. Give each level its own
   carrier (silhouette, proportions, value, colour, pattern, motion), one the game's style and
   camera keep visible. Two levels on one carrier hide each other.
2. **Pick shape language** from the style and first-sight cards: a dominant shape and a secondary
   one. Common practice: circles read friendly or soft, squares stable or strong, triangles
   dangerous or dynamic. Push proportions (head size, shoulder width, leg length) to separate
   roles.
3. **Thumbnail silhouettes** in solid black, many variations, at the size the character appears
   in play. Keep the most readable ones, not the most detailed, and ask the silhouette card.
4. **Compare the roster** in silhouette: render or export one black-on-transparent PNG per
   character into a folder, or keep them as objects in one `.blend` collection, then run
   `forjia review silhouettes FOLDER_OR_BLEND [--collection NAME]`. Change shapes until it passes.
5. **Interior shapes** echo the silhouette: clothing folds, armour plates and patterns repeat the
   dominant shape. Work it out in a three-quarter pose.
6. **Value**: name the place where the eye must land (from the read hierarchy) and put the
   strongest value contrast of the character there. Squint at a grayscale version; the read
   hierarchy must survive.
7. **Colour**: ask the teams card if the game has sides. Every colour, shadow tints included, comes
   from the bible's palette; each one carries a read of step 1 or stays quiet.
8. **Separation from the background**: choose from the art direction what does it in every scene of
   this game (value gap, outline, edge light, a calmer background) and write it for
   `lighting-and-mood` and the shader.
9. **Fill the character sheet** and attach the silhouette sheet image from the review.
10. **Hand off**: 3D to `character-modeling`, 2D to `art-2d`, motion needs to `animation`.

## Defaults

| Decision | Default | Source |
|---|---|---|
| Design order | Silhouette, then value, then colour, then detail | Valve, GDC 2008 |
| Carriers | One read level per carrier; which one is a choice of this game | common practice |
| Silhouette distinctness | Pairwise IoU below 0.85 | `forjia review silhouettes` default (common practice) |
| Thumbnails before choosing | 10 or more | Common practice |

## Depth by scope

| Scope | Deliver |
|---|---|
| jam | Read hierarchy and silhouettes for the player and enemy types; silhouette gate. |
| indie | Character sheet per character, grayscale value check, silhouette gate per roster. |
| aa | Turnarounds (front, side, back, three-quarter), expression sheets, art director review; silhouette gate per faction and for player vs all enemies. |
| aaa | Full model sheets, material callouts, costume variants each passing the silhouette gate against the roster; review at each milestone. |

## Review gate

- **Silhouettes distinct** (always): `forjia review silhouettes PATH [--collection NAME]
  [--threshold 0.85]`, where PATH is a folder of silhouette PNGs (transparent background) or a
  `.blend`. Pass: `"ok": true`, no pair at or above the threshold; show the sheet image in
  `data.sheet` to the user. A cast shown only as half-length portraits adds `--top 0.5`: their filled
  torsos are alike, and the face and head are what tells them apart.
- **Value read** (indie and up): a grayscale render of the roster at gameplay distance; the user
  or a reviewer names each role from it. Record the result on the character sheet.

## Gotchas

- Detail first, silhouette never → characters blur together at distance → start from black
  shapes and run the gate before detailing.
- Two reads on one carrier (team and role both by shape) → players learn neither → give one of them
  another carrier.
- The character melts into one level's background → separation was chosen for another scene →
  test step 8 on the lightest and the darkest scene.
- Enemy types differ by texture only → indistinguishable at speed → change proportions or add a
  silhouette-breaking element (weapon, hat, hump).
- Silhouette test from the front only → side view collapses → render front and three-quarter
  silhouettes; at the gameplay camera angle if it is fixed.
- "What should your character look like?" asked as an open question → a non-expert stalls →
  ask a card with concrete styles and example games, plus "Other".
- Detail far from the read point steals focus → the eye goes there first → calm it, and move the
  contrast to the place step 6 names.

## Resources

- `assets/character-sheet.md`: one per character; links the read hierarchy, shapes and colour.
- `references/readability.md`: read for the read-hierarchy worksheet, shape language, value and
  colour tests and the silhouette recipe.
- `references/skill-sources.md`: where the numbers come from; only to check or update one.

## Related skills

- `color-theory`: the character's colours within the game's palette and value bands.
- `facial-animation`: the expression sheet built on this design.
