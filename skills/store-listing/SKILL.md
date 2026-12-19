---
name: store-listing
description: >
  Prepares the store page of a game for any store: name, short and long description, keywords,
  icon, capsules, feature graphic, screenshots and trailer, sized and worded for Google Play,
  the App Store, Steam, Epic and GOG, and checked against each store's published limits with
  one script. Use for "store page", "screenshots for the store", "write the description",
  "what images does the store need" or a rejected listing. Not for uploading builds (use the
  store's publish skill) or the launch checklist (use release-checklist).
---

# Store listing

Make one source of truth for everything a store page shows, then cut it to each store's rules.
The outcome is `store/listing.json` plus the images it names, captured from the release build,
with `scripts/check_listing.py` passing for every store the game ships on. The publish skills
(`steam-publish`, `itch-publish`, `google-play-publish`, `apple-publish`, `epic-publish`,
`gog-publish`) paste from it; none of them invents page text.

## When to use

- Before any store page is filled in, and before each update that changes the page.
- The person asks what images, sizes or text a store needs, or a store rejected the listing.
- Adding a store: copy an existing block and resize.

**Not this skill:** builds and uploads (`build-and-ship` and the store's publish skill), price and
release date (`release-checklist`), translating the page (`localization` does the strings; this
skill sizes them), trailer editing (`cinematics-and-camera` for capture, a video editor for cuts).

## Inputs

- `game.yaml`: name, `targets`, `scope`; the game sheet (pitch, pillars, genre) for the text.
- `.forjia/decisions.json`: the stores chosen in `release-checklist` and choices already taken.
- The release build, to capture real screenshots; `THIRD_PARTY_NOTICES.md` and the AI-content
  rows in `docs/assets.csv` for the disclosure forms.
- Decide the technical matters yourself: file formats (PNG without alpha for screenshots, PNG
  with alpha only for the Play icon), folder layout `store/<store>/`, capture resolution.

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
| What should the first screenshot show? | The core action mid-play (recommended: players decide in seconds) / the most striking place in the game / a character close-up | *Always*, at step 3 |
| How should the description sound? | Short and concrete: what you do, then why it is different (recommended) / story first, mood and setting / a list of features | At step 2 |
| Add a trailer? | A 30 to 60 second gameplay trailer (recommended: Play auto-plays only the first 30 seconds) / no trailer for now / a longer story trailer | At step 4 |
| Which languages does the page come in? | The game's launch languages (recommended) / English only for now / more languages than the game (players may expect a translated game) | At step 5 |

## Workflow

1. **Copy** [the listing template](assets/listing.json) to `store/listing.json`. Keep one block
   per store the game ships on (from `release-checklist`); delete the others.
2. **Write the text** once, in the order a player reads it: a one-line hook (the short
   description), then what the player does, then what makes it different, then features.
   Ask the tone card. Cut it per store to the limits in Defaults. Never use ranking or price
   words in a title ("#1", "best", "free"): Google Play forbids them and they read as spam.
3. **Capture screenshots** of the game as it ships: ask the first-screenshot card, then
   `forjia engine capture --scene SCENE --camera CAMERA --resolution WxH --out
   store/<store>/<name>.png` at each store's size (Defaults), with the release settings on and
   the project at the commit the release build came from. Phone stores: screenshots taken on a
   device running the release build are also fine. No debug overlays, no placeholder art, no
   UI the game does not have. Mobile: capture in the orientation the game
   plays in. Keep at least four that suit all ages (Steam asks for this).
4. **Make the art**: icon, capsules and feature graphic with the game's name readable at the
   smallest size the store shows. Hand painting or AI generation to `create-game-assets`
   (and `art-2d`); record AI-made images in `docs/assets.csv` for disclosure. Ask the trailer
   card; Play takes a YouTube link, the other stores take an uploaded video.
5. **Translate** if the language card says so: put the strings through `localization`, then
   re-run the check, since translations run longer.
6. **Check:** `python skills/store-listing/scripts/check_listing.py store/listing.json` and fix
   every problem. Epic, GOG and consoles are not checked by the script: open their portal's
   current asset page and record each size it asks for in the block's `notes`.
7. **Preview with the person**: lay out a contact sheet (one image grid) of the icon, capsules
   and first three screenshots, scaled to the size the store shows them. They approve
   it, or say what to change.
8. **Hand over** `store/listing.json` and the images to the store's publish skill.

## Defaults

| Item | Default | Source |
|---|---|---|
| Google Play text | title ≤ 30, short description ≤ 80, full description ≤ 4,000 characters | Play Console Help, store listing best practices |
| Google Play icon | 512 × 512 PNG, 32-bit with alpha, ≤ 1,024 KB | Play Console Help, preview assets |
| Google Play feature graphic | 1,024 × 500, JPEG or 24-bit PNG without alpha | Play Console Help, preview assets |
| Google Play screenshots | 2 to 8 per device type; each side 320 to 3,840 px (large screens 1,080 to 7,680, at least 4); long side ≤ 2.3 × short side; ≤ 8 MB each; games need 3 in 16:9 or 9:16 at 1920 × 1080 or more to be recommended | Play Console Help, preview assets |
| App Store text | name 2 to 30, subtitle ≤ 30, promotional text ≤ 170, description ≤ 4,000 characters; keywords ≤ 100 bytes | App Store Connect Help, app and platform version information |
| App Store screenshots | 1 to 10 per device size, JPEG or PNG without alpha; iPhone 1179 × 2556 or 1206 × 2622 required; 6.5" 1284 × 2778 or 1242 × 2688 and 6.9" 1320 × 2868 (or 1260 × 2736, 1290 × 2796) also accepted; iPad 13" 2064 × 2752 or 2048 × 2732 when the game runs on iPad; Mac 16:10 (1280 × 800 up to 2880 × 1800) | App Store Connect Help, screenshot specifications |
| Steam store art | header 920 × 430, small 462 × 174, main 1232 × 706, vertical 748 × 896; at least 5 screenshots, 16:9, 1920 × 1080 or larger. Library images (capsule, hero, logo) are a separate list on Steamworks' Library Assets page, also needed before release | Steamworks, graphical assets |
| Trailer length | 30 to 60 seconds, gameplay in the first 5 seconds | common practice |
| Screenshot order | core action, then variety (places, enemies, systems), then UI depth; no logo-only slides first | common practice |

## Depth by scope

| Scope | What changes |
|---|---|
| jam | itch.io page only: a cover image, three screenshots, two paragraphs. Script not needed. |
| indie | Every store in the plan; one language set; the script passes; one trailer. |
| aa | Translated pages for every launch language; seasonal art swaps planned; A/B tests where the store offers them (Play store listing experiments, App Store product page optimisation). |
| aaa | Per-region pages and ratings art; marketing owns copy; this skill checks sizes and limits only. |

## Review gate

| Check | Command | Pass |
|---|---|---|
| Limits and sizes | `python skills/store-listing/scripts/check_listing.py store/listing.json --json` | exit 0, `data.problems` empty |
| Captured from the shipping game | the capture commands, the commit of the release build | every screenshot path in the listing comes from a logged capture at that commit |
| Readable at store size | contact sheet from step 7 | the person (or a reviewer agent in a one-shot run) confirms the name reads on the smallest capsule |
| Disclosure ready | `docs/assets.csv` AI rows | every AI-made image or text on the page is listed |

## Gotchas

- **Play rejects the icon** → JPEG, or a PNG without alpha → export a 32-bit PNG at 512 × 512.
- **Play rejects screenshots** → transparent PNG or a ratio over 2:1 → flatten and crop.
- **App Store Connect refuses screenshots** → a size it does not list (a phone resolution from
  another device, or a resized image) → capture at an accepted size exactly; alpha also fails.
- **Steam page looks blurry** → capsules scaled up from small art → paint at the listed size.
- **Keywords over 100 on Apple** → the limit is bytes, not characters: accented letters count
  double → the script counts bytes.
- **Screenshots with debug text or editor gizmos** → review rejection and refunds → capture with
  release settings, or on a device running the release build.
- **Title stuffed with keywords** → Play policy rejection → the plain game name.
- **Mock-ups that are not in the game** → stores ask that images show the actual game → only
  real captures, with UI as it ships.

## Explain to the user

"I wrote the store text once and cut it to each store's limits, captured the screenshots from
the finished build, and made the icon and banners at the exact sizes each store asks for. A
script checked every limit, so the store won't bounce the page for a wrong size. Please look at
the preview sheet and tell me if the name and the first screenshot sell the game."

## Resources

- [listing template](assets/listing.json): copy at step 1; one block per store.
- `scripts/check_listing.py`: run at step 6; `--store play|apple|steam` (repeatable), `--json`;
  exit 0 pass, 1 problems, 2 bad input. `--help` lists every check.

## Related skills

- `release-checklist`: which stores, price, date; calls this skill before any store page.
- `steam-publish`, `itch-publish`, `google-play-publish`, `apple-publish`, `epic-publish`,
  `gog-publish`: fill the page from this listing and upload the build.
- `create-game-assets`, `art-2d`: painting or generating icons and capsules.
- `localization`: translated page text.
- `decision-cards`: how every question here is asked.

## Sources

- Google Play, preview assets: https://support.google.com/googleplay/android-developer/answer/9866151
- Google Play, store listing best practices: https://support.google.com/googleplay/android-developer/answer/13393723
- App Store Connect, screenshot specifications: https://developer.apple.com/help/app-store-connect/reference/app-information/screenshot-specifications
- App Store Connect, app information: https://developer.apple.com/help/app-store-connect/reference/app-information/app-information
- App Store Connect, platform version information: https://developer.apple.com/help/app-store-connect/reference/app-information/platform-version-information
- Steamworks, graphical assets: https://partner.steamgames.com/doc/store/assets/standard
- Steamworks, library assets: https://partner.steamgames.com/doc/store/assets/libraryassets
- Last verified: 2026-12-19. Stores change sizes; recheck the pages above before a launch.
