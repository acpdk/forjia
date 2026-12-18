---
name: character-design
description: >
  Designs game characters that read at a glance: silhouette first, a read hierarchy (team, role,
  current action), shape language, value gradient, colour for team and shape for role, interior
  shapes that echo the silhouette, cool shadows and rim light, following Valve's Team Fortress 2
  "Stylization with a Purpose". Checks that silhouettes are distinct with a side-by-side render.
  Use for character concepts, enemy designs, classes, heroes, NPC looks. Not for building the 3D
  mesh (use character-modeling) or drawing sprites (use art-2d).
---

# Character design

Delivers a character sheet per character (`assets/character-sheet.md`), a set of silhouettes the
team agrees on, and a review sheet image from `forjia review silhouettes` proving no two
characters share a shape. The method follows Valve's TF2 talk: solve the design with silhouette
alone, then carry the read hierarchy with value and colour.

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

Ask each as a decision card (`decision-cards`): the options below, recommended first, and always a
free "Other" option.

In a one-shot run (`collaboration.mode: oneshot` or `phased`) ask none of these: take the option the
brief or the pillars imply, else the recommended one, and record it with `"auto": true`.
Any step that waits on the person (a confirmation, a listen or play test, a second
reviewer) is done by a fresh reviewer agent or a bot run instead (autonomy contract in
`game-orchestrator`).

| Question | Options (recommended first) | Ask when |
|---|---|---|
| Do you have concept art or reference images? | no, generate references for you to pick from (`create-game-assets`) / yes, I will share mine / no references, design from the story bible alone | *Always*, before step 1 |
| What style should the characters have? | the `game.yaml` art style first, plus two that fit the pitch, each with an example game (e.g. stylised like *Team Fortress 2*, cute and round like *Kirby*, realistic) | *Always*, before step 2, unless recorded |
| How should this character feel at first sight? | friendly and soft (round shapes) / strong and steady (square shapes) / dangerous or fast (pointed shapes) | before step 2 |
| How do players tell teams or factions apart? | by colour over large areas / by shape and outfit / they do not need to (one side only) | before step 7, when the game has teams or factions |
| Which silhouette do you like best? | the 2–3 thumbnails that read best at play size, each with one line on what it says | at step 3, after the thumbnails |

## Workflow

1. **Write the read hierarchy** for the character: 1) team or allegiance, 2) role or class,
   3) current action or weapon. Assign carriers: TF2 used colour for team, silhouette and
   proportions for class, and highest contrast at chest level, where the weapon is held, for the
   weapon read.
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
   dominant shape (TF2 followed Leyendecker, whose folds echo silhouette shapes). Keep the design
   iconic; work it out in a three-quarter pose.
6. **Value gradient**: dark feet to light chest and head is TF2's default, which pulls the eye to
   the upper body and the weapon. Squint at a grayscale version; the read hierarchy must survive.
7. **Colour**: ask the teams card if the game has sides. Team or faction colour over large areas;
   one accent at the action area. Shadows go cool, not black, and saturation rises at the
   light-shadow edge (TF2, after Leyendecker).
8. **Rim light**: plan a rim highlight instead of dark outlines to separate the character from
   the background (TF2). Note it for `lighting-and-mood` and the shader.
9. **Fill the character sheet** and attach the silhouette sheet image from the review.
10. **Hand off**: 3D to `character-modeling`, 2D to `art-2d`, motion needs to `animation`.

## Defaults

| Decision | Default | Source |
|---|---|---|
| Design order | Silhouette, then value, then colour, then detail | Valve, TF2 GDC 2008 |
| Team read | Colour | Valve, TF2 |
| Role read | Silhouette and proportions | Valve, TF2 |
| Action read | Highest contrast at chest/hands where the weapon is held | Valve, TF2 |
| Value gradient | Dark feet → light chest/head | Valve, TF2 |
| Shadows | Cool hue, never pure black | Valve, TF2 (after Leyendecker) |
| Edge separation | Rim light, not black outlines | Valve, TF2 |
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
  `data.sheet` to the user.
- **Value read** (indie and up): a grayscale render of the roster at gameplay distance; the user
  or a reviewer names each role from it. Record the result on the character sheet.

## Gotchas

- Detail first, silhouette never → characters blur together at distance → start from black
  shapes and run the gate before detailing.
- Team told apart only by shape → shape is busy carrying role → use colour for team.
- Pure black shadows and outlines → muddy, flat read → cool shadow tint and rim light.
- Enemy types differ by texture only → indistinguishable at speed → change proportions or add a
  silhouette-breaking element (weapon, hat, hump).
- Silhouette test from the front only → side view collapses → render front and three-quarter
  silhouettes; at the gameplay camera angle if it is fixed.
- "What should your character look like?" asked as an open question → a non-expert stalls →
  ask a card with concrete styles and example games, plus "Other".
- Detail at the feet steals focus → the eye goes down → push contrast to the chest and head.

## Explain to the user

"I designed each character from its outline first, because in a fast game you only see shapes.
Colour tells you whose side someone is on, shape tells you what they do, and the brightest
contrast is where they hold their weapon. A test compared all outlines and confirmed none look
alike."

## Resources

- `assets/character-sheet.md`: one per character; links the read hierarchy, shapes and colour.
- `references/readability.md`: read for shape-language tables, value and colour recipes and the
  TF2 details (lighting terms, art references).

## Related skills

- `character-modeling`: turns the design into a game-ready mesh.
- `art-2d`: sprites and 2D characters.
- `create-game-assets`: generating or sourcing reference and concept art.
- `animation`: poses and motion that sell the role.
- `lighting-and-mood`: rim light and scene value structure.
- `color-theory`: the character's colours within the game's palette and value bands.
- `facial-animation`: the expression sheet built on this design.
- `worldbuilding-and-story`: personality and history the design expresses.
- `decision-cards`: how every question here is asked.

## Sources

- Valve, "Stylization with a Purpose: The Illustrative World of Team Fortress 2", GDC 2008,
  https://cdn.steamstatic.com/apps/valve/2008/GDC2008_StylizationWithAPurpose_TF2.pdf (builds on
  Mitchell, Francke and Eng, "Illustrative Rendering in Team Fortress 2", 2007).
- Shape-language meanings and thumbnail counts are common practice in character design.
- Last verified: 2026-12-17.
