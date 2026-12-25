# App Store Connect steps

Contents: The log · Record and forms in order · Export compliance · Privacy manifest · Notes
for App Review · Answering a rejection · CI with fastlane

App Store Connect renames sections now and then. Name each screen by its title, and if it moved,
use the help site's search rather than guessing.

## The log

Keep `docs/stores/app-store.md` in the game project. No passwords, certificates or API keys.

```markdown
# App Store: Your Game
- Team: individual | organisation; enrolled YYYY-MM-DD; renews YYYY-MM-DD
- Bundle ID: com.example.yourgame   SKU: your-game-001   Apple ID (app): 
- Devices: iPhone, iPad, Mac; price:
## Builds
| Date | Version | Build | Xcode | TestFlight group | Review result | Notes |
## Form answers
(age rating, App Privacy, export compliance, content rights: the exact answers)
```

## Record and forms in order

1. **Agreements, Tax and Banking** (Business): Free Apps agreement is automatic; the Paid Apps
   agreement, bank and tax forms are needed for any price or in-app purchase.
2. **Certificates, Identifiers & Profiles** (developer site): register the explicit bundle ID
   and tick the capabilities the game uses.
3. **Apps → New App**: platforms, name (2 to 30 characters, must be unique on the store),
   primary language, bundle ID, SKU (internal), user access.
4. **App Information**: subtitle, category *Games* with up to two subcategories, content rights,
   age rating (the questionnaire; answer from the real content, including user chat and any
   AI-generated content shown at run time), license agreement (Apple's standard one is fine).
5. **App Privacy**: privacy policy URL, required for every app and also linked inside the game
   (`privacy-policy`); for each data type the game or an SDK collects: used for
   tracking or not, linked to the player or not, purpose. A game with no network code and no
   SDKs answers "no data collected".
6. **Pricing and Availability**: price, countries, pre-orders if wanted.
7. **In-App Purchases** (if any): create products, each with a review screenshot, and attach them
   to the version on first submission.
8. **Version page**: screenshots, text, build, App Review information, release option.

## Export compliance

Each upload asks whether the app uses encryption. A game that only uses encryption built into
the operating system (HTTPS through the system networking) usually qualifies for an exemption;
one that ships its own cryptography may need documentation. Answer once in App Store Connect from
Apple's page on encryption export regulations, then set the key in `Info.plist` so later builds
skip the question:

```xml
<key>ITSAppUsesNonExemptEncryption</key>
<false/>
```

Use `false` only when the answers said the app is exempt. This is a legal statement; the
person confirms it.

## Privacy manifest

`PrivacyInfo.xcprivacy` in the app bundle declares data collected and the reason for each
required-reason API (for example file timestamps, system boot time, disk space,
`UserDefaults`). Engines and SDKs ship their own manifests; update them to versions that do.
An upload that uses a listed API without a reason gets an ITMS-91053 e-mail and, since May 2024,
is refused.

## Notes for App Review

Paste into App Review Information → Notes:

```text
Your Game is a single-player puzzle game. No account is needed.
To reach every feature: start a New Game; the tutorial takes about 2 minutes.
Settings (gear icon) holds audio, controls and accessibility options.
In-app purchase "Tide Pack" unlocks chapters 4-6; it appears after chapter 3, or from Shop.
The game works offline. It collects no personal data.
```

Add a demo account and steps whenever any part needs a login or a server.

## Answering a rejection

1. Read the message in App Store Connect; it names the guideline (for example 2.1, 3.1.1, 4.2).
2. Reproduce it on the same build from TestFlight.
3. Fix the game or the metadata, upload a new build if code changed, reply in the same thread
   with what changed, and resubmit.
4. If the reviewer misunderstood, reply with steps and a screen recording. Appeal to the App
   Review Board only when the reply does not resolve it.

## CI with fastlane

1. The person creates an App Store Connect API key (Users and Access → Integrations) with the
   App Manager role and downloads the `.p8` file once.
2. Store the key ID, issuer ID and `.p8` content as CI secrets.
3. Upload each release candidate to TestFlight from a macOS runner:

```bash
fastlane pilot upload --ipa builds/ios/YourGame.ipa \
  --api_key_path "$ASC_API_KEY_JSON" --skip_waiting_for_build_processing true
```

4. Submit for review by hand in App Store Connect until the team trusts `fastlane deliver`.
