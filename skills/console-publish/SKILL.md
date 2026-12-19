---
name: console-publish
description: >
  Guides a game from PC to PlayStation, Xbox and Nintendo Switch: choosing the first console,
  applying to each platform holder's developer programme, devkits and NDAs, engine console
  support or a porting partner, budgets and timelines, age ratings, and turning the confidential
  certification requirements into tracked checks before submission and for every patch. Use for
  "release on console", "port to Switch", "ID@Xbox", "devkit", "certification", "lotcheck" or
  "TRC". Not for PC stores (use steam-publish or epic-publish) or Steam Deck (use steam-publish).
---

# Console publish

Getting onto a console is mostly access, time and certification. The agent plans the route,
prepares the applications and the pitch, keeps the build ready for the port, and turns each
platform holder's requirements into checks once the person has the documents. It never writes
confidential requirement text into the repository and never states a requirement from memory.
The outcome is `docs/stores/consoles.md`: the plan per console, the application status, and the
requirement checklist with evidence per build.

## When to use

- The person wants the game on PlayStation, Xbox or Switch, now or later.
- "ID@Xbox", "PlayStation Partners", "Nintendo developer", "devkit", "porting", "certification",
  "TRC", "XR", "lotcheck", a failed submission.

**Not this skill:** PC stores (`steam-publish`, `epic-publish`, `gog-publish`, `itch-publish`);
Steam Deck compatibility (`steam-publish`); console performance work (`performance-budgets`,
`engine-optimization`); the general launch list (`release-checklist`, which links here).

## Inputs

- `game.yaml`: engine, `targets`, `scope`, budgets; the game sheet's guarantees.
- The engine's console support: Unity and Unreal offer console modules to approved developers;
  Godot consoles go through third-party porting companies (`gamedev-start` engine matrix).
- Results on PC so far (sales, wishlists, reviews, awards): they make the application stronger.
- `.forjia/decisions.json`. Decide technical matters yourself: input abstraction, save and
  account layers kept separate from game code so platform services slot in.

## Decision points

Ask each as a decision card (`decision-cards`): the options below, recommended first, and always a
free "Other" option.

In a one-shot run (`collaboration.mode: oneshot` or `phased`) ask none of these: take the option the
brief or the pillars imply, else the recommended one, and record it with `"auto": true`.
Any step that waits on the person (a confirmation, a listen or play test, a second
reviewer) is done by a fresh reviewer agent or a bot run instead (autonomy contract in
`game-orchestrator`). Applications, NDAs, devkit purchases and submissions stay the person's:
prepare them as the plan's `store-page` task and never wait on a platform holder's answer.

| Question | Options (recommended first) | Ask when |
|---|---|---|
| Which console first? | The one whose players fit the game best (recommended; often Switch for small, pick-up-and-play games) / Xbox first (an open programme for independent developers) / all three at once (most work and cost) | *Always*, at step 1 |
| Who makes the console version? | A porting partner (recommended for a first console game or a Godot game) / you, with the engine's console module / a publisher who handles consoles | *Always*, at step 3 |
| When do consoles launch? | After the PC launch, with its results (recommended) / at the same time as PC (needs devkits and certification months before) | At step 1 |

## Workflow

1. **Route.** Ask the first-console and timing cards. Write the plan per console in
   `docs/stores/consoles.md`: programme, engine route, rough timeline (applications and devkits
   take months, common practice), and who pays for devkits and ratings.
2. **Apply (the person).** Prepare each application from the game sheet: pitch, trailer, build
   or demo, team, release plan, PC results. Programmes: ID@Xbox
   (developer.microsoft.com/games/publish), PlayStation Partners (partners.playstation.net),
   Nintendo Developer Portal (developer.nintendo.com). Each requires an NDA; Microsoft also asks
   that the applicant is 18 or over (or a guardian starts it) and is in a country it trades with.
3. **Engine and port.** Ask the who-ports card. Confirm the engine version the console module
   supports before upgrading the engine. Keep the PC build clean: input through actions, no
   hard-coded keyboard text, resolution-independent UI, saves behind one interface. These
   lower the port's cost whoever does it.
4. **Requirements as checks.** When the documents arrive, copy each requirement's ID and a short
   title of your own (no confidential text in a public repository) into the game sheet's
   guarantees, each with a test or a manual check
   ([certification](references/certification-tracking.md)). Keep the documents where the
   agreement says.
5. **Ratings.** Get the rating each console's store asks for (IARC for many digital storefronts,
   regional boards for others); the platform holder says which.
6. **Test.** Run the platform holder's own test tools and the requirement checklist on devkits
   for every release candidate; log the result per requirement and build.
7. **Submit (the person).** Book the submission slot early, freeze content, submit. Plan for at
   least one resubmission. Record the result.
8. **Patches** go through certification too: plan each like a small release, with the checklist.

## Defaults

| Item | Default | Source |
|---|---|---|
| Programmes | ID@Xbox; PlayStation Partners; Nintendo Developer Portal; each under NDA | platform holder sites |
| ID@Xbox eligibility | 18 or over (or a guardian), sign an NDA, in a country Microsoft trades with | Microsoft, publish your game |
| Requirement text | never copied into the repository; only IDs and your own short titles | NDA practice; `release-checklist` certification reference |
| Timeline | months from application to submission; at least one resubmission planned | common practice |
| Port readiness | input through actions, scalable UI, one save interface, no PC-only text | common practice |

## Depth by scope

| Scope | What changes |
|---|---|
| jam | Not used. |
| indie | One console after the PC launch, usually with a porting partner; requirement checklist per build. |
| aa | Two or three consoles; in-house port with engine modules; certification passes on every release candidate; patch schedule with submission slots. |
| aaa | Simultaneous launch; first-party relations; per-region ratings and submissions; dedicated certification team. |

## Review gate

| Check | Command or artifact | Pass |
|---|---|---|
| Plan written | `docs/stores/consoles.md` | programme, route, timeline and costs per console |
| Applications sent | the person's confirmation e-mails noted in the log (no confidential content) | one per chosen console |
| Requirements tracked | game sheet guarantees with requirement IDs and checks | every requirement ID present, each with a test or manual check |
| Release candidate checked | platform tool reports and the checklist results per build | every requirement passes or has a waiver from the platform holder |
| Submission result | platform holder's result noted in the log | passed, or the failed IDs with fixes planned |

## Gotchas

- **Requirements written from memory** → wrong checks and a failed submission → only the
  platform holder's current documents count; leave the item open without them.
- **Confidential text in a public repository** → NDA breach → IDs and your own short titles only.
- **Engine upgraded mid-port** → the console module does not support it yet → pin the version.
- **PC-only assumptions** (keyboard prompts, mouse-only menus, fixed resolution, saves anywhere)
  → long port → fix them in the PC build first (step 3).
- **No time for resubmission** → launch date slips → plan a buffer for at least one round.
- **Patch skipped certification** → it cannot ship → every patch goes through it.

## Explain to the user

"Consoles need permission first: you apply to Sony, Microsoft or Nintendo, sign their
confidentiality agreement, and get development kits. I'll prepare the applications and keep the
game easy to port. When their rules arrive, I'll turn each one into a check we run on every
build, so the game passes their certification without surprises."

## Resources

- [certification tracking](references/certification-tracking.md): read at steps 4, 6 and 8.
  How to record requirements, evidence per build, waivers and resubmissions.

## Related skills

- `release-checklist`: the full launch list and its certification note.
- `steam-publish`: Steam Deck compatibility review.
- `game-sheet-template`: where requirement checks live as guarantees.
- `performance-budgets`, `engine-optimization`: console frame and memory targets.
- `input-systems`, `menu-system`, `save-systems`: the parts a port touches most.
- `decision-cards`: how every question here is asked.

## Sources

- Microsoft, publish your game (ID@Xbox): https://developer.microsoft.com/games/publish
- PlayStation Partners: https://partners.playstation.net
- Nintendo Developer Portal: https://developer.nintendo.com
- International Age Rating Coalition: https://www.globalratings.com
- Last verified: 2026-12-19. Programme terms change and are under NDA; ask the platform holder.
