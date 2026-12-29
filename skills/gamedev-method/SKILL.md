---
name: gamedev-method
description: >
  The working method for building a game with AI agents: a game sheet with pillars and testable
  guarantees, small single-purpose changes with tests, audit by a fresh agent, attacker review for
  saves, file parsing, threads and netcode, a debt list, fast and full CI per engine, before and
  after captures, performance judged on the worst case, real-hardware validation, pinned engine
  versions and versioned saves. Use when planning, writing, reviewing or merging any change, or
  setting up CI. Not for code style rules (use game-code-quality) or milestone planning (use
  scope-and-milestones).
---

# Game development method

How an agent (or a team of agents) builds a game under the direction of a person who decides the
vision. The outcome of each change is a small, tested, audited pull request (PR) whose effect is
proven by artifacts. The method scales with `game.scope`: a jam keeps only the rules marked
*always*.

## When to use

- Before writing code for any feature, fix or refactor in a game project.
- Reviewing or merging a change; setting up the repository's CI.
- A bug repeats, a test is flaky, performance regresses or a save breaks.
- Planning how several agents share the work.

**Not this skill:** maintainable code rules per engine (`game-code-quality`), filling the game
sheet (`game-sheet-template`), milestones and cutting scope (`scope-and-milestones`), the final
verification of one change (`verify`), design documents (`game-docs`).

## Inputs

- `game.yaml` and the game sheet (`docs/game-sheet.md`, from `game-sheet-template`). No sheet →
  propose one with what you know and ask the person to confirm it before code is written; in a
  one-shot run, fill it from `.forjia/brief.json` instead and let the reviewer check it.
- `docs/debt.md` (known debt), `docs/guarantees.md` (guarantees and their tests) when they exist.
- The current milestone and its exit criteria (`scope-and-milestones`).
- `.forjia/decisions.json`: choices already taken. Ask only the cards in Decision points that are
  not recorded there.

## Precedence

The person's words in the conversation > the game sheet > this method > other skills > your
habits. When two sources clash, apply the higher one and say so in one line. When a rule does not
fit the game, do not ignore it silently: say which, why, and record it in the game sheet.
The person decides, and decides informed: neither agree with everything nor object to everything. When
an ask cannot be built, finished or kept alive, or breaks the game, say so before building it, with the
version that keeps their goal (`viability-check`).

## Language

Two audiences, two languages. *Always*, at every scope and in every mode:

- **The person** reads only the chat and the decision cards. Write those in the person's language
  (the language of their messages), in plain words.
- **AI agents** read everything else, so everything written to disk or to the repository is in
  English and written for an agent: code, identifiers, comments, `game.yaml`, `.forjia/brief.json`,
  `.forjia/decisions.json`, the plan, `docs/` (game sheet, style bible, design docs, reports,
  `docs/debt.md`), commit messages, PR titles and descriptions, test names and logs. Be literal
  and explicit: one meaning per sentence, exact names and numbers, no idioms, no "as discussed".
- The person's own words (the seed, a pitch, a note) go into files as a faithful English
  translation: keep every concrete detail and image, translate, never polish or summarise.
- Exceptions: text the player sees in the game follows the game's languages (`localization`), and so
  do the notes its writer thinks in, `scenes.csv` and `meaning` (`dialogue-writing`): lines planned in
  English come out as translations; a document the person wrote themselves keeps its language when you edit it in place.
- A report file is in English; tell the person its result in their language in the chat.

## Answers to the person

*Always*, in every message of the chat: brief and precise.

- Start with the answer, the result or what you need from them. No greeting, no repeating their
  request, no list of the steps you took, no closing summary.
- Answer what was asked and stop. A question gets one to three sentences. Work that ends gets two
  or three: what changed in their game, how it was checked and what that does not prove, and any
  step that is theirs. Give more only when they ask for it or when the points below need it.
- Be exact: the name, the number, the place in the game; "improved" alone says nothing.
  No tool names or jargon. When you are not sure, say so in a few words.
- While you work, write only when something changes for them: a result, a problem, a question.
- Never shorten by leaving out a failure, a check that was not run, a limit of what they asked
  (`viability-check`), a cost, a risk of losing work, a permission, a decision or a step that is theirs.
  Say each in one sentence.
- This is about the chat only. It never makes the thinking, the checks, the files, the work orders or
  the text of the game shorter, and decision cards keep what each option means (`decision-cards`).

## Fast, stable and immediate

*Always*, at every scope, in every engine and in every change, without being asked: the game does not
fail, its frames are even and inside the budget, and each press is answered on screen and in sound as
soon as possible. When they clash, that is the order. It adds no task or review: write the
code that way from the first playable build and prove it with the checks the change already runs. Read
[responsiveness](references/responsiveness.md) before you write the main loop, input, camera, audio
playback or loading, and before you change any of them.

## Roles

- **Person**: decides vision, scope, style and anything irreversible. Need not be technical.
- **Coordinator**: the agent talking to the person; orders the queue and assigns work.
- **Thread**: an agent with one goal and one *zone* (world, rendering, UI, audio, gameplay,
  assets, netcode, tools). Files every zone touches (project settings, main scene, autoload list,
  build config) are *shared*: say so before editing them.
- **Fresh agent**: a new session that did not take part and sees only the repository. Reviewing
  your own work in the same session is not an audit. Working alone, open a new session (or ask
  the person to) for audits and attacks.

## Decision points

Decision cards (`decision-cards`). One-shot or phased run: ask none; take the option the brief or
pillars imply, else the recommended one, and record it with `"auto": true`. A reviewer agent or a
bot run stands in for the person.

| Question | Options (recommended first) | Ask when |
|---|---|---|
| How carefully should each change be checked? | The level for your project size in Depth by scope (recommended: matches the risk) / lighter: no separate audit, faster but more bugs slip through / stricter: audit and attacker review on every change, slower | Before the first change in a project |
| A check still fails after two tries: stop or move on? | Record it as known debt with the phase that fixes it and keep going (recommended when players do not notice it) / block the change until it is fixed / drop the change | Before step 9 when a failure resists two attempts (see Defaults) |
| This change alters something players notice (a pillar, saves, controls): merge it? | Merge: tests and audit passed and old saves still load (recommended) / hold it until a playtest confirms it / drop it and keep the current behaviour | *Always*, at step 11 when the PR changes a pillar, a save or network format, a public interface, controls, or something irreversible |

## Workflow

Every change, from a one-line fix to a new system, follows these steps.

1. **Check it does not exist.** Search open and merged PRs and branches by task id and name.
   Read what the repository already decided (game sheet, `docs/`) before designing.
2. **Research.** What the engine already provides, what established plugins or libraries exist,
   how shipped games solve it. Write by hand only what has no good alternative; say why in the PR.
   A technique written from a paper, or a mechanic taken from one known game, goes through
   `patent-check` first.
3. **Design for the final state** of the roadmap, in the right zone and layer, with declared
   limits (max enemies, max save size, max players). Interfaces and save formats grow only by
   adding; changing them needs a new version and a migration.
4. **One small PR, one goal.** Guide: under 400 changed lines excluding tests and generated data.
   Two goals are two PRs. Branch per change. Description: what, why, how it was checked; visual
   changes include before/after captures (same seed, camera, resolution); performance changes
   include before/after numbers from [performance](references/performance.md).
5. **Tests in the same PR.** Every fixed bug leaves a test that failed before the fix. Logic goes
   in pure, engine-independent code so it can be tested headless (see `game-code-quality`).
6. **Run the fast CI locally** before opening the PR (one command, see
   [CI per engine](references/ci-per-engine.md)). A non-zero exit is never accepted unread.
7. **Audit by a fresh agent** with the [audit prompt](references/audit-prompt.md). Assume the new
   code has bugs; the auditor's job is to find them. Fixes go in separate commits; no loops.
   *Clean audit* = no unresolved correctness or security finding; the rest fixed or in debt.
8. **Attacker review** with the [attacker prompt](references/attacker-prompt.md) when the change
   parses files or network data, writes saves or settings, touches threads, netcode, mods or
   user-generated content. A finding counts only with a failing reproducer.
9. **Debt.** Debt added by the PR is fixed in it or recorded in `docs/debt.md` (what, reason,
   severity, phase that removes it); no entry, no merge. When a failing check would block a
   change the person is waiting for, ask the block-or-debt card. Check with
   `forjia run gamedev-method/check_debt.py docs/debt.md`. Cheap debt the PR touches is fixed on the way.
10. **Docs in the same PR.** README and `docs/` say only what exists and is tested.
11. **Verify** with `verify`, then merge: squash, main integrated first, fast and full CI green,
    clean audit. Ask the merge card (Decision points) only if the PR changes a pillar, a save or
    network format, a public interface, controls, or something irreversible.
12. **After merge**: delete the branch, close duplicates. If main breaks: revert first, fix after.

## Fix the class, not the case

For every bug, from code, tools or the method: reproduce with a failing test on current main →
search whether it is known → root cause (ask "why" until something changeable) → its class →
one line on why the method let it through → the strongest cheap class defence, in this order:
make it impossible by design (a type, an interface) → an automatic check (lint, CI step, generic
test, fuzzing) → a mandatory pattern the audit checks → a written rule. Then search the codebase
for the same pattern. Details and the game bug catalogue: [fix the class](references/fix-the-class.md).

A rule a machine can check is checked the same day. A new rule triggers an inventory of old code
that breaks it; each case goes to the queue.

## Defaults

| Item | Default | Source |
|---|---|---|
| PR size | < 400 changed lines excluding tests and data | common practice |
| Pillars | 2–4, in priority order, e.g. smoothness, safe saves, fun, portability | common practice |
| Frame budget | 16.7 ms at 60 fps, 33.3 ms at 30 fps; judged on the worst 1 % of frames | 1000 / fps |
| Performance runs | ≥ 10 per measurement; report fastest, mean, slowest; an improvement counts only if the worst case improves on every reference machine | common practice |
| Saves | Versioned header, migration chain, atomic write (temp file + flush + rename), previous save kept as backup | common practice |
| Engine version | Pinned in `game.yaml` and the project file; upgrades in their own PR | common practice |
| Binary assets | Git LFS; `lockable` for unmergeable engine files | `env/gitattributes/` |
| Flaky test | A bug: owner the same day; retries or longer timeouts are not fixes | common practice |
| CI failure that resists | After 2 reasonable attempts: record what, where, with which data in debt, keep the test in full CI | common practice |
| Dependencies | Latest stable release, at least 7 days old, pinned; justified in the PR | common practice |

Guarantee examples and how to test them are in [saves and guarantees](references/saves-and-guarantees.md).

## Models, effort and tokens

Working in one session (a one-shot run follows the Models table of `game-orchestrator`):

- Strongest available model, high effort: architecture, save and network formats, netcode,
  rendering and performance work, audits, attacker reviews, phase-closing decisions.
- Mid-tier model: gameplay features, UI, tools, routine fixes.
- Cheapest model that suffices: searches, reading many files, docs without design, CI watching,
  summaries, renames. Raise effort before switching model.
- Set effort on purpose: some models default below `high` (Claude Opus, Sonnet and Haiku default
  to `medium`). Code at `xhigh`, judgement at `high` or more, chores at `low`.
- The tiers by family, prices and how to set them in each host are in `docs/MODELS.md` of the
  ForjIA repository; a one-shot run follows the Models table of `game-orchestrator`.
- Subagents only for independent parallel work, wide reading, or reviews that must not anchor on
  your reasoning. Each costs tokens and loses context.
- Never read huge files whole (big scenes, logs, generated files, lockfiles): search, then read
  the range. Read the status sheet first. Do not rerun unchanged tests; after a failure rerun
  only what failed. Capture only the images you need, at the resolution you need.
- Work that needs no reasoning (CI watching, flaky-test classification, long fuzz or soak runs)
  goes to scripts; the agent reads their short reports.

## Depth by scope

| Scope | What applies |
|---|---|
| jam | *Always*: one goal per change, game runs and logs are clean (`verify`), Git with LFS, no lost work. Sheet = one-page pitch. No audits. |
| indie | Everything in the workflow; audit for every PR; attacker review for saves and file parsing; fast CI; performance on one reference machine each milestone. |
| aa | As indie, plus full CI nightly, debt reviewed every milestone, second reviewer for story and art, two reference machines (minimum and recommended spec), soak tests. |
| aaa | As aa, plus attacker review rotation weekly, phase-close review by a second adversary (another model or vendor), external playtests with a task, platform requirements tracked as guarantees. |

## Review gate

| Check | Command | Pass |
|---|---|---|
| Fast CI | the project's local CI command ([CI per engine](references/ci-per-engine.md)) | exit 0 |
| Tests exist for the change | `forjia engine test` | new tests listed, failed = 0 |
| Audit | fresh-agent audit summary in the PR | no unresolved correctness or security finding |
| Attacker (when step 8 applies) | attacker report | every finding fixed with its reproducer kept as a test |
| Debt recorded | `forjia run gamedev-method/check_debt.py docs/debt.md` | exit 0 |
| Performance (when touched) | `forjia run gamedev-method/perf_summary.py before.txt after.txt --budget-ms 16.7` | worst case not worse; within budget |
| Response (input, main loop or an action touched) | `forjia play run` on a route with a `response` step per action touched (`playthrough-bot`) | exit 0 |
| Visual (when touched) | `verify` before/after captures | images attached, same seed and camera |

## Gotchas

- **Calling a change done without running it** → no artifact → `verify` decides.
- **One PR that adds a feature and refactors** → impossible to audit → split it.
- **Auditing in the same session** → anchored on your own reasoning → fresh agent, code only.
- **Optimising from intuition** → measure ten times, change the measured bottleneck only.
- **Average FPS reported as success** → hitches hide in averages → report the worst 1 % frame time.
- **Fast on average but heavy to control** → input read after the rules, frames queued, sound
  decoded on first use → [responsiveness](references/responsiveness.md); measure with `response`.
- **CI green so it runs fine** → CI has no GPU → confirm visuals and performance on reference hardware.
- **Changing a save format in passing** → old saves break → version, migration, fixture tests, person's approval.
- **Upgrading the engine inside a feature PR** → impossible to bisect → own PR, full CI, captures compared.
- **Retrying a flaky test until green** → hides a real race → investigate the same day.
- **Asking the person technical questions** → they cannot judge → decide, explain in one sentence.

## Resources

- [audit prompt](references/audit-prompt.md): give to a fresh agent for every PR (step 7).
- [attacker prompt](references/attacker-prompt.md): saves, parsing, threads, netcode, mods (step 8).
- [CI per engine](references/ci-per-engine.md): fast and full CI for Godot, Unity, Unreal, O3DE.
- [performance](references/performance.md): how to measure and report frame times.
- [responsiveness](references/responsiveness.md): the shortest path from input to picture and sound, and
  what keeps a game stable, with the settings of each engine.
- [saves and guarantees](references/saves-and-guarantees.md): save versioning, atomic writes, guarantee tests.
- [fix the class](references/fix-the-class.md): bug protocol and the game bug class catalogue.
- [debt template](assets/debt-template.md), [PR template](assets/pr-template.md): copy into the repository.
- `scripts/perf_summary.py`: fastest/mean/slowest, worst 1 % and budget verdict from frame or run times.
- `scripts/check_debt.py`: validates `docs/debt.md` rows (what, reason, severity, phase).
- `references/skill-sources.md`: where the numbers come from; only to check or update one.

## Related skills

- `tool-setup`: Git LFS and CI tools.
