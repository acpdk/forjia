---
name: ui-hud-design
description: >
  Designs a game's HUD and the readability rules every screen follows: information hierarchy
  (critical, secondary, ambient), diegetic vs non-diegetic choices, readability at TV and
  handheld distance, text size and contrast, one scaling policy, safe areas, controller and
  keyboard focus, and an event-driven HUD. Use for HUD, inventory or shop screens, "can't read
  the UI" or UI that breaks at other resolutions. Not for the menu set and flow (use
  menu-system), the UI's look (use ui-art-direction) or teaching mechanics (use ux-onboarding).
---

# UI and HUD design

Deliver a HUD and menu set that the player can read at a glance from the couch or a handheld,
navigate with any input device, and that scales to every target screen: a HUD spec with hierarchy,
colours and sizes checked by a script, a screen-flow map, and captures at several resolutions.

## When to use

- Designing or reviewing a HUD, inventory, shop, map or dialogue box.
- UI clips or overlaps at another resolution or aspect ratio, ignores notches or TV overscan.
- A gamepad or keyboard player loses focus on a HUD, inventory or shop screen.
- Text is too small, low contrast, or meaning is carried by colour alone.

**Not this skill:** the full menu set, screen stack and save slots (`menu-system`); settings
content and graphics quality presets (`settings-and-options`); fonts, colours and component
states of the UI style (`ui-art-direction`); teaching mechanics and prompt wording
(`ux-onboarding`); widget, theme and focus APIs of one engine (`godot-ui-control` upstream and the engine skills); button pop and transition
juice (`game-feel`); rebinding logic (`input-systems` upstream); string tables (`localization`);
the full accessibility checklist (`accessibility`).

## Inputs

- `game.yaml` (`targets`, `dims`, `art_style`), `docs/design.md` (pillars: Fantasy-first games
  favour diegetic UI).
- `docs/platform.json` from `platform-profile`: every device and resolution the screens must fit,
  minimum text and touch target sizes, safe areas and hover rules; check dumps with
  `check_platform.py ui`.
- The list of information the player needs, and how often (always, in combat, on demand).
- `.forjia/decisions.json`: read it first; ask only the cards in Decision points not recorded
  there. Decide sizes, scaling and navigation yourself.

## Decision points

Ask each as a decision card (`decision-cards`): the options below, recommended first, and always a
free "Other" option.

In a one-shot run (`collaboration.mode: oneshot` or `phased`) ask none of these: take the option the
brief or the pillars imply, else the recommended one, and record it with `"auto": true`.
Any step that waits on the person (a confirmation, a listen or play test, a second
reviewer) is done by a fresh reviewer agent or a bot run instead (autonomy contract in
`game-orchestrator`).

| Question | Options (recommended first) | Ask when |
|---|---|---|
| What should the menus and HUD look like? | minimal: clean, out of the way / ornate: framed and decorated to match the world / in-world: shown on objects in the game, like *Dead Space* | *Always*, before step 2 |
| How much should stay on screen during play? | only what matters right now, the rest appears when it changes / everything always visible (busier screen) / almost nothing, the world tells you (fits in-world style) | *Always*, before step 3 |
| How should the player see danger or low health? | a bar or number plus an edge-of-screen effect / only on-screen bars and numbers / only in the world (character limps, ammo on the gun) | before step 2 |
| Where is the map or objective shown? | a corner of the screen / on demand from a button / nowhere, landmarks guide the player | before step 3, when the game has a map or objectives |

## Workflow

1. **Inventory the information**: every value the player needs, when, and what happens if they miss
   it. Rank each as critical (miss it and you fail: health, timer, incoming danger), secondary
   (helps decisions: ammo, map, objective) or ambient (nice to know: score, collectibles).
   See [HUD hierarchy](references/hud-hierarchy.md).
2. **Choose the presentation per item** from the style and danger cards (Decision points):
   non-diegetic (overlay), diegetic (in the world: ammo on the gun), spatial (world-anchored
   marker) or meta (screen-edge effects like a red vignette). Keep a non-diegetic fallback for
   critical items.
3. **Place by priority**: critical near the centre of attention or in a fixed corner the eye learns;
   secondary in corners; ambient hidden until it changes. How much stays visible follows the
   on-screen card; place the map where the map card chose.
4. **Size and colour for distance**: text ≥ 26 px at 1080p for console/TV, ≥ 18 px for PC, scalable
   to 200 %; contrast ≥ 4.5:1 for text and ≥ 3:1 for icons and bars; never colour alone.
5. **Set one scaling policy**: reference resolution 1920×1080, scale to fit, aspect `expand`,
   anchors and containers, never hard-coded positions. Critical UI inside the safe area.
   See [layout and flow](references/layout-and-flow.md).
6. **Map the screen flow** with [the template](assets/screen-flow.md) as a stack: push overlays, pop
   on back; only the top screen takes input; the screen below regains focus. The full menu set,
   its flow spec and checker belong to `menu-system`.
7. **Make every screen navigable without a pointer**: initial focus on open, predictable neighbours,
   focus style distinct from hover, focus trapped in modals, back always works.
8. **Drive the HUD from events** (`health_changed`), set the initial value on connect, never poll
   every frame.
9. **Write the HUD spec** from [the template](assets/hud-spec.csv) to `docs/hud-spec.csv` and run
   `python scripts/check_hud.py docs/hud-spec.csv --platform console` (and `pc`, `mobile` as targeted).
10. **Capture** each screen at 1280×720, 1920×1080, 2560×1080 (ultrawide) and, for mobile, a tall
    phone resolution (`forjia engine capture --resolution WxH`); check for clipping and overlap.

## Defaults

| Item | Default | Source |
|---|---|---|
| Text size at 1080p | ≥ 26 px console/TV, ≥ 18 px PC; scalable to 200 % | XAG 101 |
| Contrast | ≥ 4.5:1 text, ≥ 3:1 large text and key visuals | XAG 102 |
| Colour | never the only carrier of meaning | XAG 103; Game Accessibility Guidelines, basic |
| Subtitles | ≤ 2 lines, ≤ ~40 characters per line, speaker named, background opacity 0–100 % | XAG 104 |
| Reference resolution | 1920×1080, scale to fit, aspect expand | common practice (upstream game-ui-ux) |
| Unity CanvasScaler | Scale With Screen Size, 1920×1080, match 0.5 | common practice |
| Godot stretch | mode `canvas_items`, aspect `expand`; `integer` scale for pixel art | Godot docs, Multiple resolutions |
| Navigation | same input method as gameplay reaches every UI | Game Accessibility Guidelines, basic; XAG 112 |
| Critical HUD items | in the safe area; non-diegetic fallback | common practice |

## Depth by scope

| Scope | What changes |
|---|---|
| jam | Health or score, a title and a pause screen, one resolution captured, gamepad focus on every button. |
| indie | Full HUD spec checked for each target platform, screen-flow stack, captures at 4 resolutions, text scaling. |
| aa | UI style guide, contextual HUD, diegetic elements with fallbacks, automated focus test per screen, localisation-length tests with `localization`. |
| aaa | UI/UX team owns hierarchy per mode; platform certification UI rules per console; screen-reader support (XAG 106); usability lab tests of every flow. |

## Review gate

| Check | Artifact | Pass |
|---|---|---|
| Contrast, size, colour, safe area | `python scripts/check_hud.py docs/hud-spec.csv --platform P --json` per target | exit 0 |
| No clipping across screens | `forjia engine capture --resolution 1280x720`, `1920x1080`, `2560x1080` (+ mobile) | no clipped or overlapping element in any PNG |
| Navigable without a pointer | automated focus test (`forjia engine test --suite ui`) opening each screen | every screen has a focused control on open and after a modal closes |
| Text scales | capture at 200 % text scale | nothing clipped or lost |

## Gotchas

- **Nothing focused when a screen opens** → gamepad players are stuck → focus a control on open and
  again when a screen above closes.
- **Focus escapes a modal** → buttons behind it activate → disable focus and mouse on the screen below.
- **Hard-coded positions** → right at one resolution only → anchors and containers.
- **Pixel-art UI at fractional scale** → shimmer and blur → integer scaling.
- **Text sized for a monitor** → unreadable on a TV or handheld → 26 px at 1080p on console.
- **Red means danger, nothing else** → colour-blind players miss it → add shape, icon or label.
- **English-sized buttons** → German and French overflow → containers that size to content, test
  with pseudo-localisation (`localization`).
- **Menu state as booleans** (`is_paused`, `in_settings`) → breaks on the third overlay → screen stack.
- **Pausing freezes the pause menu** → menu animations on scaled time → run the menu while paused
  (Godot `PROCESS_MODE_ALWAYS`; Unity unscaled time).
- **HUD polls game state each frame** → coupling and wasted work → events with an initial value.
- **"What style do you want for the UI?" as an open question** → a non-expert stalls → ask a card
  with concrete styles and example games, plus "Other".
- **Everything on screen all the time** → critical items lost in noise → contextual HUD.

## Explain to the user

"I organised the screen by importance: what you must never miss is big, clear and always in the
same place; the rest appears only when it matters. Text is sized for playing on a TV, has strong
contrast, and never relies on colour alone. Every menu works with a controller, and I checked the
layout at several screen sizes."

## Resources

- [HUD hierarchy](references/hud-hierarchy.md): read at steps 1–4 for priority, diegetic types,
  readability at distance and contextual HUD.
- [Layout and flow](references/layout-and-flow.md): read at steps 5–8 for scaling settings per
  engine, safe areas, focus navigation, the screen stack and event-driven HUD.
- [HUD spec](assets/hud-spec.csv) and [screen flow](assets/screen-flow.md): fill at steps 6 and 9.
- `scripts/check_hud.py`: run at step 9. `--help`, `--json`; exit 0 pass, 1 problems, 2 bad input.

## Related skills

- `platform-profile`: devices, resolutions and the UI size checks per device.
- `menu-system`: menu screens, flow, back and focus rules, save slots.
- `settings-and-options`: settings tabs, graphics presets, rebinding, persistence.
- `ui-art-direction`: UI style guide, fonts, colours, states, motion.
- `ux-onboarding`: what the UI teaches and when.
- `accessibility`: text scaling, subtitles, colour-blind options, menu narration.
- `localization`: string tables and text expansion inside the layout.
- `game-feel`: UI pops and transitions.
- `godot-ui-control` (upstream) and the engine skills: widget and focus APIs.
- `decision-cards`: how every question here is asked.

## Sources

- Xbox Accessibility Guidelines 101, 102, 103, 104, 112, 113:
  https://learn.microsoft.com/en-us/xbox/accessibility/xbox-accessibility-guidelines/101 (and /102, /103, /104, /112, /113)
- Game Accessibility Guidelines, basic: https://gameaccessibilityguidelines.com/basic/
- WCAG 2.2 relative luminance and contrast ratio: https://www.w3.org/TR/WCAG22/#dfn-contrast-ratio
- Godot, Multiple resolutions: https://docs.godotengine.org/en/stable/tutorials/rendering/multiple_resolutions.html
- Upstream `game-ui-ux` skill, awesome-gamedev-agent-skills (Apache-2.0): scaling, safe area, focus,
  screen stack and event-driven HUD, rewritten here.
- Last verified: 2026-12-17.

---

Based in part on the `game-ui-ux` skill of [awesome-gamedev-agent-skills](https://github.com/gamedev-skills/awesome-gamedev-agent-skills) at commit
`70affc7` (Apache-2.0), rewritten and extended by ForjIA.
