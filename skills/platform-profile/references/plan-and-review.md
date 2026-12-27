# Making and proving the platform plan

Contents: inputs, workflow, defaults, depth by scope, review gate, gotchas.

Read this whole file when your task is `platform-plan` or `platform-review`, when a guided game
has no `docs/platform.json` yet, or when a device or resolution is added. A task that only builds
to a finished plan does not need it. The decision cards are in `SKILL.md`.

## Inputs

- `.forjia/brief.json` `platform` (one shot) or `game.yaml` `game.platform` (guided): the
  profiles, each with `device`, `orientation` and `resolutions`. Without one, the default is
  one PC profile, landscape, 1920x1080; say so.
- `game.yaml` `targets`, `docs/design.md` (pillars), `docs/mechanics.json` when it exists.
- `.forjia/decisions.json`: answers already given.
- Decide yourself: the binding of each action, the scaling mode, the reference phone, budgets
  from Defaults, the exact sizes. The person never chooses dp, dpi or stretch modes.

## Workflow

1. **Read the profiles.** `forjia run platform-profile/check_platform.py brief .forjia/brief.json` (guided:
   `.forjia/answers.json`; `forjia project validate` also checks `game.platform`). A phone target
   needs a mobile profile, never a port of the PC one; a game for phone browsers is a mobile
   profile with the `web` target.
2. **Start the plan** from [the blank plan](../assets/platform.json): list every
   screen of the game in `screens` (title, HUD, pause, settings, ending and the rest), keep one
   profile per device in the brief, list every requested resolution (the first is the base the
   UI is laid out at), for a phone browser game add the size of its page (`browser_page`) and write `scaling` with the engine row of [profiles](profiles.md).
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
8. **Check the plan.** `forjia run platform-profile/check_platform.py plan docs/platform.json --brief
   .forjia/brief.json` (guided: `--brief .forjia/answers.json`, the answers `game.yaml` was
   written from). Fix every problem; read the warnings.
9. **Prove it in the engine** once screens exist: `forjia play screens` captures every planned
   screen at every resolution of every profile and measures its UI; write by hand only the dumps
   it says it could not measure ([formats](profiles.md)), then run
   `check_platform.py ui .forjia/platform/ui/ --plan docs/platform.json` and
   `check_platform.py captures .forjia/platform/captures/ --plan docs/platform.json`.
   A task that builds only some screens adds `--screens <its screens, joined by commas>` and proves
   those (`forjia play screens` takes the same `--screens`); the platform review runs both without it.

## Defaults

| Item | PC | Mobile | Source |
|---|---|---|---|
| Base resolution | 1920x1080, landscape | 1080x2400 portrait (2400x1080 landscape) | Steam Hardware Survey (1080p most common); common practice for phones |
| Extra resolutions when asked | 2560x1440, 3840x2160, 1280x720, 2560x1080 | a 4:3 tablet, 1536x2048, or a 16:9 phone; shapes at least 15 % apart | common practice |
| Page of a phone browser (`web` target) | n/a | `browser_page`: the squarest phone's width, 77 % of its height in portrait, 87 % in landscape; for a 1080x2400 phone, 1080x1848 | Playwright device list (iPhone 14 and 15) |
| Reference phone | n/a | 360 dp wide: 1080x2400 at 480 dpi | common phones in the Playwright device list |
| Input | keyboard and mouse plus gamepad, rebindable | touch, at most 2 fingers at once, floating stick, no hover | Apple HIG, game controls |
| Touch target | n/a | 48 dp, 8 dp apart (about 9 mm); Apple 44 pt, 28 pt at least; the cells of a grid the player presses touch each other, so they are one `grid` with cells of at least 28 dp | Android accessibility help; Apple HIG |
| Minimum text | 18 px at 1080p, scaled with height | 18 px per 100 dpi (87 px at 480 dpi) | Xbox Accessibility Guideline 101 |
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
| Profiles valid | `forjia run platform-profile/check_platform.py brief .forjia/brief.json` | exit 0 |
| Plan complete and device-true | `forjia run platform-profile/check_platform.py plan docs/platform.json --brief .forjia/brief.json` | exit 0 |
| UI sizes and safe area | `forjia run platform-profile/check_platform.py ui .forjia/platform/ui/ --plan docs/platform.json` | exit 0 |
| Every screen at every resolution | `forjia run platform-profile/check_platform.py captures .forjia/platform/captures/ --plan docs/platform.json` | exit 0, and a reviewer finds no clipped or stretched element in the PNGs |
| Plays on its device | a full `playthrough-bot` run per profile; browser games: one route per profile with `"profile"` and, on mobile, `touch:<target id>` controls | `run_end` reached in each; in a browser game `result.json` `screen` names the profile |

## Gotchas

- **Mobile version = PC version with on-screen buttons** → too many buttons, tiny text, long
  levels → the plan check refuses the same session, levels, UI or performance; redesign mechanics.
- **UI laid out at one resolution and stretched** → blurry or squashed on other aspect ratios →
  lay out at the base, anchor to edges, expand the view (engine row in profiles).
- **Controls under the notch or the home bar** → missed taps → read the safe area every frame
  the screen rotates or resizes; the `ui` check fails anything outside it.
- **A phone browser game laid out full screen** → the browser's bars take 15 to 23 % of the height
  → list the page's size as `browser_page` and size the game to the visible page (`100dvh`).
- **Hover tooltips** → touch players never see them → show the same on tap or focus.
- **Phone game judged from a two-minute run** → it slows down when hot → soak for 10 minutes.
- **Session longer than a phone break** → players quit and lose progress → autosave on every
  room and when the app leaves the screen.
- **Only 1080p tested on PC when the person asked for 4K** → UI too small or blurry → capture
  every requested resolution.
