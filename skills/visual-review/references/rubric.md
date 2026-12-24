# Rubric

Contents: pose, proportions, lighting, style, world, effects, writing a verdict.

Judge each item against the concept panel of the sheet, the character sheet in
`docs/characters/` and `docs/style-bible.md`, never against the previous build.

## Pose

Fail when you see any of these:

- A joint bent the wrong way (elbow, knee), a wrist or neck twisted past what a body can do.
- A limb or weapon passing through the body, clothing or a wall.
- A bind pose (T-pose, A-pose) or a frozen idle during gameplay or a cutscene.
- Feet floating above the ground, sunk into it, or sliding while the body stands still.
- Hands that do not touch what they hold; eyes that do not look where the head points.

`n/a` when no character or creature is in the shot.

## Proportions

- Head-to-body ratio against the character sheet (for example "3 heads tall" for a chibi, about
  7.5 for a realistic adult; common practice).
- Limb length and hand size against the sheet.
- Scale against the world: doors, stairs, props and other characters (a standard door is about
  2 m; common practice).
- The same character the same size in every capture.

## Lighting

- Key light direction and colour as in the concept (shadows fall the same way).
- Contrast and exposure as in the concept; the measured flags point at blown highlights and
  crushed shadows.
- Contact shadows under characters and props; nothing looks pasted on.
- No light leaking through walls or ceilings; no glow or bloom that hides faces or the goal.
- The colour temperature of the concept (warm interior, cold night).

## Style

- Colours from the bible palette (`on_palette` in the measures).
- Shapes, edges, line weight and materials of the bible's style family.
- Nothing that looks like a stock asset or another game (judged in depth by `game-soul`).

## World

Is the place in use? Fail when:

- Everything in the frame is ground, road, rocks, plants and markers. Good trees do not fill a place.
- A third of the ground or more is one bare stretch and nothing says why (common practice).
- The same tile, stone, tree or crate repeats in a pattern you can point at.
- One landmark stands alone and nothing at its foot shows who uses it.

A `pass` names, in `note`, three or more things that someone made, left or uses. `n/a` for a menu, a
character sheet or a style that is empty on purpose (minimal, silhouette), with the reason.

## Effects

Does the game answer the player? Judge a capture taken while the main action happens (moving fast,
hitting, collecting), not a standing pose. Fail when:

- The player moves, lands, hits or collects and nothing appears where it touches.
- An effect looks borrowed: soft round sprites in a drawn, low-poly or pixel world.
- Nothing in the place moves by itself (compare two captures one second apart), and the style bible
  has no rule that asks for stillness.

A `pass` names the effect and what caused it. `n/a` for a menu, or before the effects task has run.

## Writing a verdict

```json
"verdicts": {
  "pose": {"result": "fail", "where": "player, left arm", "note": "elbow bends backward in the raise-arm frame"},
  "proportions": {"result": "pass", "note": ""},
  "lighting": {"result": "pass", "note": "darker than concept on purpose: storm variant in the bible"},
  "style": {"result": "pass", "note": ""},
  "world": {"result": "pass", "note": "net rack, two boats, a stove with a pot, washing line"},
  "effects": {"result": "fail", "where": "player's feet", "note": "runs through mud with no splash"}
}
```

One verdict per item and capture; a fail names where and what, so the owner can fix it without
asking.
