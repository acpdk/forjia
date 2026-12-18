# Colour harmony for games

Contents: value first · schemes · temperature · saturation hierarchy · colour script ·
colour-vision deficiency · fixing a failed check

All of this is common practice from painting, illustration and animation pre-production,
adapted to real-time games where the frame also has to be read at speed.

## Value first

- Squint or blur the frame: what survives is the value structure. Gameplay must read there.
- Three bands (light, mid, dark) are enough for most frames; five for painted or 3D scenes.
- Put the player and threats at the far end of the band from what they stand on: a dark
  character on a light floor, or a light one on a dark floor.
- Keep the brightest light and the darkest dark near the focal point (`composition-and-framing`).

## Schemes

| Scheme | Hues | Feels | Risk |
|---|---|---|---|
| Monochrome | One hue, many values | Calm, stylish, oppressive | Flat; gameplay needs value or one accent |
| Analogous | Neighbours within about 60 degrees | Harmonious, natural | Low contrast; add a complementary accent |
| Complementary | Opposites (orange/blue, red/cyan) | Vibrant, clear | Garish at equal saturation; let one dominate |
| Split-complementary | One hue plus the two neighbours of its opposite | Lively, less harsh | Three hues to balance |
| Triadic | Three hues about 120 degrees apart | Playful, toy-like | Busy; keep one dominant |

Rule for all: one hue family dominates, the others support. Equal amounts of every hue look
unplanned.

## Temperature

- Warm light, cool shadow reads as sunlight and comfort; cool light, warm shadow reads as
  moonlight, artificial light or unease.
- A warm object on a cool ground advances; a cool one recedes. Use it for depth layers.
- Atmospheric perspective: distant things lose contrast and saturation and shift towards the
  sky colour.

## Saturation hierarchy

1. Background and sky: lowest saturation.
2. Terrain and architecture: low to medium.
3. Characters and interactables: medium to high.
4. Accent (goal, danger, pickup): highest, and rare.

A colour looks more saturated next to grey. To make the accent pop, desaturate what surrounds
it instead of raising the accent further.

## Colour script

- Lay small thumbnails of every act or area in order and read them as one strip: the emotional
  curve of the game should be visible as colour.
- Change palette at story turns: a loss, a discovery, the climax.
- Save the strongest contrast and the most saturated frame for the climax.
- Keep the accent's meaning fixed across the whole script.

## Colour-vision deficiency

- About 8 % of men of Northern European descent have red-green deficiency (National Eye
  Institute); tritan deficiency is rare.
- Never rely on hue alone: add value difference, shape, icon, pattern or animation.
- Safe pairings usually differ in value: blue against orange, dark purple against yellow.
- Risky pairings: red/green, green/brown, blue/purple, light green/yellow at similar value.
- Offer colour-blind presets only as a supplement; a good palette works without them
  (`accessibility`).

## Fixing a failed check

| Failure | First fix | Second fix |
|---|---|---|
| Value range too small | Darken the darkest background | Lighten the UI text or highlights |
| Key colour vanishes on a background | Move the key colour's value away | Add an outline or rim light |
| Two key colours too alike | Change one's value | Move hue towards opposite sides of the wheel |
| Alike under a CVD simulation | Add value difference | Add a shape or icon difference |
| Accent share too high | Remove decorative uses | Desaturate surroundings and shrink the accent area |
