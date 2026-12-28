# Release checklist

Game: [name] · Version: [x.y.z] · Targets: [from game.yaml] · Date: [YYYY-MM-DD]

Marks: `- [x]` done (with the artifact), `- [ ]` open, `- [~]` not applicable with
`N/A: reason` appended to the line. Tags: untagged items apply to every scope; `{indie}`, `{aa}`, `{aaa}` apply from that
scope up. Check with `check_release.py` from the release-checklist skill.

## Builds

- [ ] Release build for every target with `forjia engine build --platform P --configuration release` (artifact paths listed below)
- [ ] Each build launches on a clean machine or account that never had the editor installed
- [ ] Version number shown in the game and matches the tag
- [ ] No debug menus, cheats, test levels or verbose logging in the release build
- [ ] Builds archived with their debug symbols in private storage {indie}
- [ ] Release tagged in Git; source and asset sources backed up {indie}

## Budgets and stability

- [ ] `forjia budget --build PATH` within `game.yaml` budgets for every target
- [ ] Worst 1 % frame time within budget on minimum reference hardware (`perf_summary.py`, 10 runs) {indie}
- [ ] Soak test: memory stable over a long session {aa}
- [ ] All guarantee tests pass in full CI {indie}
- [ ] Saves from the previous public version load (patches and updates) {indie}
- [ ] No critical or high debt (`check_debt.py --closing release`) {indie}

## Accessibility (basic tier, details in the accessibility skill)

- [ ] Controls can be remapped
- [ ] Subtitles for all important speech, readable size
- [ ] No essential information conveyed by colour alone
- [ ] Separate volume controls (music, effects, voice)
- [ ] Readable default text size at the smallest supported resolution
- [ ] No harmful flashing or flicker
- [ ] Settings are saved between sessions
- [ ] Accessibility features listed on the store page {indie}

## Localisation

- [ ] All player-facing text comes from string tables, none hard-coded {indie}
- [ ] Every launch language complete and checked in-game (overflow, fonts with all glyphs) {indie}
- [ ] Store page languages match the languages in the game {indie}

## Legal and licences

- [ ] `check_asset_list.py docs/assets.csv --commercial --notices THIRD_PARTY_NOTICES.md --every-file ASSET_DIR` passes {indie}
- [ ] Nothing in the game copies a character, logo, song or text of others without their written permission
- [ ] Third-party notices shipped with the game (credits screen or file next to the executable)
- [ ] Engine licence notice included as the engine requires
- [ ] Font licences shipped with the fonts
- [ ] AI-generated content disclosed where the store asks for it
- [ ] Privacy policy written, reachable in the game, and published: always on Google Play and the App Store; elsewhere if it collects any data or has online features
- [ ] Patents looked at again: `check_patents.py docs/patents.json --release` passes {indie}
- [ ] Age rating obtained where the store or platform requires one {indie}
- [ ] Trademark and name check for the title done by the person {aa}

## Store and distribution

- [ ] Store page and builds handed to `steam-publish` / `itch-publish` (or the platform's own process)
- [ ] Capsule art, screenshots and trailer show the current build {indie}
- [ ] Minimum and recommended specs on the store page match the reference hardware {indie}
- [ ] Release notes written in plain language

## Platform certification {aa}

- [ ] Developer program access and certification requirements obtained from each platform holder {aa}
- [ ] Certification test plan run and results recorded {aa}
- [ ] Submission dates booked with buffer for resubmission {aa}

## After launch

- [ ] A channel for players to report bugs, and someone watching it {indie}
- [ ] Patch plan: who builds, how saves stay compatible, how to roll back {indie}

## Artifacts

| Target | Build path | Size | Checked on |
|---|---|---|---|
