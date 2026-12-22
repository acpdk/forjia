---
name: release-checklist
description: >
  Takes a finished game to a releasable state: release builds for every target platform,
  budgets and stability, the basic accessibility tier, localisation, licences and third-party
  notices, AI-content disclosure, the store page and the hand-off to each store's publish
  skill, and console certification planning. Use for "is it ready to ship", "release build",
  "launch checklist", "which stores", a demo or an update going public. Not for uploading to a
  store (use that store's publish skill) or exporting a single build (use build-and-ship).
---

# Release checklist

Make sure nothing a player, a store or a platform holder will check is left to chance. The
outcome is a filled `docs/release-checklist.md` where every item for the game's scope is done
with its artifact or marked not applicable with a reason, and `scripts/check_release.py` passes.

## When to use

- The release milestone, and every public build after it: demo, early access, patch, DLC.
- A jam submission (short version: untagged items only).
- The person asks whether the game is ready to ship or what is missing.

**Not this skill:** exporting and packaging builds (`build-and-ship`, engine skills), uploading
and store configuration (`steam-publish`, `itch-publish`, `epic-publish`, `gog-publish`,
`google-play-publish`, `apple-publish`, `console-publish`), the store page (`store-listing`),
accessibility design
(`accessibility`), translation work (`localization`), performance work (`performance-budgets`).

## Inputs

- `game.yaml`: `scope`, `targets`, `budgets`, `milestone` (should be `beta` or `release`).
- `docs/assets.csv`, `THIRD_PARTY_NOTICES.md`, `docs/debt.md`, the game sheet's guarantees.
- `.forjia/decisions.json`: choices already taken. Ask the cards in Decision points that are not
  recorded there. Legal questions (rating, trademarks, privacy) are theirs to confirm.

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
| Where will the game be released first? | itch.io (recommended for a first game: free and quick to upload) / Steam, alone or with Epic and GOG (PC; fees and store reviews) / Google Play and the App Store (phones; developer accounts, reviews, a 12-tester test for new personal Play accounts) / consoles (apply to each platform holder; months of lead time) | *Always*, at step 1 |
| How will players get it? | Free or pay what you want (recommended for a first game: more people try it) / a fixed price / a free demo and a paid full game | At step 1 |
| When should it go out? | As soon as every check passes (recommended) / on a fixed date you choose (we cut to fit) / after one more round of outside playtests | At step 1 |
| Does the game collect any data about players? | No data at all (recommended: nothing to disclose) / crash reports only, with the player's consent / gameplay statistics (needs a privacy notice) | At step 7 |
| A release check fails: hold the release or ship with a known issue? | Hold and fix it (recommended) / ship and list it as a known issue (only if players are not harmed and no store or licence rule is broken) | *Always*, at step 9 when `check_release.py` fails |

## Workflow

1. **Copy** [the checklist](assets/release-checklist.md) to `docs/release-checklist.md`; fill
   name, version and targets. Ask the store, price and release-date cards (Decision points).
2. **Builds.** For each target in `game.yaml`: `forjia engine build --platform P --configuration release`
   (hand to `build-and-ship` for presets, signing and packaging). Launch each on a clean machine or
   account; record paths and sizes in the Artifacts table.
3. **Budgets and stability.** `forjia budget --build PATH` per target; performance on minimum
   reference hardware with `perf_summary.py` (in `gamedev-method`); guarantee tests in full CI;
   `check_debt.py docs/debt.md --closing release`.
4. **Accessibility basic tier** with `accessibility`; mark each item with its evidence (a capture
   of the settings menu, a test of remapping).
5. **Localisation** with `localization`: every launch language complete and checked in-game.
6. **Licences and notices.** `python <skills>/asset-production-plan/scripts/check_asset_list.py docs/assets.csv --commercial --notices THIRD_PARTY_NOTICES.md`.
   Add the engine's licence notice (see [legal](references/legal.md)), font licences, and list
   AI-generated rows for store disclosure.
7. **Store.** Ask the player-data card if not answered. Prepare the page with `store-listing`,
   then hand to each chosen store's skill with the build folders, the notices, the AI-content
   rows, the accessibility list and the specs from the game sheet's reference hardware:
   `steam-publish`, `itch-publish`, `epic-publish`, `gog-publish` (PC), `google-play-publish`,
   `apple-publish` (mobile and Mac App Store), `console-publish` (consoles). A store without a
   skill: follow its official documentation; never guess fields.
   In a one-shot run, the store account, fees, page creation and upload are the person's: prepare
   everything (builds, text, captures, the exact upload command) and hand it over as the plan's
   `store-page` task (`game-orchestrator`); never wait on it.
8. **Platform certification (consoles).** Plan with `console-publish`; follow [certification](references/certification.md):
   requirements come only from each platform holder's developer program; this skill invents none.
9. **Check:** `python scripts/check_release.py docs/release-checklist.md --scope SCOPE --require BUILD_PATH ... --require THIRD_PARTY_NOTICES.md`.
   On a failed item, ask the hold-or-ship card.
   **Delivery gate:** `python scripts/delivery_gate.py --root . --build BUILD_PATH` for every
   build or zip. The game is not finished, packaged or QA-approved until it exits 0: feature-qa's
   `docs/qa/coverage.md` with every case green (a first, playable delivery may leave limits,
   combinations and rapid input `later`, for the polish round), music the bot heard at the game's real output
   for at least 8 s in a row (not only an AudioContext that runs, not beeps) and on every
   screen that needs it (title, main menu, game over, results, pause unless silent on
   purpose, every play state), depth in play (every progression step, variation and choice
   of `docs/core-loop.json` met by the bot, `fun-review depth`), the ending the request owes reached from the title
   (`game-completion`), and `CREDITS.md`
   at the root and inside the build. The hold-or-ship card never covers it: a failure is fixed,
   never shipped. Your own check script, your own route goals or a `.forjia/qa.json` you wrote
   are not evidence. A tech demo or a prototype owes only what it promised to show and CREDITS.
10. **Person's sign-off.** They play the release build on their own hardware and approve it.
    Then `python <skills>/scope-and-milestones/scripts/set_milestone.py --to release` if not already.

## Defaults

| Item | Default | Source |
|---|---|---|
| Build configuration | release / shipping, no debug overlays, logging at warning level | engine docs |
| Clean-machine test | a fresh user account or VM without the editor or SDKs | common practice |
| Version | Semantic versioning `MAJOR.MINOR.PATCH`, shown in the main menu and tagged in Git | semver.org |
| Debug symbols | Archived privately per build, never shipped | common practice |
| Accessibility basic tier | Remappable controls, subtitles, no colour-only information, separate volume controls, readable text, no harmful flashing, saved settings | Game Accessibility Guidelines (basic) |
| Credits | `CREDITS.md` (every author, tool, font, sound and music track with its licence) and `THIRD_PARTY_NOTICES.md`, shipped in every build and shown in-game or next to the executable | licence texts |
| Engine notice | As the engine requires (Godot: its MIT licence text and third-party notices) | Godot docs, complying with licenses |

## Depth by scope

| Scope | What changes |
|---|---|
| jam | Untagged items only; the jam's own rules come first (`game-jam`); upload with `itch-publish`. |
| indie | All `{indie}` items; one clean-machine test per OS; store pages via `store-listing` and the store skills. |
| aa | All `{aa}` items: soak tests, trademark check, certification planning if consoles are targeted, release candidate builds with a freeze period. |
| aaa | All items, plus certification passes per platform and region, rating boards per region, day-one patch plan, staged rollout. |

## Review gate

| Check | Command | Pass |
|---|---|---|
| Checklist complete | `python scripts/check_release.py docs/release-checklist.md --scope SCOPE --require BUILD...` | exit 0 |
| Budgets | `forjia budget --build PATH` for each target | `data.problems` empty |
| Licences and credits | `check_asset_list.py ... --commercial --notices THIRD_PARTY_NOTICES.md` | exit 0 |
| Debt | `check_debt.py docs/debt.md --closing release` | exit 0 |
| Delivery gate | `python scripts/delivery_gate.py --root . --build BUILD_PATH` for each build | exit 0: QA coverage all green, music heard, depth shown in play, the ending reached, CREDITS in the root and the build |
| Builds run | `verify` on each release build (run, capture, logs) | exit 0, captures attached |

## Gotchas

- **Testing only the editor build** → release builds strip or change things → test the exported build.
- **Works on the developer machine only** → missing runtimes or files → clean machine or account.
- **Debug menu ships** → players find cheats or crashes → search for debug flags; test the release configuration.
- **Missing credits for CC-BY assets** → licence breach → the notices check before upload.
- **The agent approved its own game** (its own check script and goals, a pass file it wrote, a
  QA run of 1 s) → menus, music and credits never checked → only `delivery_gate.py` decides; it
  reruns feature-qa's check and the music check itself.
- **An impressive first screen with nothing behind it** → effects, no game → the depth check
  needs the card's progression, variations and choices in the bot logs.
- **"Has audio" but no music** (an AudioContext that runs, a beep per event) → the bridge
  measures the real output; the gate needs one stretch of 8 s of sound.
- **Music only while playing** (a silent title and game over) → the gate splits the measure by
  screen and needs each music state to sound for half of its time on screen; hold the bot on
  each screen for 3 s or more with a `wait` step.
- **Engine notice forgotten** → licence breach for engines that require it → add it to credits.
- **Store specs copied from another game** → refunds and reviews → use the measured reference hardware.
- **Inventing console requirements** → certification failure → only the platform holder's documents count.
- **Patch breaks old saves** → players lose progress → the old-save fixture test is a release item.

## Explain to the user

"Before release I went through a checklist: the game was built for each platform and tested on
a clean computer, it fits its size and speed targets, the basic accessibility options are in, the
translations are complete, and every borrowed asset is credited as its licence requires. A
final gate refused to call it done until a bot had pressed every button and used every mechanic,
had heard the music really playing, and found the credits file in the build. What
is left needs you: playing the final build and approving it."

## Resources

- [release checklist](assets/release-checklist.md): copy at step 1.
- [legal](references/legal.md): notices, engine licences, privacy, ratings, AI disclosure. Read at step 6.
- `scripts/delivery_gate.py`: the delivery gate (feature QA, music heard, depth in play, ending reached, CREDITS); `--help`;
  `--json`; exit 0 pass, 1 blocked, 2 bad input. `game-orchestrator` runs it before
  `final-review` is done and in its report; `build-and-ship`'s `ship_check.py` runs it on every
  build.
- [certification](references/certification.md): console and platform holder process. Read at step 8.
- `scripts/check_release.py`: checks the filled checklist by scope and required files. `--help`,
  `--json`; exit 0 ready, 1 open items, 2 bad input.

## Related skills

- `build-and-ship`: export presets, packaging, signing.
- `store-listing`: the store page text and art for every store.
- `steam-publish`, `itch-publish`, `epic-publish`, `gog-publish`, `google-play-publish`,
  `apple-publish`: store setup and uploads; `console-publish`: consoles.
- `accessibility`, `localization`, `performance-budgets`, `playtesting`.
- `asset-production-plan`: licences and credits; `scope-and-milestones`: the release milestone.
- `verify`: the evidence for each build.
- `feature-qa`, `audio-to-engine`, `playthrough-bot`: the coverage, music cues and bot runs the
  delivery gate rereads.
- `decision-cards`: how every question here is asked.

## Sources

- Game Accessibility Guidelines: https://gameaccessibilityguidelines.com
- Xbox Accessibility Guidelines: https://learn.microsoft.com/en-us/gaming/accessibility/guidelines
- Godot, complying with licenses: https://docs.godotengine.org/en/stable/about/complying_with_licenses.html
- Creative Commons attribution practices: https://wiki.creativecommons.org/wiki/Recommended_practices_for_attribution
- International Age Rating Coalition: https://www.globalratings.com
- Semantic Versioning: https://semver.org
- Last verified: 2026-12. Not legal advice.
