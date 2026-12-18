---
name: composition-and-framing
description: >
  Composes game frames like a painter or cinematographer: one focal point, value and colour
  contrast that pull the eye there, leading lines, rule of thirds and when to break it,
  foreground-midground-background depth, visual weight and balance, silhouettes and negative
  space. Applies to gameplay views, level vistas, menus, key art and screenshots, and checks
  captures with an attention script. Use for "the shot looks flat", "where should the eye go",
  framing a vista, key art or screenshots. Not for lens and camera moves (use cinematography)
  or gameplay camera code (use camera-systems).
---

# Composition and framing

Delivers framed key views (gameplay, vistas, menus, key art, store screenshots), each with a
written intent ("the eye goes to the lighthouse, then follows the pier to the player") and a
capture that passes `scripts/focal_check.py`: the strongest spot in the frame is the intended
focal point and nothing competes with it.

## When to use

- Framing a vista, a reveal, a boss arena entrance or a landmark the player must notice.
- "It looks flat", "too busy", "I don't know where to look", "the screenshot is boring".
- Laying out key art, a title screen, a store capsule or press screenshots.
- Reviewing a level's sightlines with `level-design`.

**Not this skill:** focal length, depth of field and camera moves (`cinematography`), shot
sizes and the 180-degree rule in cutscenes (`cinematics-and-camera`), follow and orbit camera
code (`camera-systems`), the palette itself (`color-theory`), light placement
(`lighting-and-mood`).

## Inputs

1. `game.yaml`: `dims`, `art_style` (and `style_family`), `targets` (aspect ratios to frame for).
2. The level layout, goals and landmarks (`level-design`), or the shot list for cutscenes.
3. The palette and colour script (`color-theory`): the accent marks the focal point.
4. `.forjia/decisions.json`. Ask only the open cards below; place cameras, crops and overlays
   yourself.

## Decision points

Ask each as a decision card (`decision-cards`): the options below, recommended first, and always a
free "Other" option. Show two framings side by side when cheap.

In a one-shot run (`collaboration.mode: oneshot` or `phased`) ask none of these: take the option
the brief, the style bible or the shot list implies, else the recommended one, and record it with
`"auto": true`. Any look at captures that waits on the person goes to a fresh reviewer agent
instead (autonomy contract in `game-orchestrator`).

| Question | Options (recommended first) | Ask when |
|---|---|---|
| How should the big moments feel framed? | Dynamic: off-centre subject, diagonals, depth / Formal and calm: centred, symmetric / Intimate: tight, close, little background | *Always*, before step 2 |
| How busy should the screen be? | Clear: large quiet areas around the action / Rich: detailed but layered so the action reads / Minimal: almost empty, shapes only | Before step 4 |
| Which shots sell the game in screenshots and key art? | The core action at its best moment / The most striking place / The main character in a pose that tells the story | Before step 8, for key art and store images |

## Workflow

1. **Write the intent** for each key view in `assets/frame-review.md`: the focal point, the
   path the eye takes after it, and the emotion from the framing card.
2. **Block in thumbnails** (grey boxes or a cheap capture): three to five alternatives per key
   view, small enough that only big shapes survive. Pick the one that reads at thumbnail size.
3. **Place the focal point.** Off-centre on a thirds intersection for dynamic frames, centred
   for formal or confrontational frames, low in frame for loneliness, high for power. In
   gameplay views, leave lead room in the direction of movement.
4. **Make contrast point at it** (`references/composition-rules.md`): the highest value contrast,
   the accent colour, the sharpest edges and the most detail go to the focal point; reduce all
   four elsewhere, using the busyness card.
5. **Lead the eye**: roads, rivers, rails, beams of light, character gazes and diagonals point at
   the focal point; frame it with arches, doorways or foliage (frame within a frame).
6. **Build depth**: a dark or silhouetted foreground element, a midground where the action is,
   a lighter, lower-contrast background (atmospheric perspective). Overlap shapes to show depth.
7. **Check silhouettes and negative space**: characters and threats read as a clear shape against
   their background; the HUD sits in negative space, not on the focal point.
8. **Capture and check**: `forjia engine capture --scene SCENE --camera CAMERA --out view.png`,
   then `python scripts/focal_check.py view.png --focus X,Y,W,H --out view-check.png` with the
   focus box on the intended focal point. Fix until it passes.
9. **Frame for every aspect ratio** in `targets` (16:9, 16:10, 21:9, phones): keep the focal
   point and HUD inside the safe area of all of them.
10. **Key art and screenshots**: choose with the screenshots card, frame with steps 3 to 7, hide
    debug UI, leave space for the logo or capsule text, and check each with the script.

## Defaults

| Decision | Default | Source |
|---|---|---|
| Focal points per frame | One primary, at most one secondary | Common practice (painting, cinematography) |
| Focal placement | Thirds intersection for dynamic frames; centre for symmetry and confrontation | Common practice (rule of thirds) |
| Lead room | About two thirds of the frame ahead of a moving subject | Common practice (cinematography) |
| Attention density in focus | ≥ 1.5 × the rest of the frame | `focal_check.py` default, common practice |
| Competing spot | Any other local peak at ≥ 85 % of the main one | `focal_check.py` default, common practice |
| Depth layers | Foreground, midground, background, each with its own value range | Common practice |
| Title-safe area | Keep text and focal points inside the central 90 % of the frame | Common practice from broadcast safe areas; confirm platform rules |

## Depth by scope

| Scope | Deliver |
|---|---|
| jam | Intent and one checked capture for the title screen and the first view. |
| indie | Frame review for every landmark, vista and boss entrance; key art and five screenshots checked. |
| aa | Thumbnails for every level beat, art review against intent, capture checks per aspect ratio. |
| aaa | Composition guide in the art bible, automated capture-and-check of key views in CI, marketing framing review. |

## Review gate

- **Attention check** (always, every key view): `python scripts/focal_check.py view.png --focus
  X,Y,W,H --json`. Pass: exit 0 (peak inside the focus, density ratio met, no competing spot).
- **Thumbnail read** (indie and up): shrink the capture to 160 px wide; a fresh reviewer agent or
  the person names the subject and where they would go. Pass: they name the intent.
- **Aspect ratios** (indie and up): a capture per target ratio passes the attention check.

## Gotchas

- Subject dead centre in every frame → static, posed look → move it to a third unless the scene
  is formal or confrontational on purpose.
- Detail everywhere → the eye has nowhere to rest → lower detail and contrast away from the focal
  point; detail is a spotlight.
- Brightest spot is a sky or a lamp, not the goal → players look at the wrong thing → the script
  reports the peak outside focus; darken or move the distraction.
- Horizon cutting the frame in half → indecisive frame → put it on the upper or lower third.
- Tangents (edges that just touch) → shapes merge and flatten → overlap clearly or separate.
- HUD over the focal point → the moment is hidden → frame the focal point away from HUD zones.
- Framed only for 16:9 → the goal is cropped on phones or ultrawide → check every target ratio.

## Explain to the user

"I composed each important view so your eye lands on what matters first: the strongest contrast,
the accent colour and the lines of the scene all point there. A script looks at screenshots and
confirms the brightest, busiest spot is the one we meant, with nothing competing."

## Resources

- `assets/frame-review.md`: intent and check result per key view.
- `scripts/focal_check.py`: attention peak, thirds and focus check; `--out` writes an overlay.
- `references/composition-rules.md`: read when blocking thumbnails, fixing a failed check, or
  framing menus and key art.

## Related skills

- `cinematography`: lens choice and camera movement for the frame.
- `cinematics-and-camera`: shot sizes and continuity in cutscenes.
- `level-design`: sightlines, landmarks and paths that composition frames.
- `color-theory`: the accent and value bands that mark the focal point.
- `lighting-and-mood`: light that carries the contrast.
- `ui-hud-design`: HUD zones that must stay off the focal point.
- `decision-cards`: how every question here is asked.

## Sources

- Rule of thirds, leading lines, lead room, depth layers and focal hierarchy are common practice
  in painting, photography and cinematography.
- Attention cues (local contrast, global contrast, colour) follow the saliency literature, for
  example Itti, Koch and Niebur, "A Model of Saliency-Based Visual Attention for Rapid Scene
  Analysis", IEEE PAMI 1998; `focal_check.py` is a much simpler model.
- Last verified: 2026-12-18.
