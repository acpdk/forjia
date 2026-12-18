---
name: platform-profile
description: >
  Adapts the whole game design to each device it ships on, PC (default 1920x1080, keyboard,
  mouse and gamepad) or mobile (touch, portrait or landscape): controls, mechanics, UI and touch
  target sizes, session length, levels, performance budgets, orientation and every resolution
  asked, so a phone game is never the PC game on a small screen. Use for "make it for phones",
  "PC and mobile", "support 4K or ultrawide", "touch controls". Not for HUD hierarchy (use
  ui-hud-design) or binding code (use input-systems).
---

# Platform profile

Turn the devices named at kickoff into one platform plan, `docs/platform.json`: per device, how
the player gives input, how the rules change, how big the UI is, how long a session and a level
last, what performance the device must hold, and every screen size it must look right on. Every
worker builds to it and every review checks it, so a mobile game is designed for thumbs and
short sessions from the first mechanic, and a PC game takes full advantage of keyboard, mouse,
gamepad and a large screen.

## When to use

- A new game's design phase: the `platform-plan` task of a one-shot run, or step 2 of a guided
  game once `game.yaml` has `game.platform`.
- The person adds or changes a device ("also on phones", "only mobile") or asks for more
  resolutions (1440p, 4K, ultrawide, Steam Deck).
- A mechanic, level, HUD or menu is designed or reviewed: read the plan first.
- UI breaks at another resolution, a touch button is missed, or a phone build overheats.

**Not this skill:** HUD hierarchy and readability rules (`ui-hud-design`); the action map and
rebinding code (`input-systems`); frame-time budgets and measurements (`performance-budgets`);
store builds and signing (`build-and-ship`); the kickoff questions (`gamedev-start`).

## Inputs

- `.forjia/brief.json` `platform` (one shot) or `game.yaml` `game.platform` (guided): the
  profiles, each with `device`, `orientation` and `resolutions`. Without one, the default is
  one PC profile, landscape, 1920x1080; say so.
- `game.yaml` `targets`, `docs/design.md` (pillars), `docs/mechanics.json` when it exists.
- `.forjia/decisions.json`: answers already given.
- Decide yourself: the binding of each action, the scaling mode, the reference phone, budgets
  from Defaults, the exact sizes. The person never chooses dp, dpi or stretch modes.

## Decision points

Ask each as a decision card (`decision-cards`): the options below, recommended first, and
always a free "Other" option. `gamedev-start` asks the device and screen cards at kickoff; here
they are asked only when the game has no answer recorded yet.

In a one-shot run (`collaboration.mode: oneshot`) ask none of these: take the brief's
`platform`, else the recommended option, and record it with `"auto": true`. A step that would
wait on the person (a play test on a phone) is done by a bot run and a reviewer agent instead.

| Question | Options (recommended first) | Ask when |
|---|---|---|
| Which device is the game for? | PC (computer, 1920x1080 screen, keyboard, mouse and gamepad) / mobile (phone and tablet, touch) / both, each designed for its device (more work: two control schemes, two UI sizes, two level lengths) | *Always*, at step 1 when no profile is recorded |
| Which screens must it support? | PC: 1920x1080 only / 1080p plus 1440p, 4K and ultrawide / Mobile: tall phones and tablets | At step 1, after the device |
| How is the phone held? | portrait, one hand (casual, puzzle, idle) / landscape, two thumbs (action, racing, platformer) | At step 1 for a mobile profile |
| How do touch players aim or move? | automatic aim and a floating stick (recommended for action) / tap where to go / drag to aim, release to act | At step 3 for a mobile profile whose game needs aiming or movement |

## Workflow

1. **Read the profiles.** `python scripts/check_platform.py brief .forjia/brief.json` (guided:
   `.forjia/answers.json`; `forjia project validate` also checks `game.platform`). A phone target
   needs a mobile profile, never a port of the PC one; a game for phone browsers is a mobile
   profile with the `web` target.
2. **Start the plan** from [the example](assets/platform-pc-and-mobile.json): list every
   screen of the game in `screens` (title, HUD, pause, settings, ending and the rest), keep one
   profile per device in the brief, list every requested resolution (the first is the base the
   UI is laid out at) and write `scaling` with the engine row of [profiles](references/profiles.md).
3. **Input.** List every game action from the core loop in `docs/design.md` (and
   `docs/mechanics.json` when it exists) and bind it
   for each scheme: PC on `keyboard_mouse` and `gamepad`; mobile on `touch`, with `touches`
   (fingers at once, at most 2), described as a gesture or on-screen control, never a key or a
   click. An action that needs hover, a three-finger chord or pixel precision is redesigned for
   touch, not kept.
4. **Mechanics.** For mobile, write in `mechanics` how the rules change, each entry naming the
   action or rule it changes: aim help, merged actions (hold for the strong version), wider
   timing windows, fewer things at once, shorter rooms. Send the
   changes to `mechanics-design` so `docs/mechanics.json` holds per-device values.
5. **UI.** Set `ui` from Defaults. Mobile: thumb zones low on the sides, menus at the top,
   everything inside the safe area, controls hidden when unusable (`ui-hud-design` owns the rest).
6. **Session and levels.** Set `session` and `levels` per device from Defaults; on mobile, cut
   levels into rooms that end at an autosave, and pause and save when the app leaves the screen.
7. **Performance.** Set the per-device budget and hand it to `performance-budgets`; mobile uses
   the soak and headroom rules of `engine-optimization` (mobile-and-handheld reference).
8. **Check the plan.** `python scripts/check_platform.py plan docs/platform.json --brief
   .forjia/brief.json` (guided: `--brief .forjia/answers.json`, the answers `game.yaml` was
   written from). Fix every problem; read the warnings.
9. **Prove it in the engine** once screens exist: write UI dumps and captures of every planned
   screen at every resolution of every profile ([formats](references/profiles.md)), then run
   `check_platform.py ui .forjia/platform/ui/ --plan docs/platform.json` and
   `check_platform.py captures .forjia/platform/captures/ --plan docs/platform.json`.

## Defaults

| Item | PC | Mobile | Source |
|---|---|---|---|
| Base resolution | 1920x1080, landscape | 1080x2400 portrait (2400x1080 landscape) | Steam Hardware Survey (1080p most common); common practice for phones |
| Extra resolutions when asked | 2560x1440, 3840x2160, 1280x720, 2560x1080 | a 4:3 tablet, 1536x2048, or a 16:9 phone; shapes at least 15 % apart | common practice |
| Input | keyboard and mouse plus gamepad, rebindable | touch, at most 2 fingers at once, floating stick, no hover | Apple HIG, game controls |
| Touch target | n/a | 48 dp, 8 dp apart (about 9 mm); Apple 44 pt, 28 pt for menus | Android accessibility help; Apple HIG |
| Minimum text | 18 px at 1080p, scaled with height | 18 px per 100 dpi (72 px at 400 dpi) | Xbox Accessibility Guideline 101 |
| Session | 30–90 min, manual and checkpoint saves | at most 10 min, autosave, resume on return | common practice |
| Level length | 10–20 min | 2–4 min rooms, each ending at a save | common practice |
| Frame rate | 60 fps at the base resolution | 30 or 60 cap, 20–30 % headroom, 10 min soak | `engine-optimization` mobile-and-handheld |
| Memory and download | 4 GB, 2 GB (indie) | 1 GB, 200 MB (indie) | common practice |

## Depth by scope

| Scope | What changes |
|---|---|
| jam | One device; PC at the base resolution only, mobile at its two screen shapes; plan check and captures. |
| indie | Every requested resolution; UI dumps for HUD and menus; mobile soak on one phone. |
| aa | Two reference phones (mid-range first) or a low and a high PC; UI dumps for every screen. |
| aaa | As aa, plus each store's device requirements and certification checks named in the plan. |

## Review gate

| Check | Command | Pass |
|---|---|---|
| Profiles valid | `python scripts/check_platform.py brief .forjia/brief.json` | exit 0 |
| Plan complete and device-true | `python scripts/check_platform.py plan docs/platform.json --brief .forjia/brief.json` | exit 0 |
| UI sizes and safe area | `python scripts/check_platform.py ui .forjia/platform/ui/ --plan docs/platform.json` | exit 0 |
| Every screen at every resolution | `python scripts/check_platform.py captures .forjia/platform/captures/ --plan docs/platform.json` | exit 0, and a reviewer finds no clipped or stretched element in the PNGs |
| Plays on its device | bot log of a full run per profile (touch actions on mobile) | `run_end` reached in each |

## Gotchas

- **Mobile version = PC version with on-screen buttons** → too many buttons, tiny text, long
  levels → the plan check refuses the same session, levels, UI or performance; redesign mechanics.
- **UI laid out at one resolution and stretched** → blurry or squashed on other aspect ratios →
  lay out at the base, anchor to edges, expand the view (engine row in profiles).
- **Controls under the notch or the home bar** → missed taps → read the safe area every frame
  the screen rotates or resizes; the `ui` check fails anything outside it.
- **Hover tooltips** → touch players never see them → show the same on tap or focus.
- **Phone game judged from a two-minute run** → it slows down when hot → soak for 10 minutes.
- **Session longer than a phone break** → players quit and lose progress → autosave on every
  room and when the app leaves the screen.
- **Only 1080p tested on PC when the person asked for 4K** → UI too small or blurry → capture
  every requested resolution.

## Explain to the user

"Your game is built for the device you chose, not just shrunk onto it. On phones the controls
fit your thumbs, levels are short enough for a break and the game saves itself when you lock the
phone; on PC it uses keyboard, mouse or gamepad and a full 1080p screen. I checked every screen at
each size you asked for."

## Resources

- [profiles](references/profiles.md): the PC vs mobile table, the plan, dump and capture
  formats, resolutions and engine scaling settings. Read at step 2.
- [platform-pc-and-mobile.json](assets/platform-pc-and-mobile.json) and
  [platform-pc.json](assets/platform-pc.json): example plans to start from.
- `scripts/check_platform.py`: `brief`, `plan`, `ui`, `captures`; `--json`; exit 0 pass, 1
  problems, 2 bad input.

## Related skills

- `gamedev-start`: asks the device, screens and orientation at kickoff.
- `mechanics-design`: per-device values of each rule.
- `input-systems`: the action map and touch, keyboard, mouse and gamepad bindings.
- `ui-hud-design`, `menu-system`: hierarchy, scaling policy, safe areas, focus.
- `level-design`: level length and save points per device.
- `performance-budgets`, `engine-optimization`: budgets and the mobile soak.
- `build-and-ship`: builds per target.

## Sources

- Apple Human Interface Guidelines, Game controls (44x44 pt, 28x28 pt, thumb placement, floating stick): https://developer.apple.com/design/human-interface-guidelines/game-controls
- Android accessibility help, touch target size (48x48 dp, 8 dp apart): https://support.google.com/accessibility/android/answer/7101858
- Xbox Accessibility Guideline 101, text display (PC 18 px at 1080p; mobile 18 px at 100 dpi): https://learn.microsoft.com/en-us/gaming/accessibility/xbox-accessibility-guidelines/101
- Steam Hardware and Software Survey, primary display resolution: https://store.steampowered.com/hwsurvey
- Last verified: 2026-12.
