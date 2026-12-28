---
name: patent-check
description: >
  Checks a game's mechanics, interfaces and techniques against patents before they are built, and
  finds or invents another way when one is in force: searches the patent offices, reads the claims,
  compares them part by part with the game, records it in docs/patents.json and checks it with a
  script. Use for "is this patented", "could Nintendo sue us", "avoid patents", "design around", or
  a new core mechanic or a technique copied from a paper. Not for names, art or licences of assets
  (use release-checklist and asset-production-plan).
---

# Patent check

A patent protects a way of doing something, not an idea, a genre or a feeling. So the answer to a
patent in the way is almost never to drop the idea: it is to reach the same effect for the player by
another way. The outcome is `docs/patents.json`: what was searched, what was found, how the game
differs, and `check_patents.py` passing. This is a search with care, not legal advice: no search
finds every patent, so never write or say that a game "infringes nothing".

## When to use

- The core mechanics are written and not built yet: the cheapest moment to change one.
- A mechanic, control scheme, HUD device or matchmaking rule is taken from one known recent game.
- A technique comes from a paper, a talk or a company's blog and the project writes it by hand.
- The game plays or ships video or audio in a new codec, or uses special hardware.
- Before a public release: the status of what was found may have changed.

**Not this skill:** the title and trademarks (`release-checklist`); licences of assets, fonts and
code (`asset-production-plan`); likeness and voices (`voice-and-dialogue-audio`); how to study the
code of other games (`game-code-quality`).

## Inputs

- `docs/mechanics.json` (`mechanics-design`), `docs/signature-rule.json`; without them, the game's
  code and what the person says.
- `game.yaml`: `scope`, `targets`. Where the game is sold: a store sells worldwide by default.
- A web search tool. Without one, step 2 says what to write.
- `.forjia/decisions.json`: choices already taken.

## Decision points

Decision cards (`decision-cards`). One-shot or phased run: ask none; take the option the brief or
pillars imply, else the recommended one, and record it with `"auto": true`. A reviewer agent or a
bot run stands in for the person.

| Question | Options (recommended first) | Ask when |
|---|---|---|
| A patent in force covers this part of the game. What do we do? | Do it another way that keeps the effect for the player (recommended: free, and often more the game's own) / take the part out / ask a patent lawyer or the owner for a licence, and wait before building it | *Always*, at step 5, when every way found changes what the person asked for |

## Workflow

1. **List what to check.** Copy [the blank file](assets/patents.json) to `docs/patents.json`
   ([fields and searches](references/search-and-read.md)). One `features` row per core mechanic and
   per part of the kinds in "When to use". Write `what` as a mechanism: what the player does, what
   the game decides from it, what changes, without the game's names or theme. Leave out what games
   have done for more than 20 years in the same way: walking, jumping, health, levels.
   For a technique of ForjIA, start from [techniques](references/techniques.md).
2. **Search each row**, by words and by class, in the offices of the main markets, and again with
   the names of the companies whose game does it. Log each search in `searched`. With no web access
   write `unsearched` with the reason: the row stays open for the person, and the release check
   refuses it. Never name a patent, a number or a date from memory.
3. **Keep the near ones** in `found` with the office's or Google Patents' page, `status` and the
   day you looked. An application is `pending`: its claims can still change. Expired, lapsed and
   revoked ones stop nothing, but the same owner may hold a later one: look at the family.
4. **Read the independent claims, never the title or the abstract.** Split each claim into its parts
   in `elements` and answer for each: does the game do it, `in_game`, and `how`. A claim is met when
   the game does every part, in the same or an equivalent way. When you doubt, write `true`.
5. **Every part is in the game → another way**, before any code. Follow
   [another way](references/another-way.md): keep the purpose, change the mechanism. Search the new
   way like the first (steps 2 to 4), describe in the row the game as it will be, and set
   `decision` to `changed` with `alternative`. Then change `docs/mechanics.json` or the design file.
6. **Check:** `forjia run patent-check/check_patents.py docs/patents.json --mechanics
   docs/mechanics.json`.
7. **Prove that the new way is still good.** It goes through the same greybox and fun gate as any
   mechanic (`find-the-fun`). A way that is safe and dull is not finished: go back to step 5.
8. **Before release,** look at the status of each patent again and run the check with `--release`.
   Tell the person in plain words what was looked at, what was changed and why, and that only a
   patent lawyer can give an opinion they can rely on.

## Defaults

| Item | Default | Source |
|---|---|---|
| Searches per row | 2 or more different ones, one by class (`A63F13` for video games) | common practice |
| Offices | United States, Europe and Japan, then the main markets of the game | common practice |
| Term | 20 years from filing; ends earlier when fees are not paid | USPTO, patent essentials |
| Parts a changed design must leave out | 1 or more; 2 or more is safer, because an equivalent part counts | MPEP 2186; the 2 is common practice |
| Status looked at again before release | 90 days old at most | common practice |
| A row where the doubt stays | `ask-lawyer`, and nothing is built on it | common practice |

## Depth by scope

| Scope | What changes |
|---|---|
| jam | The core mechanics only, the signature rule first. |
| indie | Also what is taken from one known recent game and every technique written from a paper. |
| aa | As indie, plus interface, online and tool techniques; a patent lawyer reads the open rows before release. |
| aaa | A freedom-to-operate opinion by a patent lawyer per market; this file is what they start from. |

## Review gate

| Check | Command | Pass |
|---|---|---|
| Every core mechanic looked at, no claim met in full | `forjia run patent-check/check_patents.py docs/patents.json --mechanics docs/mechanics.json` | exit 0 |
| Before release | the same with `--release` | exit 0 |

The script proves that the work was written down and agrees with itself. It cannot tell whether a
search was good or a claim well read: a reviewer opens the pages and reads the claims again.

## Gotchas

- **The page was read and the claims were not** → long patent pages are cut before the claims, and
  a summary of the abstract sounds broader or narrower than the claim → open the rest of the page or
  the PDF; without the claim text the row is not read.
- **A patent number that sounds right** → written from memory → every number comes from a page
  opened today.
- **The theme was changed and nothing else** → other names, same steps → claims describe steps:
  change what the player does or what the game computes.
- **"It is on the news, so it is forbidden"** → news gives the title of a patent → read the claim;
  most of what the title suggests is usually free.
- **"Someone did it before, so the patent is worth nothing"** → deciding that is a court's or an
  office's work → take it as a good reason to ask a lawyer, not as permission.
- **"Open source" or "royalty-free" taken as patent-free** → a licence only gives the patents of
  those who signed it → see [another way](references/another-way.md).
- **Bold ideas dropped out of fear** → nothing found is the common result → build it, and keep the row.
- **"We infringe patent X" written in the repository** → notes and commits can be read in a lawsuit,
  and knowing counts against you → write facts (what the claim asks, what the game does), change the
  design first, and never write verdicts. In a public repository leave this file out of Git.

## Resources

- [search and read](references/search-and-read.md): the fields of the file, how to search, how to
  read a claim, status and countries. Read at steps 1 to 4.
- [techniques](references/techniques.md): the techniques ForjIA teaches with patents near them, what
  each claim asks and what stays free of it. Read at step 1 when the game builds one by hand.
- [another way](references/another-way.md): how to find or invent an alternative, what licences and
  pledges give, and how real games did it. Read at step 5.
- [the blank file](assets/patents.json): copy at step 1.
- `scripts/check_patents.py`: `--mechanics`, `--release`, `--json`; exit 0 pass, 1 problems, 2 bad input.
- `references/skill-sources.md`: where the rules come from; only to check or update one.
