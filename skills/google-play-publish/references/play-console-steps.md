# Play Console steps

Contents: The log · Screens in order · App content answers · Applying for production · CI
uploads with fastlane · When Google rejects

Play Console moves menus between releases. Name each screen by its title, and if it is not
where this file says, search for the title in Play Console's search box rather than guessing.

## The log

Keep `docs/stores/google-play.md` in the game project. It is what the person pastes from and
what the next update reads first. No passwords, keys or card numbers in it.

```markdown
# Google Play: Lantern Keeper
- Developer account: personal | organisation, created YYYY-MM-DD
- Package name: com.example.lanternkeeper (never changes)
- Upload key: where the keystore lives (not the password)
- Price: free | paid; countries:
## Releases
| Date | Track | Version name | Version code | Target API | Rollout | Notes |
## App content answers
(one subsection per form, the exact answers pasted)
## Closed test (new personal accounts)
- Opened: YYYY-MM-DD; testers opted in: N; 14 days reached: YYYY-MM-DD
- Feedback collected (how, and a summary):
- Changes made from it:
```

## Screens in order

1. **Create app**: app name (the listing title), default language, *Game*, free or paid,
   declarations (Developer Program Policies, US export laws).
2. **Dashboard → Set up your app**: Play Console lists every task still open. Work down it; each
   item links to its form.
3. **Store settings**: category *Game* and the genre; contact e-mail (shown publicly); optional
   website and phone.
4. **Main store listing**: paste from `store/listing.json`; upload the icon, feature graphic and
   screenshots; YouTube trailer URL (public or unlisted, embeddable, ads off).
5. **Testing → Internal testing**: create a release, upload the AAB, add release notes, add
   testers by e-mail list, share the opt-in link.
6. **Testing → Closed testing** (new personal accounts, or wider beta): create the track, add a
   Google Group or e-mail list, choose countries, upload, send for review.
7. **Production**: countries and regions, release, release notes, review, rollout percentage.
8. **Monetise → Products** for in-app purchases, after a payments profile exists.

## App content answers

Answer from the game's real content and code, never from what is typical for the genre.

- **Privacy policy**: a public URL. Required when the game collects any personal or sensitive
  data, and for apps that may reach children; have one anyway.
- **App access**: if anything needs an account, give review a working test login.
- **Ads**: yes if any SDK shows ads, including rewarded ads.
- **Content rating**: the IARC questionnaire. Categories: violence, fear, sexuality, language,
  controlled substances, gambling (simulated gambling counts), user interaction (chat, user
  content), sharing location, digital purchases. The result gives ratings per region (ESRB,
  PEGI, USK and others).
- **Target audience and content**: age groups. Any group under 13 brings the Families policy:
  certified ad SDKs only, limits on data collection.
- **Data safety**: what data is collected or shared, why, whether it is encrypted in transit,
  whether players can ask for deletion. Include the engine's and every SDK's collection: ads,
  analytics, crash reporting, online services. A game with no network code and no SDKs can
  answer "no data collected".
- **Other forms** shown for the app (government, financial, health, news): games answer no.

## Applying for production

After 12 or more testers have been opted in for 14 days in a row, the Dashboard shows **Apply
for production**. The form asks three groups of questions. Draft answers in the log first:

1. *About the closed test*: how testers were recruited and how easy it was; whether they used
   every feature; whether their use matched how players will use it; the feedback and how it
   was collected.
2. *About the game*: who it is for, why they will play it, expected installs in the first year.
3. *Readiness*: what changed after the test, and how you decided it is ready.

Google usually answers within 7 days. A refusal says what to improve; run the closed test
longer with the change and apply again.

## CI uploads with fastlane

1. The person creates a Google Cloud service account, grants it access in Play Console
   (Users and permissions) with release rights for this app only, and downloads its JSON key.
2. Store the JSON as a CI secret; never commit it.
3. Upload to internal on each release candidate:

```bash
fastlane supply --aab builds/android/game.aab --track internal \
  --package_name com.example.lanternkeeper --json_key "$PLAY_JSON_KEY_PATH"
```

4. Promote by hand in Play Console, or with `--track_promote_to production` once the team
   trusts the pipeline. The first upload of a new app must be done in Play Console by hand.

## When Google rejects

- Read the e-mail and the **Policy status** page; they name the policy and often the screen.
- Fix the game or the form, then resubmit. Appeal only when the decision is wrong, with
  evidence.
- Repeated rejections can lead to account suspension, so never resubmit unchanged.
