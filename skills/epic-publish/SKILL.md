---
name: epic-publish
description: >
  Publishes or updates a PC game on the Epic Games Store through the Epic Developer Portal:
  organisation and payout setup, the per-title fee, store page, free IARC age rating,
  achievements and crossplay requirements, uploading builds with BuildPatchTool (artifacts and
  binaries), test keys, review and release. Use for "publish on Epic", "Epic Games Store",
  "BuildPatchTool", "Developer Portal" or an Epic rejection. Not for Steam (use steam-publish),
  Epic Online Services code in the game, or the page art (use store-listing).
---

# Epic Games Store publish

Take a finished PC build to a live Epic Games Store page, then keep updating it. The agent
prepares the build folder, the page text and art, the rating answers and the exact upload
command; the person owns the Epic account, pays the fee, accepts the agreement and clicks
through the Developer Portal. The outcome is the game released and a filled
`docs/stores/epic.md` log of IDs, answers and dates.

## When to use

- First Epic release, a new build, a store page update, or adding Epic next to Steam.
- "Epic Developer Portal", "BuildPatchTool", "artifact", "binary", "Epic achievements",
  "crossplay requirement", a rejection or review note from Epic.

**Not this skill:** Steam (`steam-publish`) and itch.io (`itch-publish`); the build itself
(`build-and-ship`); listing text and art (`store-listing`); Epic Online Services in game code
(achievements, friends, crossplay): read Epic's EOS SDK documentation and the engine's plugin.

## Inputs

- `game.yaml`: name, `targets` (windows, macos), version, whether it is multiplayer.
- The release build folders and manifests from `build-and-ship`.
- `store/listing.json` (add an `epic` block), `docs/assets.csv` AI rows, the rating and privacy
  answers from `release-checklist`.
- Whether the game has achievements on other PC stores (then Epic needs them too).
- `.forjia/decisions.json`. Decide technical matters yourself: one artifact per platform, the
  BuildVersion string equal to the game version plus platform.

## Decision points

Ask each as a decision card (`decision-cards`): the options below, recommended first, and always a
free "Other" option.

In a one-shot run (`collaboration.mode: oneshot` or `phased`) ask none of these: take the option the
brief or the pillars imply, else the recommended one, and record it with `"auto": true`.
Any step that waits on the person (a confirmation, a listen or play test, a second
reviewer) is done by a fresh reviewer agent or a bot run instead (autonomy contract in
`game-orchestrator`). The account, fee, agreement, payout details and every portal click stay
the person's: prepare them as the plan's `store-page` task and never wait on them.

| Question | Options (recommended first) | Ask when |
|---|---|---|
| Release on Epic at the same time as other stores? | Same day as Steam (recommended: one launch, one marketing push) / Epic later as a second launch / Epic only, with Epic First Run (six months of full revenue for timed exclusivity) | *Always*, at step 1 |
| The game is multiplayer: how does crossplay work? | Epic Online Services, free (recommended: Epic's own crossplay layer) / the crossplay you already have / a third-party service | *Always*, at step 3 for multiplayer games |
| Add Epic achievements? | Yes, the same list as other PC stores (recommended; required when other stores have them) / none, if no other store has achievements | At step 3 |

## Workflow

1. **Account (the person).** Create an organisation in the Epic Developer Portal
   (dev.epicgames.com/portal), accept the distribution agreement, complete payout and tax
   details, and pay the per-title submission fee. Ask the release-timing card. Record the
   Organization ID and Product ID in the log.
2. **Store page.** Fill the page from `store/listing.json`: open the portal's current asset
   page and record its sizes in the listing's `epic` block before making art (`store-listing`).
   Description, tags, system requirements from the reference hardware, supported languages,
   and the age rating through the portal's IARC questionnaire (free). Every feature and screen
   on the page must exist in the build.
3. **Requirements.** Multiplayer: crossplay across PC stores (ask the card). Achievements on other
   PC stores: implement Epic achievements through Epic Online Services (ask the card). Record
   both in the log.
4. **Artifacts.** In the portal, each product has artifacts (one per platform build line, for
   example Windows and Mac) and each upload is a binary of an artifact. Note each Artifact ID.
   Create BuildPatchTool credentials in the portal and note the Client ID; the secret goes into an
   environment variable, never the command line or the repository.
5. **Upload** with BuildPatchTool from the command template the portal shows, completed like
   the pattern in [BuildPatchTool upload](references/buildpatchtool-upload.md). BuildPatchTool
   uploads only the changed parts after the first binary. Save the console output to the log.
6. **Test.** In the portal, set the new binary as the one served to testers, generate test keys
   (Access Keys), redeem one in the Epic Games Launcher, install, and run the `verify` smoke test
   from the launcher install on every listed OS.
7. **Submit.** Submit the store page and the binary for review in the portal. Answer reviewer
   notes; fix and resubmit with the change.
8. **Release.** After approval, the person sets the release date or releases it; the binary
   becomes live for players. Updates: upload a new binary, test with keys, then make it live.

## Defaults

| Item | Default | Source |
|---|---|---|
| Fee | USD 100 per title submitted for a store page | Game Developer, Epic self-publishing launch |
| Revenue share | 88 % to the developer; 100 % of the first USD 1 million of net revenue per product per year through Epic payments (from 1 Jun 2025, resets each 1 Jan) | Epic Games Store, revenue share update |
| Epic First Run | opt-in timed exclusivity: 100 % revenue share for six months | Epic Games Store, revenue share update |
| Age rating | IARC through the Developer Portal, at no cost; existing official ratings must be shown | Epic, self-publishing tools |
| Achievements | required when the game has achievements on other PC stores (games onboarded after 9 Mar 2023) | Epic, self-publishing tools |
| Crossplay | multiplayer games must play across all PC stores; Epic Online Services offers it free | Epic, self-publishing tools |
| Build version | `<game version>-<platform>`, for example `1.0.0-win64`; unique per binary | common practice |

## Depth by scope

| Scope | What changes |
|---|---|
| jam | Not used; itch.io fits jams. |
| indie | The full workflow once; same build as Steam; one artifact per OS. |
| aa | CI uploads with BuildPatchTool on release candidates; EOS achievements and overlay; sale and free-game programme planning with Epic contacts. |
| aaa | Pre-purchase, editions and DLC products; regional pricing; certification-style internal test passes before each binary goes live. |

## Review gate

| Check | Command or artifact | Pass |
|---|---|---|
| Build is the tested one | `build-and-ship` manifest of the uploaded folder against the tested folder | identical hashes |
| Upload succeeded | BuildPatchTool console output saved in the log | ends with success and no error lines; the binary is listed in the portal |
| Runs from the launcher | test key install, then `verify` smoke test on each listed OS | main menu reached, no crash |
| Requirements met | log entries for rating, achievements and crossplay | each answered with evidence |
| Page matches the build | page preview captured beside `store/listing.json` | no feature or screenshot the build lacks |

## Gotchas

- **BuildPatchTool closes at once when double-clicked** → it is a command-line tool → run it from
  a terminal with arguments.
- **"Check you have specified ClientId, and either ClientSecret or ClientSecretEnvVar"** → missing
  credentials → create BuildPatchTool credentials in the portal; pass the secret by environment
  variable.
- **Required argument errors (CloudDir, BuildRoot, AppLaunch)** → an empty value → every argument
  in the template needs a value; CloudDir is a local cache folder.
- **"Specified BuildRoot directory does not exist"** → relative path from another folder → pass
  an absolute path to the build folder.
- **Game does not start from the launcher** → AppLaunch is not relative to BuildRoot, or points
  inside a Mac `.app` wrongly → AppLaunch is the executable's path inside the build folder.
- **Review rejects for missing achievements** → the game has them on Steam → add Epic achievements.
- **Secret committed** → anyone can upload builds → rotate the credentials in the portal.

## Explain to the user

"I prepared the Epic store page, the age-rating answers, and the exact command that uploads the
game. Epic needs you for the account, the fee per game and the agreement. I'll upload the build,
you or a tester install it with a test key to check it starts, and then Epic reviews it before
you choose the release date."

## Resources

- [BuildPatchTool upload](references/buildpatchtool-upload.md): read at steps 4 to 6. The
  upload pattern with every argument, a CI wrapper, test keys and the log template.

## Related skills

- `steam-publish`, `gog-publish`, `itch-publish`: the same build on other PC stores.
- `build-and-ship`: the Windows and Mac builds, signing and manifests.
- `store-listing`: page text and art; `release-checklist`: stores, price, ratings.
- `decision-cards`: how every question here is asked.

## Sources

- Epic Games Store, self-publishing tools (ratings, achievements, crossplay, 88 %): https://store.epicgames.com/news/epic-games-store-launches-self-publishing-tools-for-game-developers-and-publishers
- Epic Games Store, revenue share update (first USD 1 million, Epic First Run): https://store.epicgames.com/news/epic-games-store-updates-revenue-share-keep-100-of-the-first-1m-per-product-per-year
- Game Developer, Epic Games Store self-publishing (USD 100 fee): https://gamedeveloper.com/business/epic-games-store-now-lets-developers-publish-their-own-games
- Epic Developer Portal and BuildPatchTool documentation: https://dev.epicgames.com/docs/epic-games-store
- Epic forums, BuildPatchTool arguments and errors: https://forums.unrealengine.com/t/buildpatchtool-cant-get-uploadbinary-or-listbinaries-working/1884089
- Last verified: 2026-12-19. Epic's portal documentation needs a sign-in; prefer the template the portal shows.
