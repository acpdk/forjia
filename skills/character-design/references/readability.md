# Readability toolkit

Contents: read hierarchy worksheet · shape language · proportions · value · colour · silhouette
capture recipe

## Read hierarchy worksheet

| Level | Question the player asks | Time to answer |
|---|---|---|
| 1 | Friend or foe? | Instant, at any distance |
| 2 | What does it do? | Under a second, at mid distance |
| 3 | What is it doing now? | During the action |

Times are qualitative (common practice). Write one carrier per level before drawing: colour,
pattern, a marker, silhouette, proportions, a signature prop, value contrast, pose or an effect.
Take the ones this game's style, camera and palette keep visible in its darkest and busiest scene.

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
- The strongest contrast sits where the player must look (step 6), and nowhere else as strong.
- Separate the character's value range from the environment's dominant values (coordinate with
  `lighting-and-mood`).

## Colour

- A colour that carries a read covers enough of the character to be seen at play size.
- Lights and shadows take their hues from the bible's palette and the lighting brief.
- Test for colour blindness: team colours must also differ in value or pattern.

## Silhouette capture recipe

- In Blender: one collection per roster; flat black emission material, transparent film,
  orthographic camera at the gameplay angle; `forjia review silhouettes FILE.blend --collection
  Roster` renders them.
- In 2D: export each sprite's alpha as a black PNG on a transparent background into one folder;
  run `forjia review silhouettes FOLDER`.
