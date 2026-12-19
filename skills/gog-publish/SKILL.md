---
name: gog-publish
description: >
  Takes a PC game onto GOG: the curated submission, what GOG asks for once accepted (store
  assets, descriptions, DRM-free release candidates for Windows, macOS and Linux), optional GOG
  GALAXY SDK features, building and uploading with Build Creator or Pipeline Builder, staging
  branches, testing in the GOG GALAXY client and the hand-off to the GOG product manager. Use
  for "publish on GOG", "submit to GOG", "Pipeline Builder" or "GOG Galaxy build". Not for
  Steam or Epic (use steam-publish or epic-publish) or the page art (use store-listing).
---

# GOG publish

GOG is curated: a game is submitted, GOG decides, and an accepted game gets a product manager
at GOG who drives the launch with the developer. This skill prepares a strong submission, then,
once accepted, everything GOG's checklist asks for and the builds. The person owns the
submission, the contract and every portal click. The outcome is a submitted game, and after
acceptance a released one, with a filled `docs/stores/gog.md` log.

## When to use

- The person wants the game on GOG, or GOG accepted it and the launch work starts.
- "GOG Developer Portal", "Build Creator", "Pipeline Builder", "GOG GALAXY SDK", "offline
  installer", a build branch question.

**Not this skill:** other PC stores (`steam-publish`, `epic-publish`, `itch-publish`); the builds
themselves (`build-and-ship`); page text and art (`store-listing`); GOG GALAXY SDK code in the
game (read GOG's SDK documentation).

## Inputs

- `game.yaml`: name, `targets`, version, scope; the game sheet's pitch.
- Release builds and manifests from `build-and-ship`; `store/listing.json` (add a `gog` block).
- A playable build or demo and a trailer for the submission; any press or awards.
- `.forjia/decisions.json`. Decide technical matters yourself: Pipeline Builder for repeat
  uploads, Build Creator for the first one if the person prefers a window.

## Decision points

Ask each as a decision card (`decision-cards`): the options below, recommended first, and always a
free "Other" option.

In a one-shot run (`collaboration.mode: oneshot` or `phased`) ask none of these: take the option the
brief or the pillars imply, else the recommended one, and record it with `"auto": true`.
Any step that waits on the person (a confirmation, a listen or play test, a second
reviewer) is done by a fresh reviewer agent or a bot run instead (autonomy contract in
`game-orchestrator`). The submission, the contract and every portal click stay the person's:
prepare them as the plan's `store-page` task and never wait on GOG's answer.

| Question | Options (recommended first) | Ask when |
|---|---|---|
| When do we submit to GOG? | With a polished demo or near-final build (recommended: curation judges what it sees) / now, with a vertical slice / after launch on other stores, with reviews to show | *Always*, at step 1 |
| Which systems ship on GOG? | Every system the game already builds for (recommended) / Windows only / Windows and Linux | At step 3 |
| Add GOG GALAXY features? | Achievements and cloud saves to match other stores (recommended if other stores have them) / none: a plain DRM-free build | At step 4 |

## Workflow

1. **Submit (the person).** Ask the timing card. Prepare the submission pack in the log: one-line
   pitch, genre, platforms, release window, price idea, trailer link, build or demo access,
   other stores and their results. The person submits at gog.com/submit-your-game and waits for
   GOG's answer; plan other stores without depending on it.
2. **Accepted: set up.** The person signs the contract and gets Developer Portal access and a
   product manager. Record their contact and the agreed dates in the log.
3. **Essentials checklist** (GOG's list, sent through the Assets Manager): editions, DLC and
   bundle titles; developer and publisher names; release date and time; key art and logo at
   1920 × 1080 or more with a layered `.psd`; store description (GOG asks for English, German,
   French, Chinese, Polish and Russian); system requirements; supported languages;
   screenshots; trailer with the GOG logo on the end slate; genres and tags; ratings other than
   IARC; price list and launch discount. Ask the platforms card. Make art with GOG's templates
   (`store-listing`, `localization`).
4. **Release candidate.** A DRM-free build for each platform: no launcher, account or online
   check needed to play single-player. Ask the GALAXY card. Achievements: write a guide to the
   easiest unlocks and add a save file for any achievement not reachable in the first 15 to 20
   minutes. Cloud saves: give the exact save path; saves in their own subfolder, no registry
   entries, quota up to 200 MB.
5. **Build and upload** with Build Creator (window) or Pipeline Builder (command line), steps in
   [GOG builds](references/gog-builds.md). Upload to Staging or another pre-release branch;
   public branches are set live from the portal's Builds & Branches page, not from the tools.
6. **Test** by installing the branch with the GOG GALAXY client on a clean machine; run the
   `verify` smoke test on each platform and check every GALAXY feature.
7. **Hand over** to the product manager: version name and branch, 3 to 5 days before launch at
   the latest. They publish it; never unpublish or delete earlier builds in the portal.
8. **After launch:** GOG logo and link on the game's website, updates through the same branch
   flow, problems through the Post-Release Handout contacts.

## Defaults

| Item | Default | Source |
|---|---|---|
| Submission | form at gog.com/submit-your-game; curated | GOG, via GamingOnLinux report |
| Build delivery | Build Creator or Pipeline Builder; pre-release branch first; builds at least 3 to 5 days before launch | GOG docs, build delivery |
| Branches | Master and public branches are not published from Build Creator; version names unique across branches (the same name may repeat across Windows, macOS, Linux) | GOG docs, Build Creator |
| Key art | 1920 × 1080 or larger, plus layered `.psd` | GOG docs, essentials checklist |
| Cloud saves | ≤ 200 MB, own subfolder, no loose files or registry | GOG docs, essentials checklist |
| Achievements | guide plus a save file for any not reachable in 15 to 20 minutes | GOG docs, essentials checklist |
| Revenue share and price | per contract with GOG | GOG contract |

## Depth by scope

| Scope | What changes |
|---|---|
| jam | Not used. |
| indie | Submission pack; on acceptance the full checklist; Build Creator or Pipeline Builder. |
| aa | Pipeline Builder in CI to a staging branch; GALAXY achievements, cloud saves, offline installers. |
| aaa | Editions, DLC, soundtrack and artbook goodies; launch marketing with GOG; release-day coordination with the product manager. |

## Review gate

| Check | Command or artifact | Pass |
|---|---|---|
| Submission pack complete | the log's submission section | every item filled, trailer and build links open |
| DRM-free build | `verify` smoke test with the network off, from the GALAXY install | single-player starts and saves offline |
| Uploaded = tested | `build-and-ship` manifest against the uploaded folder | identical hashes |
| Branch install works | GALAXY client install of the staging branch on a clean machine | main menu reached on every platform |
| Checklist delivered | GOG checklist copy in the log with dates | every non-optional item sent |

## Gotchas

- **Rejected submission** → a thin pitch or an early build → wait for a stronger build or launch
  results; GOG states no fixed resubmission rule, so ask the contact before resubmitting.
- **Game needs another launcher or account to start** → not DRM-free → remove the dependency or
  make it optional.
- **Cannot publish to the public branch from Build Creator** → by design → publish from the
  portal's Builds & Branches page.
- **"Version name already used"** → names are unique across branches → add a suffix.
- **Cloud saves refused** → saves mixed with settings or in the registry → a dedicated folder.
- **Late build** → launch slips → deliver 3 to 5 days early and tell the product manager.

## Explain to the user

"GOG chooses which games it sells, so first we send them a strong pitch with a trailer and a
playable build. If they say yes, you get a contact at GOG, and I'll prepare everything on their
checklist: the art, the descriptions, and a version of the game that runs without any online
check. I'll upload it to a test branch so you can install it before launch."

## Resources

- [GOG builds](references/gog-builds.md): read at steps 5 and 6. Build Creator and Pipeline
  Builder steps, branches, testing, the log template.

## Related skills

- `steam-publish`, `epic-publish`, `itch-publish`: the same build on other PC stores.
- `build-and-ship`: Windows, macOS and Linux builds and manifests.
- `store-listing`, `localization`: page text in GOG's six languages and art.
- `release-checklist`: stores, price and ratings.
- `decision-cards`: how every question here is asked.

## Sources

- GOG docs, release flow: https://docs.gog.com/release-flow/
- GOG docs, essentials checklist: https://docs.gog.com/basic-game-assets/
- GOG docs, build delivery: https://docs.gog.com/build-delivery/
- GOG docs, Build Creator: https://docs.gog.com/bc-build-game/
- GOG docs, Pipeline Builder commands: https://docs.gog.com/pb-commands-and-arguments/
- GamingOnLinux, GOG submission form (2023): https://www.gamingonlinux.com/2023/06/gog-made-it-simpler-publish-on-their-store-plus-their-pride-month-celebration
- Last verified: 2026-12-19.
