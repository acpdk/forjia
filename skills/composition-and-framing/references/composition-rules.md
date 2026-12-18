# Composition rules for game frames

Contents: focal hierarchy · contrast tools · placement · lines and shapes · depth ·
balance · gameplay views · menus and key art · fixing a failed check

All of this is common practice from painting, photography and cinematography.

## Focal hierarchy

1. Primary focal point: the one thing the frame is about.
2. Secondary: supports or answers the primary (the goal behind the hero).
3. Rest areas: quiet regions of low contrast and detail where the eye recovers.

If you cannot say the primary in three words, the frame has no subject.

## Contrast tools (strongest first)

| Tool | Raise at the focal point | Lower elsewhere |
|---|---|---|
| Value contrast | Lightest light next to darkest dark | Compress values into a mid range |
| Colour | Accent colour, warm against cool, saturation | Desaturate, analogous hues |
| Edges | Hard, sharp edges | Soft, lost edges, depth of field |
| Detail | Texture, small shapes | Large simple shapes |
| Motion | Movement, particles | Still elements |
| Isolation | One shape alone in negative space | Clusters |

## Placement

- Thirds intersections give tension and movement; centre gives stability, symmetry and
  confrontation (a boss facing the camera).
- Low in frame with much space above: small, lonely, vulnerable. High in frame: dominant.
- Lead room: leave space in the direction the subject looks or moves. Removing it feels trapped
  or uneasy, which is a choice for horror.
- Horizon on a third, never through a character's neck or exactly in the middle.

## Lines and shapes

- Leading lines (paths, rails, rivers, beams, gazes) point at the focal point.
- Diagonals feel dynamic; horizontals calm; verticals strong or imposing.
- Triangles of three elements make stable groups; S-curves lead the eye through depth.
- Frames within the frame (doors, arches, trees, windows) isolate the subject.
- Avoid tangents: shapes that touch at an edge flatten the depth; overlap or separate them.

## Depth

- Foreground: dark or silhouetted, partly out of frame; gives scale.
- Midground: the action and the focal point; full contrast.
- Background: lighter, lower contrast, shifted towards the sky colour.
- Overlap, size change and converging lines all add depth without any lighting.

## Balance

- Visual weight grows with size, contrast, saturation, detail and isolation.
- Symmetric balance feels formal and calm; asymmetric balance (a large quiet mass against a small
  strong one) feels alive.
- `focal_check.py` reports the left/right share of attention; far off 50 % is fine when chosen.

## Gameplay views

- The player character, threats and the next goal must read at a glance at game speed.
- Keep the camera's composition rules in `camera-systems` (look-ahead, framing offsets) in
  line with lead room.
- Place landmarks so they appear on a third when the player walks the main path
  (`level-design`).
- The HUD owns the corners; the focal area stays clear.

## Menus and key art

- One focal element per menu screen (the selected item or the hero art).
- Key art: one clear silhouette, a readable story in one look, space for the logo; it must
  read as a small capsule image too.
- Screenshots for stores: the core action at its peak, no debug UI, the focal point clear at
  thumbnail size.

## Fixing a failed check

| Report | Fix |
|---|---|
| Peak outside focus | Darken, desaturate or blur the distraction; or move the subject there if it should lead |
| Focus ratio too low | Raise contrast or accent at the focus; calm the rest |
| Competing spot | Remove or soften the second bright or saturated element |
| Peak right but frame flat | Add a foreground layer and atmospheric perspective |
