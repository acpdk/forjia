# Readability toolkit

Contents: read hierarchy worksheet · shape language · proportions · value · colour · TF2 details ·
silhouette capture recipe

## Read hierarchy worksheet

| Level | Question the player asks | Time to answer | Carrier |
|---|---|---|---|
| 1 | Friend or foe? | Instant, at any distance | Colour (team), sometimes a glow or marker |
| 2 | What does it do? | Under a second, at mid distance | Silhouette, proportions, signature prop |
| 3 | What is it doing now? | During the action | Contrast at chest/hands, pose, telegraph VFX |

Times are qualitative (common practice). Write the carrier for each level before drawing.

## Shape language (common practice)

| Shape | Reads as | Typical use |
|---|---|---|
| Circle | Friendly, soft, safe, young | Companions, civilians, cute creatures |
| Square / rectangle | Stable, strong, stubborn, defensive | Tanks, guards, heavy classes |
| Triangle (point up or out) | Dangerous, fast, aggressive, cunning | Villains, assassins, predators |
| Inverted triangle (broad top) | Heroic, powerful upper body | Heroes, brutes |
| Mixed (soft body, sharp details) | Mixed signal on purpose | Morally ambiguous characters |

## Proportions

- Measure height in heads. Fewer heads read younger or cuter, more heads read heroic or elegant
  (common practice).
- Push one proportion per role (huge arms, tiny head, long legs) rather than many small changes.
- Keep proportion choices consistent within a faction so the faction reads as one family.

## Value

- Squint test: blur or shrink the image; the read hierarchy must survive.
- TF2 gradient: dark feet to light chest; contrast peaks where the weapon is held.
- Separate the character's value range from the environment's dominant values (coordinate with
  `lighting-and-mood`).

## Colour

- Large areas: team or faction colour, moderate saturation.
- Accent: one high-saturation colour at the action area.
- Shadows: shift the hue cool; increase saturation at the light-shadow edge (TF2 after
  Leyendecker).
- Test for colour blindness: team colours must also differ in value or pattern.

## TF2 details

- Illustration references: J. C. Leyendecker, Dean Cornwell, Norman Rockwell.
- Class read through silhouette, proportions and clothing (shoes, hats, folds); team through
  colour; weapon through high contrast at chest level.
- Rendering terms in the talk: half Lambert diffuse (scale by ½, bias by ½, then square), a warm
  to cool diffuse ramp, and rim highlights with a Fresnel term (1 − n·v)^4 that tend to come from
  above. Hand shader work to `shader-programming` or the engine skill.

## Silhouette capture recipe

- In Blender: one collection per roster; flat black emission material, transparent film,
  orthographic camera at the gameplay angle; `forjia review silhouettes FILE.blend --collection
  Roster` renders them.
- In 2D: export each sprite's alpha as a black PNG on a transparent background into one folder;
  run `forjia review silhouettes FOLDER`.
