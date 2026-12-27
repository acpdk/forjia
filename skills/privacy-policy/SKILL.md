---
name: privacy-policy
description: >
  Writes and publishes the privacy policy of a game: scans the project for whatever sends or
  stores player data (ads, analytics, crash reports, accounts, purchases, online play), asks the
  few facts only the person knows, writes a policy that says exactly that, helps put it at a free
  public address and links it from the store and the game. Use for "privacy policy", "the store
  asks for a privacy URL", "GDPR", "COPPA", "does my game collect data" or a rejection about
  privacy. Not for the store's data forms (use google-play-publish or apple-publish) or other
  legal items (use release-checklist).
---

# Privacy policy

Give the game a privacy policy that is true, that a player understands, and that the stores accept.
The outcome is `docs/privacy/privacy.json` (what the game does with data, checked against the
project), the policy in each launch language, its public address, and a link in the store page and
in the game. This is not legal advice: the skill gathers facts and writes them plainly, and the
person confirms them, with a lawyer when a case below says so.

## When to use

- Before any Google Play or App Store release, **also when the game collects nothing**: both ask
  every app for a policy.
- On any store, when the game has ads, analytics, crash reports, accounts, online play or a server.
- After adding or removing an SDK, a plugin or an online feature.

**Not this skill:** the Data safety and App Privacy forms (`google-play-publish`, `apple-publish`:
answer them from `privacy.json`), age ratings, licences and trademarks (`release-checklist`),
drawing the menu entry (`menu-system`).

## Inputs

- The game project and the list of its plugins and SDKs; `game.yaml`: `targets`, languages.
- `.forjia/decisions.json`: the player-data card of `release-checklist`.
- An earlier `docs/privacy/privacy.json`: update it, never start again.
- Decide technical matters yourself: file format, folder, how the page is built.

## Decision points

Decision cards (`decision-cards`). One-shot or phased run: ask none; take the option the brief or
pillars imply, else the recommended one, and record it with `"auto": true`. A reviewer agent or a
bot run stands in for the person. A run writes the draft (`check --draft`) and leaves the name, the contact, the
date and the address for the person, with the same `<...>` in the facts and the text; it never
makes them up and never publishes the page.

| Question | Options (recommended first) | Ask when |
|---|---|---|
| Which name and e-mail does the policy show? | An address made for the game (recommended: the page is public) / your usual address / a web form as the contact | *Always*, at step 3 |
| Is the game made for children? | No, for a general audience (recommended only if it is true) / yes, or children are part of its audience (stricter rules: get advice before release) | *Always*, at step 3, unless the target-audience card of `google-play-publish` says it |
| The game sends data it does not need: keep it? | Remove it (recommended: less to explain and to protect) / keep it and explain it in the policy | At step 2, for each SDK or service the person did not ask for |
| Where does the page live? | A free static page such as GitHub Pages (recommended: free, public, only you edit it) / your own website / a page in a free site builder | *Always*, at step 5 |

## Workflow

1. **Scan.** `forjia run privacy-policy/check_privacy.py scan <project>` lists the signals of data leaving or
   being read from the device, with the files. The scan reads names in text files: it does not see
   compiled plugins or what an engine module does by itself, and it prints the folders it skipped, so also list every plugin by hand.
2. **Find out what each one does.** For each signal and plugin read its provider's own privacy
   or data-safety page: which data, why, who receives it, how long it is kept. An engine's online
   services count: Unity's Diagnostics, for one, declares crash logs and device identifiers.
   Something nobody needs: ask the keep card.
3. **Fill** [the facts](assets/privacy.json) as `docs/privacy/privacy.json`. One entry in `collects`
   per kind of data, and in `signals` one sentence for each signal that is not collection (for
   example that a request only loads the game's own files). Saves that stay on the device are not
   collected; say so in the policy. Ask the name and children cards.
4. **Write the policy** from [the structure](references/policy-content.md) as
   `docs/privacy/policy.md`: facts first, short sentences, no copied legal text. Then the
   launch languages, with the same sections. Check:
   `forjia run privacy-policy/check_privacy.py check docs/privacy/privacy.json --project <project> --policy
   docs/privacy/policy.md --translation <file>`.
5. **The person reads it and confirms that it is true**, then publishes it. Ask the address card
   and follow [publishing the page](references/publish-page.md). Before they publish, say that
   the name and the e-mail become public.
6. **Verify the address** without signing in: it opens, it is a page and not a PDF, nobody else can
   edit it, and it is the last text. Write it as `policy_url` in `privacy.json` and as
   `privacy_policy_url` of each store in `store/listing.json`.
7. **Link it in the game**, from the title or settings menu: Google Play wants the link or the
   text inside the app, and Apple wants the link easy to reach there. Then answer the
   store forms from `privacy.json`, so the form, the policy and the game say the same.
8. **On every update** run step 4's check again. A new signal means new facts, a new text and a new
   date before the build goes out.

## Defaults

| Item | Default | Source |
|---|---|---|
| Google Play | every app, even without personal data: a link in Play Console and a link or text in the app; an active, public address without geographic blocks, not a PDF, not editable by others | Play Console Help, User Data |
| Google Play, content | who the developer is and how to ask; data accessed, collected, used and shared, and with whom; how it is protected; how long it is kept and how it is deleted; labelled as a privacy policy; names the developer or the app as in the listing | Play Console Help, User Data |
| App Store | every app: a link in App Store Connect and in the app; what is collected, how and every use; that third parties protect it equally; retention, deletion and how to withdraw consent | App Review Guidelines 5.1.1(i) |
| Accounts | deletion from inside the app on both stores; on Google Play also from a web page | User Data; App Review Guidelines 5.1.1(v) |
| Players in the EU | who is responsible, purpose and legal basis, recipients, transfers abroad, how long, their rights, the right to complain | GDPR, article 13 |
| Children under 13 in the US | parents' consent before collecting, a policy with every operator, and parents' rights; an identifier that follows a user over time counts as personal data | FTC, COPPA six-step plan |
| Best amount of data | none | common practice |

## Depth by scope

| Scope | What changes |
|---|---|
| jam | Nothing collected and no phone store: one sentence on the page is enough. |
| indie | The full workflow, one page, the launch languages. |
| aa | Consent screens per region, a record of each provider's contract, a lawyer reads the policy. |
| aaa | The legal team owns the text; this skill supplies the scan and the facts. |

## Review gate

| Check | Command | Pass |
|---|---|---|
| Facts match the project, and the policy matches the facts | `forjia run privacy-policy/check_privacy.py check docs/privacy/privacy.json --project <project> --policy docs/privacy/policy.md` | exit 0 |
| Published | the same with `--published` | exit 0, and a capture of the page opened without signing in |
| Linked in the game | a capture of the menu entry in the release build, opening the page or the text | the page or text shows |
| Confirmed | the person's yes, noted in the store's log with the date | present |

## Gotchas

- **"We collect no data" in a game with ads or analytics** → only the person's own code was read →
  an SDK's collection is the game's collection: scan, then list the plugins.
- **No policy because the game collects nothing** → the phone stores ask every app → a short policy
  that says so.
- **A policy full of cookies, newsletters and marketing** → copied from a website → write only
  what `privacy.json` holds; a promise the game does not keep is worse than a missing one.
- **Rejected: the link does not work** → a private document, a PDF, a page behind a login or a
  repository that is not public → step 6.
- **The form says one thing and the policy another** → filled at different times → both from
  `privacy.json`.
- **The person's home address or personal e-mail ends up public** → a template asked for it → use
  the name and contact of the card; when a law asks for more, the person decides with advice.
- **A made-up company, e-mail or date** → filling the blanks to pass → leave the `<...>`: the check
  fails until the person answers.
- **Children, health, precise location, voice or chat recordings, selling data** → rules this skill
  does not cover → stop and say a lawyer must see it before release.

## Resources

- `scripts/check_privacy.py`: `scan` at step 1, `check` at steps 4, 6 and 8. `--help`, `--json`;
  exit 0 fine, 1 problems, 2 bad input. `--draft` accepts the blanks that only the person can fill.
- [Policy content](references/policy-content.md): the sections and what each must say. Read at step 4.
- [Publishing the page](references/publish-page.md): read at step 5.
- `assets/privacy.json`: the blank facts file.
- `references/skill-sources.md`: where the rules come from; only to check or update one.

## Related skills

- `publish-guide`: the whole path of a first release, where this is one stage.
