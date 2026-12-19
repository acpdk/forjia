---
name: apple-publish
description: >
  Publishes or updates a game on Apple's App Store for iPhone, iPad and Mac: Apple Developer
  Program, bundle ID, certificates and provisioning, the Xcode archive and upload, App Store
  Connect record, age rating, App Privacy, export compliance, TestFlight, App Review and phased
  release. Use for "publish on the App Store", "TestFlight", "App Store Connect", "provisioning
  profile", "missing compliance" or an App Review rejection. Not for the Xcode export from the
  engine (use build-and-ship) or the page art (use store-listing).
---

# Apple publish (App Store and TestFlight)

Take a release build to the App Store on iPhone, iPad or Mac, then keep updating it. The agent
prepares the Xcode project settings, the listing, every form's answers and the exact steps; the
person owns the Apple account, pays, signs agreements and presses the buttons in App Store
Connect. Building and uploading need a Mac with a current Xcode. The outcome is the game
approved and released, and a filled `docs/stores/app-store.md` log of IDs, answers and dates.

## When to use

- First iOS, iPadOS or Mac App Store release, a TestFlight beta, or an update.
- "App Store Connect", "TestFlight", "bundle ID", "signing certificate", "provisioning profile",
  "missing compliance", "privacy manifest", "age rating", a rejection from App Review.

**Not this skill:** the engine's Xcode export and the Mac notarised build sold outside the store
(`build-and-ship`), listing text and screenshots (`store-listing`), the launch checklist
(`release-checklist`), Apple Arcade (by invitation; Apple's own process).

## Inputs

- `game.yaml`: name, `targets` (ios, macos), version.
- The engine's Xcode project or archive from `build-and-ship` (Godot and Unity export an Xcode
  project; Unreal packages through a Mac).
- `store/listing.json`, `docs/assets.csv` (AI rows), the privacy and data answers from
  `release-checklist`.
- `.forjia/decisions.json`. Decide technical matters yourself: automatic signing in Xcode, the
  bundle ID format `com.<studio>.<game>`, build numbers that only go up.

## Decision points

Ask each as a decision card (`decision-cards`): the options below, recommended first, and always a
free "Other" option.

In a one-shot run (`collaboration.mode: oneshot` or `phased`) ask none of these: take the option the
brief or the pillars imply, else the recommended one, and record it with `"auto": true`.
Any step that waits on the person (a confirmation, a listen or play test, a second
reviewer) is done by a fresh reviewer agent or a bot run instead (autonomy contract in
`game-orchestrator`). Enrolment, payment, agreements, every App Store Connect click and the
Mac itself stay the person's: prepare them as the plan's `store-page` task and never wait on them.

| Question | Options (recommended first) | Ask when |
|---|---|---|
| Enrol as an individual or an organisation? | Individual (recommended for a solo developer: your name shows as the seller) / organisation (the company name shows; needs a D-U-N-S number) | *Always*, at step 1 if not enrolled |
| Which Apple devices? | iPhone and iPad (recommended for a touch game) / iPhone only / Mac too (needs sandboxing and Mac screenshots) | *Always*, at step 3 |
| How do players pay? | Free with optional in-app purchases (recommended for mobile) / paid up front / free | *Always*, at step 3 |
| Who tests before release? | TestFlight external testers by public link (recommended) / only your own team (internal, no beta review) / skip TestFlight | At step 6 |
| When does an approved version go live? | Released by you after approval (recommended: you pick the hour) / automatically on approval / on a set date | At step 8 |
| How fast does an update reach everyone? | Phased release over 7 days (recommended) / everyone at once | At step 9 |

## Workflow

1. **Enrol (the person).** Apple Developer Program, USD 99 a year; ask the enrolment card. For
   paid games or in-app purchases, the person accepts the Paid Apps agreement and fills banking
   and tax in App Store Connect (Business). EU: provide trader status (DSA), or the game is
   removed from the EU store.
2. **Bundle ID and signing.** Register the bundle ID (Certificates, Identifiers & Profiles). In
   Xcode use automatic signing with the team; it creates the Apple Distribution certificate and
   App Store profile. Capabilities in the ID must match the game (Game Center, In-App Purchase,
   iCloud). Never commit certificates, `.p12` files or API keys.
3. **App Store Connect record.** Ask the devices and price cards. Apps → New App: platforms,
   name, primary language, bundle ID, SKU. Then App Information: category Games and up to two
   subcategories, age rating questionnaire, content rights (third-party content), and App
   Privacy (data types the game and every SDK collect).
4. **Prepare the Xcode project.** Version (marketing) and build number raised; deployment target
   iOS 13 or later; the privacy manifest `PrivacyInfo.xcprivacy` lists each required-reason API
   the game and its SDKs use; `ITSAppUsesNonExemptEncryption` set in `Info.plist` after
   answering export compliance once ([App Store Connect steps](references/app-store-connect-steps.md)).
   Mac App Store: App Sandbox entitlement on.
5. **Archive and upload** on the Mac with Xcode 26 or later: Product → Archive, then Organizer →
   Distribute App → App Store Connect → Upload. Validate first in the same window. CI: fastlane
   `pilot` with an App Store Connect API key stored as a secret. The build appears after
   processing, usually minutes.
6. **TestFlight.** Ask the testers card. Internal testers (up to 100 team members) get it at once;
   external testers (up to 10,000, by e-mail or public link) need beta review of the first build.
   Install on a real device, run the `verify` smoke test, collect feedback. Builds expire after
   90 days.
7. **Version page.** Paste from `store/listing.json` after `check_listing.py --store apple`
   passes: screenshots per device size, promotional text, description, keywords, support URL,
   marketing URL, copyright, What's New. Pick the build. App Review information: contact, notes
   for the reviewer (how to reach every feature), and a demo account if anything needs a login.
8. **Submit for review.** Ask the release card. Answer review messages in App Store Connect;
   fix and resubmit with the reply ([steps](references/app-store-connect-steps.md), rejections).
9. **Updates.** Raise the build number, upload, TestFlight, new version page with What's New,
   submit. Ask the phased-release card; pause it if crash reports rise (Xcode Organizer →
   Crashes).

## Defaults

| Item | Default | Source |
|---|---|---|
| Membership | USD 99 per year; fee waivers exist for some non-profits, schools and governments | Apple Developer, choosing a membership |
| Build tools | Xcode 26 or later with the iOS 26 SDK for uploads from 28 Apr 2026; minimum deployment target iOS 13 from 9 Sep 2026 | Apple, upcoming requirements |
| Age rating | 4+, 9+, 13+, 16+, 18+; updated questionnaire (in-app controls, capabilities, medical topics, violent themes) answered for every app | Apple, updated age ratings |
| Privacy | App Privacy answers in App Store Connect; privacy manifest with reasons for required-reason APIs, including SDKs | Apple, upcoming requirements |
| TestFlight | Internal ≤ 100, external ≤ 10,000; builds usable for 90 days; first external build gets beta review | App Store Connect Help, TestFlight overview |
| Phased release | 7 days, automatic increments; pausable | App Store Connect Help, release in phases |
| Text and screenshots | limits and sizes in `store-listing` | App Store Connect Help |
| Build number | integer that only rises, separate from the marketing version | common practice |

## Depth by scope

| Scope | What changes |
|---|---|
| jam | Usually skip; TestFlight internal only if a phone build is needed. |
| indie | The full workflow once; TestFlight public link; phased release on updates. |
| aa | CI uploads to TestFlight on every release candidate; Game Center achievements and leaderboards if the design wants them; product page optimisation tests. |
| aaa | Per-region pricing and availability, pre-orders, in-app events, custom product pages; legal reviews every form. |

## Review gate

| Check | Command or artifact | Pass |
|---|---|---|
| Upload accepted | Organizer upload log or `fastlane pilot` output saved in the log | build shows *Ready to Submit* or in TestFlight |
| Listing fits | `check_listing.py store/listing.json --store apple --json` | exit 0 |
| Runs on device | TestFlight install, then `verify` smoke test log | main menu reached, no crash |
| Forms complete | App Information and App Privacy pages captured into the log | no field marked missing |
| Review passed | App Review status captured into the log | *Pending Developer Release* or *Ready for Distribution* |

## Gotchas

- **"No signing certificate" or profile mismatch** → wrong team or bundle ID in the exported
  project → set the team and automatic signing in Xcode; the bundle ID must equal the record's.
- **Upload refused: SDK too old** → Xcode older than the current minimum → update Xcode on the Mac.
- **"Missing Compliance" on every build** → export compliance unanswered → answer once and set
  `ITSAppUsesNonExemptEncryption` in `Info.plist`.
- **ITMS-91053 missing API declaration** → an SDK uses a required-reason API not in the privacy
  manifest → update the SDK or add the reason.
- **Rejected 2.1, crash or incomplete** → reviewer hit a crash or placeholder → test the exact
  uploaded build through TestFlight; no "coming soon" screens.
- **Rejected 3.1.1** → unlocking content with anything but in-app purchase → use StoreKit for
  digital goods.
- **Rejected 4.8 or 5.1.1(v)** → third-party login without an equivalent privacy-focused login
  option (such as Sign in with Apple), or accounts without in-app deletion → add both or drop
  accounts.
- **Rejected 2.3, metadata** → screenshots or text promise what the game lacks → show only the
  real game (`store-listing`).
- **Mac build rejected** → no App Sandbox → enable it and test saves in the sandbox container.
- **Removed from the EU store** → trader status missing → the person completes it in Business.

## Explain to the user

"I prepared the Xcode project, the store page and every answer App Store Connect asks for, and
checked the screenshots against Apple's exact sizes. Apple needs you for the account, the yearly
fee, the agreements, and the Mac that builds and uploads the game. Testers try it through
TestFlight first; then Apple reviews it, usually within a few days, and you choose when it goes
live."

## Resources

- [App Store Connect steps](references/app-store-connect-steps.md): read at steps 3, 4 and 8.
  Record and forms in order, export compliance, privacy manifest, App Review notes template,
  answering a rejection, fastlane CI.

## Related skills

- `build-and-ship`: Xcode project export, Mac notarisation for sales outside the store.
- `store-listing`: text, icon and screenshots at Apple's sizes.
- `release-checklist`: stores, price, privacy and rating answers.
- `google-play-publish`: the same game on Android.
- `decision-cards`: how every question here is asked.

## Sources

- Upcoming requirements (SDK, minimum iOS, age ratings, privacy manifest, DSA): https://developer.apple.com/news/upcoming-requirements/
- Updated age ratings: https://developer.apple.com/news/?id=ks775ehf
- Choosing a membership: https://developer.apple.com/support/compare-memberships
- TestFlight overview: https://developer.apple.com/help/app-store-connect/test-a-beta-version/testflight-overview
- App information reference: https://developer.apple.com/help/app-store-connect/reference/app-information/app-information
- App Review Guidelines: https://developer.apple.com/app-store/review/guidelines/
- Complying with encryption export regulations: https://developer.apple.com/documentation/security/complying-with-encryption-export-regulations
- Privacy manifest files: https://developer.apple.com/documentation/bundleresources/privacy-manifest-files
- Release a version update in phases: https://developer.apple.com/help/app-store-connect/update-your-app/release-a-version-update-in-phases
- fastlane pilot: https://docs.fastlane.tools/actions/pilot/
- Last verified: 2026-12-19. Apple changes the minimum Xcode every spring; recheck before quoting.
