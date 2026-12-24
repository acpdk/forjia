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

## Which part to read

| Your task | Read |
|---|---|
| Build a rule, level, HUD, menu, control or export and `docs/platform.json` exists | this page only |
| `platform-plan`, `platform-review`, a guided game with no plan yet, or a new device or resolution | this page, then all of [making and proving the plan](references/plan-and-review.md) before any other step |

## Decision points

Decision cards (`decision-cards`). `gamedev-start` asks the device and screen cards at kickoff;
here they are asked only when the game has no answer recorded yet.

In a one-shot run (`collaboration.mode: oneshot`) ask none of these: take the brief's `platform`,
else the recommended option, and record it with `"auto": true`. A step that would wait on the
person (a play test on a phone) is done by a bot run and a reviewer agent instead.

| Question | Options (recommended first) | Ask when |
|---|---|---|
| Which device is the game for? | PC (computer, 1920x1080 screen, keyboard, mouse and gamepad) / mobile (phone and tablet, touch) / both, each designed for its device (more work: two control schemes, two UI sizes, two level lengths) | *Always*, at step 1 when no profile is recorded |
| Which screens must it support? | PC: 1920x1080 only / 1080p plus 1440p, 4K and ultrawide / Mobile: tall phones and tablets | At step 1, after the device |
| How is the phone held? | portrait, one hand (casual, puzzle, idle) / landscape, two thumbs (action, racing, platformer) | At step 1 for a mobile profile |
| How do touch players aim or move? | automatic aim and a floating stick (recommended for action) / tap where to go / drag to aim, release to act | At step 3 for a mobile profile whose game needs aiming or movement |

The step numbers are those of [making and proving the plan](references/plan-and-review.md).

## Workflow

For a task that builds to a finished plan:

1. **Read** every profile in `docs/platform.json`. Its numbers win over any skill's defaults.
2. **Build for each profile**, never for one and then shrink it. On touch: no hover, no key or
   click, at most two fingers at once, no pixel precision.
3. **Take from the profile what your task owns:** mechanics and combat take `mechanics` (aim help,
   merged actions, timing windows); levels take `levels` and `session` (a mobile room ends at an
   autosave and is never longer than the session); HUD and menus take `ui`, `scaling`,
   `safe_area` and every entry of `resolutions`; controls take `input`; performance takes
   `performance`.
4. **Check** your part at every resolution of every profile (Review gate). A value of the plan
   that cannot work goes in your report under `requests`; do not change the plan yourself.

## Review gate

| Check | Command | Pass |
|---|---|---|
| Plan still valid | `python scripts/check_platform.py plan docs/platform.json --brief .forjia/brief.json` | exit 0 |
| UI you made | captures at every resolution of every profile | no clipped, stretched or covered element |

The gates of the plan and of the whole game are in the reference.

## Gotchas

- **Mobile version = PC version with on-screen buttons** → too many buttons, tiny text, long
  levels → redesign the part for thumbs and short sessions from the plan.
- **UI laid out at one resolution and stretched** → blurry or squashed on other aspect ratios →
  lay out at the base, anchor to edges, expand the view (engine row in profiles).
- **Controls under the notch or the home bar** → missed taps → read the safe area every frame
  the screen rotates or resizes.
- **A web game is silent on some iPhones** → Safari plays Ogg only since iOS 18.4 → ship an MP3 (or
  AAC) copy of every sound when a web target includes phones (`audio-to-engine`, Gotchas).
- **A phone browser game laid out full screen** → the browser's own bars take 15 to 23 % of the
  height and the bottom controls fall outside → size to the visible page (`100dvh`) and prove
  every screen at the plan's `browser_page` size too.
- **Hover tooltips** → touch players never see them → show the same on tap or focus.

## Resources

- [making and proving the plan](references/plan-and-review.md): the full workflow, default sizes
  and budgets, and the gates of `docs/platform.json` and of every screen.
- [profiles](references/profiles.md): the PC vs mobile table, the plan, dump and capture
  formats, resolutions and engine scaling settings. Read at step 2.
- [blank plan](assets/platform.json): copy to `docs/platform.json`; keep the brief's devices.
- `scripts/check_platform.py`: `brief`, `plan`, `ui`, `captures`; `--json`; exit 0 pass, 1
  problems, 2 bad input.
- `references/skill-sources.md`: where the numbers come from; only to check or update one.

## Related skills

- `ui-hud-design`, `menu-system`: hierarchy, scaling policy, safe areas, focus.
- `level-design`: level length and save points per device.
