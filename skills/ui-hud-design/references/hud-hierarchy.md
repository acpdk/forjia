# HUD hierarchy

Contents: priority levels; presentation types; placement; readability at distance; contextual
HUD; feedback and motion; checklist.

## Priority levels

| Level | Definition | Examples | Treatment |
|---|---|---|---|
| Critical | missing it causes failure | health, incoming attack, timer, interaction prompt | large, high contrast, fixed position or near the reticle, sound backup |
| Secondary | supports decisions | ammo, minimap, objective, cooldowns | corners, medium size, may fade when idle |
| Ambient | nice to know | score, collectibles, XP | hidden until it changes, small |

Limit critical items to what a player can watch during action; if everything is critical, nothing
is.

## Presentation types

- **Non-diegetic**: overlay outside the fiction (classic HUD). Clearest and cheapest.
- **Diegetic**: exists in the world and the characters could see it (ammo counter on a gun, health
  on the suit's spine). Immersive; harder to read; needs a fallback for critical data.
- **Spatial**: in the world but not seen by characters (floating markers, outlines, damage numbers).
  Anchor to world position, clamp to screen edges when off-screen, scale with distance.
- **Meta**: screen effects that represent state (red vignette at low health, blur when stunned).
  Pair with a non-visual cue and respect reduce-motion settings.

## Placement

- The player looks at the centre (reticle, character). Critical changes appear there briefly or at
  the edge of central vision; persistent values sit in consistent corners the eye learns.
- Group related values (health with shield, ammo with weapon).
- Keep the bottom centre clear in third-person games (the character) and the centre clear in
  first-person games (the reticle).
- Subtitles at the bottom centre, above other bottom UI.

## Readability at distance

- Console and TV play happens at 2–3 m; a handheld at arm's length on a small screen. Size for the
  worst case of the targets.
- Text: ≥ 26 px at 1080p on console/TV, ≥ 18 px on PC (XAG 101), scalable to 200 %.
- Icons: simple silhouettes that read at small size; test at the smallest size in a capture.
- Backplates (semi-transparent panels) behind text over busy scenes give stable contrast.
- Numbers: tabular (monospaced) digits so values do not jitter as they change.

## Contextual HUD

Show secondary and ambient items when they change or when the player asks (a button to show the
full HUD). Fade them after a few seconds of no change. Never hide critical items during play.

## Feedback and motion

- Value changes animate briefly (a bar drains with a lag segment showing the loss).
- Low-health and danger states pulse slowly, never flash rapidly (photosensitivity, XAG 118).
- Button presses respond within a frame or two (`game-feel`).

## Checklist

- Every item has a priority and a reason.
- Critical items readable in a capture at the smallest target size.
- No item depends on colour alone.
- Nothing critical outside the safe area.
- HUD readable over the brightest and darkest scenes of the game (capture both).
