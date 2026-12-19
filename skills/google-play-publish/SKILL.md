---
name: google-play-publish
description: >
  Publishes or updates a game on Google Play: developer account and identity checks, the app
  bundle (AAB) and Play App Signing, target API level, the App content forms (content rating,
  data safety, ads, target audience), store listing, testing tracks, the 12-tester closed test
  for new personal accounts, production access, staged rollout and CI uploads. Use for "publish
  on Google Play", "Play Console", "upload the AAB", "closed testing" or a Play rejection. Not
  for making the Android build (use build-and-ship) or the store page art (use store-listing).
---

# Google Play publish

Take a release Android build to a live Google Play page, then keep updating it. The agent
prepares the bundle, the listing, the answers for every form and the exact steps; the person
owns the account, pays, verifies identity and clicks the buttons in Play Console. The outcome is
the game live on the chosen track, a version code that increases on every upload, and a filled
`docs/stores/google-play.md` log of IDs, answers and dates.

## When to use

- First Android release, a new track (internal, closed, open, production), or an update.
- "Play Console", "AAB", "upload key", "closed test", "apply for production", "data safety",
  "content rating", "staged rollout", a rejection or policy e-mail from Google Play.

**Not this skill:** exporting the Android build and keystore setup (`build-and-ship`,
`godot-export`, `unity-build-pipeline`), the listing text and images (`store-listing`), the
launch checklist (`release-checklist`), other Android stores (follow their own documentation).

## Inputs

- `game.yaml`: name, `targets` (must include android), `scope`, version.
- The release `.aab` from `build-and-ship`, its manifest, and the package name (application
  ID): it can never change after the first upload, so confirm it before step 3.
- `store/listing.json` (`store-listing`), `THIRD_PARTY_NOTICES.md`, `docs/assets.csv` (AI rows),
  the privacy answers from `release-checklist`.
- `.forjia/decisions.json`. Decide technical matters yourself: Play App Signing on (Google keeps
  the app signing key, you keep the upload key), Android App Bundle, track names.

## Decision points

Ask each as a decision card (`decision-cards`): the options below, recommended first, and always a
free "Other" option.

In a one-shot run (`collaboration.mode: oneshot` or `phased`) ask none of these: take the option the
brief or the pillars imply, else the recommended one, and record it with `"auto": true`.
Any step that waits on the person (a confirmation, a listen or play test, a second
reviewer) is done by a fresh reviewer agent or a bot run instead (autonomy contract in
`game-orchestrator`). Account creation, payment, identity checks and every Play Console click
stay the person's: prepare them as the plan's `store-page` task and never wait on them.

| Question | Options (recommended first) | Ask when |
|---|---|---|
| Which account type do you open? | Personal (recommended for a solo developer: no company papers, but a 12-tester closed test first) / organisation (needs a D-U-N-S number, which can take weeks; no tester rule) | *Always*, at step 1 if there is no account |
| Free or paid? | Free, with or without in-app purchases (recommended: a free game can never become paid later) / paid up front (needs a payments profile; can be made free later) | *Always*, at step 3 |
| Does the game show ads? | No ads (recommended: simpler forms and a cleaner game) / ads, declared in App content | At step 4 |
| Who is the game for? | 13 and over (recommended unless it is made for children) / includes children under 13 (Families policy applies: stricter ads and data rules) | *Always*, at step 4 |
| Where do the 12 testers come from? | Friends, family and a community channel (recommended: real feedback) / a playtest group you already run / a paid tester service (allowed, but feedback is thin) | At step 6 for a new personal account |
| How fast does the update reach everyone? | Staged rollout, 10 % then 50 % then 100 % (recommended) / everyone at once | At step 8 |

## Workflow

1. **Account (the person).** Play Console sign-up, one-time USD 25 fee, identity check with a
   government ID and card in the legal name; personal accounts also verify an Android device in
   the Play Console app. Ask the account-type card. Record the developer name in the log.
2. **Check the bundle.** `bundletool dump manifest --bundle builds/android/game.aab --xpath
   /manifest/@package`, then the same with `/manifest/@android:versionCode` and
   `/manifest/uses-sdk/@android:targetSdkVersion`. The target must meet the current level
   (Defaults); the version code must be higher than any earlier upload. The bundle must be
   signed with the upload key (`build-and-ship`, Signing), never the debug key.
3. **Create the app** in Play Console: name, default language, *Game*, free or paid (ask the
   card). Accept the declarations. Paid: the person sets up a payments profile first.
4. **App content** (Policy → App content). Prepare every answer in the log, then the person
   pastes them: privacy policy URL, app access (give a test login if any part needs one), ads,
   content rating (IARC questionnaire, answered from the game's real content), target audience
   (ask the card), data safety (from the player-data card in `release-checklist`; include every
   SDK's collection: ads, analytics, crash reports), and any other form the console lists.
5. **Store listing** from `store/listing.json`: run `check_listing.py --store play` first, then
   the person pastes text and uploads images. Set the category (Game → genre) and contact e-mail.
6. **Test.** Upload the AAB to **Internal testing** (up to 100 testers, live within minutes),
   install it from Play on a real device, and run the `verify` smoke test. New personal account:
   create a **Closed testing** track, ask the testers card, get at least 12 testers opted in for
   14 days in a row, collect their feedback, then **Apply for production** from the Dashboard
   with the answers prepared in the log (Defaults; [Play Console steps](references/play-console-steps.md)).
7. **Production release.** Create the release on **Production**, add release notes per language,
   choose countries, review the pre-launch report (crashes and accessibility warnings on Google's
   test devices), and send for review.
8. **Roll out.** Ask the rollout card. Watch Android vitals (crash and ANR rates) for 24 hours
   at each stage before increasing; halt the rollout if they jump.
9. **Updates.** Raise the version code, rebuild, upload to internal, test, promote to production.
   For CI, use the Play Developer API through fastlane `supply` with a service account key stored
   as a CI secret ([Play Console steps](references/play-console-steps.md), CI).

## Defaults

| Item | Default | Source |
|---|---|---|
| Registration | USD 25 once; personal or organisation; ID and card in the legal name; personal accounts verify an Android device | Play Console Help, register a developer account |
| Testing rule | Personal accounts created after 13 Nov 2023: closed test with ≥ 12 testers opted in for 14 consecutive days before production; review of the application usually within 7 days | Play Console Help, app testing requirements |
| Target API | New apps and updates from 31 Aug 2026: Android 16 (API 36) or higher; extension possible to 1 Nov 2026 | Android Developers, target API level requirements |
| Testing tracks | Internal ≤ 100 testers; closed up to 2,000 per e-mail list or a Google Group; open unlimited or ≥ 1,000 | Play Console Help, set up a test |
| Free to paid | A game offered free can never become paid; a new package is needed | Play Console Help, set the price |
| Bundle size | Base module ≤ 500 MB compressed download (`build-and-ship`) | Android App Bundle FAQ |
| Signing | Play App Signing with a separate upload key; keystore and passwords out of version control | Play Console Help, app signing |
| Rollout | 10 % → 50 % → 100 %, 24 hours apart, watching vitals | common practice |

## Depth by scope

| Scope | What changes |
|---|---|
| jam | Usually skip Play; if needed, internal testing only, shared by link. |
| indie | The full workflow once; staged rollout on updates; fastlane optional. |
| aa | CI uploads to internal on every release candidate; store listing experiments; Play Games Services if the design needs achievements or cloud saves. |
| aaa | Per-country releases and pricing, device catalogue exclusions, pre-registration, a live-ops calendar; legal reviews every form. |

## Review gate

| Check | Command or artifact | Pass |
|---|---|---|
| Bundle is releasable | `bundletool dump manifest` output saved in the log | package as recorded, version code higher than the last, target API meets the current level |
| Listing fits | `check_listing.py store/listing.json --store play --json` | exit 0 |
| Installs from Play | internal-track install on a real device, then `verify` smoke test log | game reaches the main menu, no crash |
| Pre-launch report | Play Console pre-launch report, exported or captured into the log | no crashes; warnings triaged |
| Forms complete | App content page captured into the log | every item shows as complete |
| Tester rule (new personal accounts) | closed-track tester count and dates in the log | ≥ 12 testers, 14 consecutive days, before applying |

## Gotchas

- **"Your app must target API level 36"** → an engine preset pinned an older target → raise the
  target in the engine's Android settings and rebuild (`build-and-ship`).
- **"Version code has already been used"** → the code did not increase → bump it in the export
  preset; it is an integer, separate from the version name.
- **"You uploaded an APK or bundle signed in debug mode"** → wrong keystore → sign with the
  upload key.
- **Lost upload key** → with Play App Signing it can be reset through Play Console support; without
  it the app can never be updated → keep Play App Signing on and back up the keystore.
- **Tester clock restarted** → a tester left and rejoined, or fewer than 12 stayed opted in →
  invite more than 12 (common practice: 15 to 20) and remind them not to leave.
- **Production application refused** → thin answers about the closed test → record real feedback
  and the changes made from it in the log, and answer from it.
- **Data safety mismatch warning** → an SDK collects data the form does not mention → list every
  SDK and its collection from its own documentation.
- **Free game cannot be made paid** → policy → decide price before the first production release.
- **App name shows as a placeholder for testers** → first upload → normal for up to 48 hours
  (Play Console Help, set up a test).

## Explain to the user

"I prepared everything Google Play asks for: the signed game file, the store page, and the
answers for the age rating and privacy forms. Google needs you for the parts tied to your
identity: opening the developer account, confirming who you are, and pressing publish. If your
account is new and personal, Google first asks for a two-week test with at least 12 people, and
I'll guide you through finding them and applying for production."

## Resources

- [Play Console steps](references/play-console-steps.md): read at steps 4, 6 and 9. Every
  screen in order with what to paste, the production-access answers template, and the fastlane
  CI setup.

## Related skills

- `build-and-ship`: the AAB, upload key and size check; `godot-export`, `unity-build-pipeline`,
  `unreal-packaging` for engine settings.
- `store-listing`: text, icon, feature graphic and screenshots.
- `release-checklist`: stores, price, privacy and rating answers; `localization` for listing text.
- `apple-publish`: the same game on iPhone and iPad.
- `decision-cards`: how every question here is asked.

## Sources

- Register a developer account: https://support.google.com/googleplay/android-developer/answer/6112435
- App testing requirements for new personal accounts: https://support.google.com/googleplay/android-developer/answer/14151465
- Target API level requirements: https://developer.android.com/google/play/requirements/target-sdk
- Set up an open, closed or internal test: https://support.google.com/googleplay/android-developer/answer/9845334
- Set the price of your app (free cannot become paid): https://support.google.com/googleplay/android-developer/answer/6334373
- Android developer verification FAQ (D-U-N-S for organisations, registration of apps): https://developer.android.com/developer-verification/guides/faq
- Android App Bundle FAQ: https://developer.android.com/guide/app-bundle/faq
- bundletool: https://developer.android.com/tools/bundletool
- fastlane supply: https://docs.fastlane.tools/actions/supply/
- Last verified: 2026-12-19. Google changes these rules every year; recheck before quoting dates.
