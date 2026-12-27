---
name: publish-guide
description: >
  Walks a person who has never published a game from "my game is ready" to "it is live", one step
  at a time: picks the first store by cost, waiting time and equipment, writes a path file with
  who does each step, explains each website step in plain words, asks for proof, and resumes
  where they stopped. Use for "how do I publish my game", "I have never published anything",
  "what do I do now that it is finished", "where were we with the store". Not for the store's own
  forms and uploads (use its publish skill, such as steam-publish) or the ship check (use
  release-checklist).
---

# Publish guide

Take one person through their first release without assuming they know any word of the trade. The
agent does everything that needs no account; the person does the rest, one step at a time, knowing
beforehand what it costs and how long it takes. The outcome is a game anyone can open from its
public store page, and `docs/stores/path-<store>.md` with every step closed and its proof.

## When to use

- The game is finished, or nearly, and the person asks how to publish it.
- They come back after days or weeks and ask what comes next.
- A one-shot run left the store page prepared and the upload to the person.

**Not this skill:** each store's forms, limits and upload commands (`itch-publish`,
`steam-publish`, `google-play-publish`, `apple-publish`, `epic-publish`, `gog-publish`), consoles
(`console-publish`, which starts with an application), whether the game is ready
(`release-checklist`), page text and images (`store-listing`), the policy (`privacy-policy`).

## Inputs

- `docs/stores/path-*.md`: when one exists, go to step 4. Never start a second path over it.
- `game.yaml`: `engine`, `targets`, `scope`; the builds and `docs/release-checklist.md` if any.
- `.forjia/decisions.json`: the store, price and date cards of `release-checklist` may be answered.
- Decide technical matters yourself: build formats, folder names, upload tools.

## Decision points

Decision cards (`decision-cards`). One-shot or phased run: ask none; take the option the brief or
pillars imply, else the recommended one, and record it with `"auto": true`. A reviewer agent or a
bot run stands in for the person. A run writes the path and closes only the agent's steps; the
person walks the rest later.

| Question | Options (recommended first) | Ask when |
|---|---|---|
| Have you published a game before? | Never (recommended if unsure: every step explained) / once or twice (steps without the basics) / often (only the list; the store's skill does the rest) | At step 1 |
| Which store first? | The two or three stores that fit the game's devices, each with its price, wait and equipment from Defaults; recommend the cheapest and quickest that reaches their players | *Always*, at step 2, unless `release-checklist` recorded it |
| Which name do players see as the author? | Your own name (recommended if you are happy for it to be public) / a studio name you choose (the account may still need your legal name in private, and some stores show it) | *Always*, at step 3, before any account is created |

## Workflow

1. **Find the starting point.** Read the inputs. No release build: say what is missing and go to
   `release-checklist` first. Ask the experience card.
2. **Choose one store.** Ask the store card. Say the money, the wait and the equipment before the
   person picks, not after. A second store starts when the first is live: the text, images and
   policy are reused, and one set of forms at a time is less to get wrong.
   A game to install comes from the engine's export; read the store's row in Defaults against
   what this engine and this computer can build, and say now if a Mac or a phone is missing.
3. **Write the path.** Ask the name card. `forjia run publish-guide/publish_path.py new --store <store>`
   writes `docs/stores/path-<store>.md`. Read it whole, close with a reason what this game does
   not need, and tell the person in three sentences: how many steps are theirs, the total cost,
   and the longest wait.
4. **Do the next step.** `forjia run publish-guide/publish_path.py next docs/stores/path-<store>.md` names it
   and whose it is.
   - *agent*: do it with the skill the step names, then mark it `[x]`.
   - *you*: explain it as [how to explain a step](references/explain-a-step.md) says, one step per
     message, and stop there. When they answer, check the proof, then mark it `[x]` and add
     ` | proof: <what showed it>`.
   - *wait*: write ` | until: YYYY-MM-DD` in it the day the wait starts and say the date. `next`
     names the agent's step to do meanwhile; only the agent's steps may go ahead of the order.
5. **When they are stuck**, ask what the screen says or for a capture with private data covered,
   and answer from that. Store pages move: search the store's current help page before saying
   where a button is, and never describe a screen you have not read about.
6. **Going live is theirs.** Before the last button, list what becomes public and what can no
   longer be changed (the store's skill says it). They press it.
7. **Check that it is live.** They open the public page without signing in, and install and start
   the game as a player would. Run `publish_path.py check` on the path.
8. **After.** Close the last stage: where players report problems, who reads it, and how an
   update goes out. Offer the second store once.

## Defaults

Tell these before the person chooses. The store's skill owns each figure; its Defaults or Version
notes say when it was checked.

| Store | Reaches | Cost | Longest wait before release | Needs |
|---|---|---|---|---|
| itch.io | PC and browser | none to upload | none | a build folder |
| Steam | PC | USD 100 per game | 21 days from paying the fee; the page public for at least 2 weeks | identity, bank and tax details |
| Google Play | Android | USD 25 once | 12 testers for 14 days in a row on a new personal account | an Android phone |
| App Store | iPhone, iPad, Mac | USD 99 a year | Apple's review | a Mac with Xcode |
| Epic Games Store | PC | USD 100 per game | Epic's review | an organisation in the portal, payout and tax details |
| GOG | PC | see `gog-publish` | GOG chooses which games it accepts | a build or demo and a trailer |

| Item | Default | Source |
|---|---|---|
| Stores at a time | one | common practice |
| Steps of the person per message | one | common practice |
| Start of the slow steps | accounts, fees and testers begin before the page is finished | the waits above |

## Depth by scope

| Scope | What changes |
|---|---|
| jam | itch.io path only; the jam's deadline replaces the waits (`game-jam`). |
| indie | One path to the end, then the next store. |
| aa | One path per store at the same time, with a named owner for each; prices and dates agreed first. |
| aaa | A publishing team works from the stores' skills; the path is only a shared list. |

## Review gate

| Check | Command | Pass |
|---|---|---|
| Path in order | `forjia run publish-guide/publish_path.py check docs/stores/path-<store>.md` | exit 0: the person's steps and the waits closed in order, a proof on each of the person's steps |
| Published | the same with `--done` | exit 0: every step closed |
| Public page | the page address opened without signing in, and the game installed from it | the capture is in `docs/stores/` |

## Gotchas

- **The person gets ten steps in one message and does none** → the whole path was pasted → one
  step, then stop.
- **"Upload the AAB to the internal track"** → words of the trade → say what it is and what they
  will see ([how to explain a step](references/explain-a-step.md)).
- **The launch date slips by weeks** → a fee, a tester group or an identity check started late →
  open the slow steps first and write their `until` date.
- **The agent marks a step of the person as done** → it assumed → no proof, no mark.
- **A password, card number or identity document in the chat** → the person was trying to help →
  say not to send it, do not repeat it, tell them to change the password.
- **The phone store is chosen and there is no Mac or Android phone** → equipment was not asked →
  Defaults, before the store card.
- **A policy finished after the build** → the game ships without its link → the path puts the
  policy before the build; a later change means a new build.
- **The guide starts again after a break** → the path file was not read → step 4.

## Resources

- `scripts/publish_path.py`: `new`, `next` and `check`. Run at steps 3, 4 and 7. `--help`,
  `--json`; exit 0 fine, 1 problems, 2 bad input.
- [How to explain a step](references/explain-a-step.md): read before the first step of the person.
- `assets/steps.json`: the steps `new` writes, by store.
- `references/skill-sources.md`: where the figures come from; only to check or update one.

## Related skills

- `build-and-ship`: the build each store takes.
