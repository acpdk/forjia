---
name: account-services
description: >
  Guides the person to use a recommended service that needs their own account: Tripo for 3D models,
  ElevenLabs for voices, sound effects and music, Retro Diffusion for pixel art. Shows price and
  terms first, gives the steps one at a time, signs in without a key in the chat, keeps a spending
  cap and records where each file came from. Use for "Tripo", "ElevenLabs", "a paid generator",
  "I have an account in", "API key" or "how much will it cost". Not for free banks (use
  free-assets) or free models on this computer (use audio-sourcing or model-sourcing).
---

# Account services

The person uses a service with their own account knowing what it costs and what its terms allow,
never puts a key in the chat, and never spends more than they said. Every service is optional: with
no account, each part of the game still has a source.

## When to use

- The person names one of these services, or asks for something better than the free sources give.
- The kickoff card about online services was answered with recommended services.
- A model, sound or picture made in a service enters the game.

**Not this skill:** free banks (`free-assets`), free AI models on this computer (`audio-sourcing`,
`model-sourcing`), store accounts (`publish-guide`), engine accounts (`tool-setup`).

## Inputs

- `forjia services list`: the services, their `state`, price, terms and the day they were read.
- `.forjia/brief.json` `allowed.paid_tools`, `docs/style-bible.md` and `docs/assets.csv`.
- `forjia services budget`: the cap and what was spent.

## Decision points

Decision cards (`decision-cards`). One-shot or phased run: ask none; take the option the brief or
pillars imply, else the recommended one, and record it with `"auto": true`. A reviewer agent or a
bot run stands in for the person. Here that never covers money: with no cap given before the run,
the answer is no service.

| Question | Options (recommended first) | Ask when |
|---|---|---|
| Do you want to use a service with your own account for this? | No: free sources and ForjIA's own tools, no cost / Yes, NAME: what it adds here, its price and what its terms allow | Before step 2, unless they already asked for it |
| How much may this game spend in services, in total? | An amount worked out from the list of step 4, with the count and the price of each / a smaller amount for one trial / nothing | *Always*, before step 5 |

## Workflow

1. **Check that it helps.** Name the assets of the list that the free sources did not solve. If
   there are none, say so and stop.
2. **Show before they sign up.** `forjia services list --kind K`. Say in the person's language what
   it does, the price, what the free plan does not allow, the limits, and the route without an
   account, with the links. On a warning that the data is old, read the linked pages first and say
   what changed. Say that Steam asks about AI content the player sees or hears (`steam-publish`).
3. **Guide.** `forjia services guide NAME`: give one step, wait, then the next. The person creates
   the account, accepts the terms and pays; never do it for them, and never ask for a password, a
   card or a key. For `state: guide-only`, forjia cannot generate there: they make the files on the
   site, and you go to step 6.
4. **Connect.** `forjia services connect tripo`. Give the person `data.verification_url` and
   `data.user_code`; when they say it is approved, run it again. Then `forjia services status tripo`.
   Price each asset with `forjia services make tripo ... --dry-run`, count two tries for each, and
   add them up.
5. **Cap, then make.** After the card: `forjia services budget --set USD --said "<their words>"`.
   Make **one** asset, look at its preview from every side and in the game, and show it before
   making the rest: `forjia services make tripo --image <approved picture> --out art-source/<id>`.
   Only the person raises the cap.
6. **Bring it in.** A service gives a draft: finish it with the skill of its kind (scale, origin,
   topology, palette and rig in `model-sourcing` and `blender-modeling`; loudness and room in
   `audio-sfx`; grid and palette in `art-2d`). Add its row to `docs/assets.csv` with
   `source=ai-generated`, and the service, the model and the date in `ai_tool`; for Tripo they are
   in the `.service.json` beside the model. Save the terms as they were that day in
   `docs/licences/`.
7. **Check for keys** before each commit and release: `forjia services scan`.

## Defaults

| Item | Default | Source |
|---|---|---|
| Tripo model | `H3.1`; `P2.0` when the mesh must bend or be edited, at several times the price | Tripo pricing page; `references/skill-sources.md` |
| First purchase | one asset | common practice |
| Tries counted for each asset | 2 | common practice |
| Payment | prepaid balance, no automatic top-up | limits what a leaked key or a mistake can cost |

## Depth by scope

| Scope | What changes |
|---|---|
| jam | None by default: signing up takes time the jam needs. |
| indie | A few things that free sources cannot give. |
| aa | Also variations and secondary assets; one plan for the whole production. |
| aaa | Drafts and background assets; the terms reviewed by a lawyer. |

## Review gate

| Check | Command | Pass |
|---|---|---|
| Inside the cap | `forjia services budget` | `data.left_usd` is zero or more, and no entry is `started` |
| No key in the game | `forjia services scan . <build folder>` | exit 0 |
| Origin written down | `python <skills>/asset-production-plan/scripts/check_asset_list.py docs/assets.csv --commercial` | exit 0, with a row for every file from a service |

## Gotchas

- **The person pastes a key in the chat** → they were not told → do not use or repeat it; ask them to
  delete it on the site, make a new one, and use the sign-in of step 4.
- **Tripo's message proposes `tripo login --key`** → it is its own fallback → never use it: the key
  would stay in the chat; solve the network problem or go on without the service.
- **They have a Tripo Studio plan and the balance is zero** → Studio credit and the developer
  platform's balance are separate → tell them before they pay twice.
- **Models made while trying are public** → they were made without paying → make them again with paid
  balance before they enter a game that is not public.
- **An entry says `unknown`** → the answer was lost and the model may be paid → look at the person's
  account on the site before making it again.
- **The music cannot be used any more** → the game earned more than the plan covers → read `limits`
  before choosing it for a game that will be sold.

## Resources

- `references/skill-sources.md`: the pages behind prices and terms; only to check or update them.
