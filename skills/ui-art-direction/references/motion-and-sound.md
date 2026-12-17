# UI motion and sound

Contents: what UI motion is for; duration table; easing; liveliness presets; reduced motion;
button feedback recipe; screen transitions; UI sound set and hand-off to audio-sfx; diegetic
motion; checking motion.

## What UI motion is for

Motion in menus does three jobs: confirm that an input landed (press feedback), show where
something came from or went (screen and dialog transitions), and draw the eye to one change
(a new item, an error). Anything else is decoration and is the first thing to cut. Apple's
Human Interface Guidelines ask for purposeful, brief, precise feedback motion, motion that can
be cancelled, and motion that is optional because some players cannot or do not want to see
it.

Never make the player wait for an animation before input is accepted. Accept the next input
during a transition and skip to its end.

## Duration table

| Event | Default | Range in the checker | Source |
|---|---|---|---|
| Button press feedback | 100 ms | 50–1000 ms | Material 3 tokens Short1–Short4 are 50–200 ms; 100 ms is common practice |
| Focus moves to the next item | 100–150 ms | 50–1000 ms | common practice; keep it shorter than the time between stick repeats |
| Tooltip appears | 100 ms fade | 50–1000 ms | common practice |
| Dialog opens | 200 ms | 50–1000 ms | Material motion: desktop transitions 150–200 ms |
| Screen enters | 250 ms | 50–1000 ms | Material motion: mobile transitions about 300 ms, entering 225 ms |
| Screen exits | 200 ms | 50–1000 ms | Material motion: exiting 195 ms; exits faster than entries |
| Anything | over 400 ms feels slow | warning on `*feedback*` entries | Material motion: transitions over 400 ms may feel too slow |

The checker's 50–1000 ms range is the span of the Material 3 duration tokens (Short1 50 ms to
ExtraLong4 1000 ms). A reduced-motion entry may be 0 ms (instant).

Couch play on a TV tolerates the same timings; what changes is distance, so make feedback
bigger, not longer.

## Easing

Material 3 easing tokens, as cubic-bezier control points:

| Token | Curve | Use |
|---|---|---|
| standard | (0.2, 0, 0, 1) | small changes that stay on screen: focus, toggles |
| emphasized decelerate | (0.05, 0.7, 0.1, 1) | things entering: screens, dialogs |
| emphasized accelerate | (0.3, 0, 0.8, 0.15) | things leaving |
| linear | (0, 0, 1, 1) | fades and colour changes only |

Engine equivalents: Godot `Tween.TRANS_CUBIC` or `TRANS_QUART` with `EASE_OUT` for entering,
`EASE_IN` for leaving; Unity USS `ease-out-cubic`, `ease-in-cubic`, `ease-out-back` for overshoot;
Unreal curves in Widget Animations. Overshoot (back, elastic, bounce) belongs only to the
"lively" preset.

## Liveliness presets (decision card)

| Preset | What changes | Fits |
|---|---|---|
| subtle (recommended) | fades and short slides, press scale 0.96, no overshoot | most games, any mood |
| lively | overshoot on press and dialog open, items stagger in 30–50 ms apart, idle shimmer on the focused item | stylish or comic games, like *Persona 5* |
| none | instant state changes, colour only | strategy, sims, very dense screens, low-end hardware |

Stagger values and press scale are common practice; tune them on the capture.

## Reduced motion

Provide a reduced-motion setting (owned by `settings-and-options`) and, when the platform
exposes a system "reduce motion" preference, start from it.

| Normal motion | Reduced version | Source |
|---|---|---|
| slide, zoom or scale transition | fade (dissolve) or instant cut | Apple reduced-motion evaluation criteria |
| bounce or overshoot | none | Apple reduced-motion evaluation criteria |
| parallax and depth effects on menus | off | Apple reduced-motion evaluation criteria |
| looping decorative animation (idle shimmer, drifting background) | stopped | WCAG 2.2 SC 2.2.2; Game Accessibility Guidelines (background movement, intermediate) |
| motion triggered by an interaction | can be turned off unless essential | WCAG 2.2 SC 2.3.3 (AAA) |
| meaningful transition | keep a non-moving version (fade, highlight, colour change) | Apple reduced-motion evaluation criteria |

Xbox Accessibility Guideline 117 also asks for a way to disable or pause moving, blinking,
scrolling or flashing content. Flashing thresholds belong to `accessibility` and `game-feel`.

The checker enforces: every normal motion entry has a reduced entry, its duration is between
0 and the normal one, and its type is not slide, scale, spin, bounce, parallax or zoom.

## Button feedback recipe

1. On press: scale to 0.96 (common practice) over the feedback duration with the standard
   curve, darken to the pressed colour, play the confirm sound on release.
2. On release: return to the focus look.
3. Reduced motion: colour change only, same sound.
4. Disabled press: no scale, play the error sound, show the reason (tooltip or message).

Scale from the centre (Godot `pivot_offset`; USS `transform-origin: center`).

## Screen transitions

- Push (go deeper): new screen enters from the right or fades up; old screen dims.
- Pop (back): reverse direction, faster than the push.
- Modal: scrim fades in, dialog scales from 0.95 or fades in; focus moves to the safe choice.
- Keep transitions on unscaled time so a paused game still animates its menu.
- For right-to-left languages, mirror the slide direction.

Screen flow and the screen stack itself belong to `menu-system` and `ui-hud-design`.

## UI sound set

| Event | Character | Notes |
|---|---|---|
| hover / focus move | very short, soft, low in the mix | plays often: it must not tire; rate-limit when the stick repeats |
| confirm | short, bright, clearly positive | plays on release, not on press |
| back / cancel | short, lower or reversed version of confirm | same family as confirm |
| error / not allowed | short, dull, distinct from back | never the only signal: also show why |
| open / close panel | optional soft whoosh or paper sound that fits the mood | |
| slider tick | tiny click per step | rate-limit; skip when held |

Hand-off to `audio-sfx`: give the list with mood words, maximum length per sound (common
practice: under 200 ms for hover and confirm), and the file names from the theme spec
`sounds` object. Loudness and buses (UI bus separate from music and effects) belong to
`audio-mix`. Wire the sounds once in the theme or a UI sound service, not per button
(Unreal button styles and CommonUI button styles carry hover, press and click sounds).

## Diegetic motion

UI that lives in the world (a wrist display, a journal, a hologram) moves with the world:
tie it to the camera or object, keep text billboarded and readable, and in reduced-motion mode
stop sway and bob on it. Keep critical values readable without the motion.

## Checking motion

1. Record a capture of the UI zoo screen with normal and reduced motion
   (`forjia engine capture` per state, or a screen recording).
2. Step through frames: feedback starts on the press frame, durations match the spec, no
   transition blocks the next input.
3. In reduced motion, nothing slides, scales, bounces or loops.
4. Play 2 minutes of menu navigation with sound: hover sound does not grate; confirm and back
   are told apart with eyes closed.
