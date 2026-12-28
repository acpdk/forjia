# Legal items for release

Not legal advice. These are the items to check and who decides; the person confirms anything
with legal effect, with a lawyer when unsure.

## Notices and licences

- **Third-party assets**: `THIRD_PARTY_NOTICES.md` generated from `docs/assets.csv` (see
  `asset-production-plan`), shipped inside the build or as a file next to the executable, and
  reachable from a credits screen.
- **Rights**: every asset has a licence that gives permission, and nothing copies someone else's
  character, logo, song or text (`asset-production-plan`, provenance). When in doubt, replace it.
- **Engine**: include what the engine's licence requires. Godot is MIT licensed and asks that its
  licence text and the third-party notices of its components be included with the game (Godot
  docs, "Complying with licenses"). For Unity, Unreal, O3DE and CryEngine, read the engine's own
  licence and credits requirements for the version used; do not assume.
- **Code dependencies and plugins**: each licence listed with its notice (MIT and Apache-2.0
  require keeping the copyright and licence text; Apache-2.0 also the NOTICE file if present).
- **Fonts**: ship the font licence file (OFL-1.1 requires it to accompany the font).
- **Middleware** (audio engines, physics, online services): their attribution and logo rules.

## Privacy

- `privacy-policy` writes, checks and helps publish the policy.
- On Google Play and the App Store: every app needs a policy, also when it collects nothing.
- On other stores: analytics, crash reports, accounts, multiplayer or any personal data need a
  policy; collecting nothing, say so on the store page if asked.
- Consent rules depend on the players' regions. Crash reporting is opt-in unless the
  person decides otherwise with advice.

## Age ratings

- Many digital stores use the IARC questionnaire; consoles and some regions use their own boards
  (for example ESRB, PEGI, USK, CERO). The store or platform tells which one applies.
- Steam uses its own content survey on the store page; follow `steam-publish`.

## AI-generated content

- Collect every `ai-generated` row from `docs/assets.csv` and any AI-written text or code the
  person wants disclosed. Steam's content survey asks about AI-generated content; other stores
  may have similar fields. Answer truthfully; the person approves the wording.

## Patents

- `patent-check` keeps `docs/patents.json`: what was searched, what was found and what was changed.
  Before release every status is looked at again and no row is left open.
- The file shows care; it is not an opinion of freedom to operate. Only a patent lawyer gives one.

## Name and trademarks {aa}

- The person checks the title against trademark databases in their main markets before the
  store page goes public, and secures the domain and social handles if wanted.
