# Lighting recipes

Contents: lighting model by target · mood presets · guiding the eye · exposure calibration ·
accessibility

All values are starting points (common practice); tune them with captures and the user.

## Lighting model by target

| Situation | Model | Why |
|---|---|---|
| Static level, mobile or web | Baked (lightmaps, light probes for moving objects) | Cheapest at runtime |
| Static level, desktop/console | Mixed: baked indirect, real-time key with shadows | Quality with moving shadows |
| Dynamic time of day or weather | Real-time key, real-time or probe-based GI | Baked light cannot change |
| Destructible or procedural levels | Real-time | Geometry changes break bakes |
| Stylised flat or toon look | Simple real-time key plus ambient, ramp shading | Style matters more than GI |

Ask the engine skill which GI options the engine version offers before promising one.

## Mood presets

| Mood | Key | Fill ratio | Temperature | Notes |
|---|---|---|---|---|
| Dawn, hopeful | Low sun, long shadows | ≈ 2:1 | Warm key, cool sky fill | Haze helps depth |
| Noon, neutral | High sun, short shadows | ≈ 2:1–3:1 | Neutral | Flat; add contrast through materials |
| Dusk, nostalgic | Low warm sun | ≈ 3:1 | Strong warm/cool split | Rim light on characters |
| Night, calm | Moon as cool key, warm practical lights | ≈ 4:1 | Cool dominant, warm accents | Keep the path lit by practicals |
| Interior, cosy | Practical lamps as keys | ≈ 2:1 | Warm | Bounce light matters |
| Horror | Small motivated sources, deep shadows | 8:1 or more | Cool or sickly green | Keep threats and path readable |
| Combat arena | Clear key, readable floor | ≈ 2:1–3:1 | Neutral | Readability over mood |

## Guiding the eye

- Brightest or highest-contrast area in view = where to go or what to look at.
- Reserve one accent colour for goals and interactables across the whole game.
- Pools of light along a path; darkness at dead ends.
- Moving light (flicker, sweep) draws attention; use it on purpose.
- Silhouette the goal against a bright background (a doorway against the sky).

## Exposure calibration

1. Place a mid-grey reference surface (about 18 % reflectance, a photographic convention) in the
   key light.
2. Adjust exposure until it sits near the middle of the output range in a capture.
3. Set auto-exposure limits so moving between the darkest and brightest areas does not flatten
   them.
4. Re-run `value_report.py` on captures from the darkest and brightest areas.

## Accessibility

- Offer a brightness or gamma setting with a reference image ("adjust until the symbol is barely
  visible").
- Do not rely on darkness alone to hide or show information required to progress.
- Avoid rapid full-screen flashes; coordinate with `vfx`.
