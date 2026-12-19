---
name: verify
description: >
  Runs the shared verification loop that ends every piece of game work: capture a screenshot,
  read the engine logs, check assets, compare against budgets and run the tests, then report
  the result from the artifacts in plain language. Use after any change to a scene, script,
  asset or build, or when the user asks "does it work?", "check it" or "is it done?". Not for
  craft-specific review gates such as loudness or silhouettes (use the craft skill) or release
  sign-off (use release-checklist).
---

# Verify

Prove that a change works with files a person can open, then say so in plain words. Every ForjIA
skill ends here. The outcome is a short report backed by artifacts (a PNG, a log, a JSON
envelope, a test result), never by the model's belief that the change should work.

## When to use

- At the end of every task that changed the game: code, scene, asset, settings, build.
- When the user asks whether something works, or a previous step reported success without proof.
- Before telling the user a milestone, feature or fix is done.

**Not this skill:** discipline review gates (`forjia review loudness|mesh|texture|narrative-graph|silhouettes`
inside each craft skill), the full ship list (`release-checklist`), planning what to test
(`gamedev-method`).

## Inputs

- `game.yaml` (engine, budgets, milestone). Validate it first: `forjia project validate`.
- What changed in this task: files touched, scenes affected, assets added.
- The project's test suite location if one exists (Godot `tests/`, Unity `Assets/Tests`, Unreal automation tests).
- `.forjia/decisions.json`: choices already taken. Ask nothing technical; ask only the cards in
  Decision points.

## Decision points

Ask each as a decision card (`decision-cards`): the options below, recommended first, and always a
free "Other" option.

In a one-shot run (`collaboration.mode: oneshot` or `phased`) ask none of these: take the option the
brief or the pillars imply, else the recommended one, and record it with `"auto": true`.
Any step that waits on the person (a confirmation, a listen or play test, a second
reviewer) is done by a fresh reviewer agent or a bot run instead (autonomy contract in
`game-orchestrator`).

| Question | Options (recommended first) | Ask when |
|---|---|---|
| A check failed and the fix is outside this task: hold the task or accept it as known debt? | Keep the task open and fix it now (recommended) / call the rest done and record the failure in `docs/debt.md` (only if players will not notice it) / undo the change | *Always*, at step 9 when the summary exits 1 |
| A warning is left that this task cannot fix: what now? | Note it in the report and in debt with its reason (recommended when play is not affected) / fix it now, even if the task grows | At step 5 |
| The change is over budget (speed, memory or size): what now? | Optimise before calling it done (recommended) / raise the budget in `game.yaml` with `performance-budgets` / cut or simplify the new content | At step 7 when `data.problems` is not empty |
| Can you play the build on your own computer to confirm it? | Yes, now (recommended: only your machine shows real visuals and speed) / later: the report marks it unconfirmed | At step 10 for visual or performance changes checked without a GPU |

## Workflow

Save every envelope to `.forjia/verify/` so the report is built from files.

1. **Prepare.** `mkdir -p .forjia/verify`. Note the time so logs can be filtered with `--since`.
2. **Run.** `forjia engine run --scene SCENE --seconds 10 > .forjia/verify/01-run.json`.
   A run that exits with exceptions fails here; do not continue to capture.
3. **Capture.** `forjia engine capture --scene SCENE --camera CAMERA --resolution 1280x720 --out .forjia/verify/after.png > .forjia/verify/02-capture.json`.
   For visual changes also capture the *before* state on the previous commit with the same scene,
   camera, seed and resolution (see [visual capture](references/visual-capture.md)).
4. **Look at the PNG.** `forjia shot reduce .forjia/verify/after.png --out .forjia/verify/small`
   writes a small copy (and flags a flat single-colour frame); open that copy and describe what
   you see in one sentence. A blank, black or magenta image is a failure even when the envelope
   says `ok`. Open the full-size PNG only to judge fine detail: text, textures, pixel art.
5. **Logs.** `forjia engine logs --since 30m > .forjia/verify/03-logs.json`, then
   `forjia digest log <data.log>` for each distinct error and warning with its count and line.
   Any error fails; every warning is either fixed or listed in the report with its reason (ask
   the warning card when the fix is outside this task).
6. **Assets.** For new or changed assets: `forjia cache run assets --input PATH -- forjia asset
   check PATH... --strict > .forjia/verify/04-assets.json` (add `--budget KEY` for a hero
   mesh); an unchanged folder that passed before is not checked again.
7. **Budget.** `forjia budget > .forjia/verify/05-budget.json`. Add `--build PATH` after a build.
   On a budget problem, ask the over-budget card.
8. **Tests.** `forjia engine test > .forjia/verify/06-test.json`. When the runner writes a
   JUnit, NUnit or Unreal report, `forjia digest tests REPORT` gives the counts and each failure
   with its file and line. A change to logic without a test is not done (see `gamedev-method`).
9. **Summarise.** `python scripts/summarize_envelopes.py .forjia/verify/*.json --require-artifacts`.
   Exit 0 means every step passed and every file named in the envelopes exists. On exit 1 with a
   fix outside this task, ask the block-or-debt card.
10. **Report** to the user with the template in [report template](assets/report-template.md).
    For visual or performance changes checked without a GPU, ask the play-it-yourself card.

Skip a step only when it cannot apply (no assets changed → skip 6) and say which step was
skipped and why.

## Reading forjia envelopes

Every `forjia` command prints one JSON object:
`{"ok": bool, "summary": str, "data": {...}, "warnings": [...], "next": str|null}`.

| Exit code | Meaning | What to do |
|---|---|---|
| 0 | `ok: true` | Read `warnings` anyway; repeat `summary` to the user if useful |
| 1 | The check found problems or the operation failed | Read `data.problems`; fix the cause, rerun only the failed step |
| 2 | Bad input (missing file, wrong project) | Fix the command, not the game |
| 3 | A required tool is missing | `data.missing_tool` and `data.install` say what; go to `tool-setup` |

- `data.log` points to the full log. Search it for `ERROR`, `SCRIPT ERROR`, `Exception` or
  `Error:`; never read a huge log whole.
- `next` is a suggestion, not an order. Follow it when it matches the task.
- An envelope with `"summary": "Internal error: ..."` is a toolkit bug: report the command and
  continue with the manual check for that step.

## Defaults

| Item | Default | Source |
|---|---|---|
| Capture resolution | 1280x720, same camera and seed before and after | `forjia engine capture` default |
| Run length for a smoke run | 10 s | common practice |
| Log window | since the start of the task (`--since 30m` if unknown) | common practice |
| Frame budget | 16.7 ms at 60 fps, 33.3 ms at 30 fps (1000 / fps) | arithmetic |
| Performance numbers | at least 10 runs; report fastest, mean, slowest; judge the worst | `gamedev-method` |
| Assets | `--strict` (warnings count as problems) | `forjia asset check` |

## Depth by scope

| Scope | What runs |
|---|---|
| jam | Run, capture, logs. Play it. Tests only for code that already has them. |
| indie | All nine steps on every change; before/after capture for visual changes. |
| aa | All steps, plus the CI pipeline must be green; performance on the reference hardware each milestone. |
| aaa | All steps in CI on every change, soak runs (long sessions, memory stable), capture comparisons stored per build. |

## Review gate

| Check | Command | Pass |
|---|---|---|
| Game runs | `forjia engine run --seconds 10` | exit 0, no exceptions in the log |
| Image exists and shows the change | `forjia engine capture ...` | PNG exists, non-blank, and your one-line description matches the intended change |
| Logs clean | `forjia engine logs --since 30m` | zero errors; warnings explained |
| Assets valid | `forjia asset check PATH --strict` | exit 0 |
| Within budget | `forjia budget` | `data.problems` empty |
| Tests pass | `forjia engine test` | exit 0, failed = 0 |
| Report backed by files | `python scripts/summarize_envelopes.py .forjia/verify/*.json --require-artifacts` | exit 0 |

## Gotchas

- **Saying "done" after writing code** → nothing was run → run steps 2–9; the summary script decides.
- **Envelope `ok` but the PNG is black** → camera not current, scene not loaded, or headless renderer
  without GPU → open the PNG every time; on CI without a GPU, say the visual check needs the user's machine.
- **Tests pass because none ran** → `failed = 0` and `passed = 0` → treat zero tests as a failure for logic changes.
- **Rerunning everything after one failure** → wastes time and tokens → rerun only the failed step.
- **Reading the whole log** → huge context cost → `forjia digest log FILE`, then read only the
  lines it names; `--full` lists every line number when a count looks wrong.
- **Looking at full-size captures every step** → each costs thousands of tokens → `forjia shot
  reduce` sends small copies and skips frames that did not change.
- **Exit 3 treated as a game bug** → a tool is missing → hand to `tool-setup`; do not rewrite game code.
- **"Works on my machine" for performance** → CI has no GPU → performance and visuals are confirmed
  on the reference hardware from the game sheet; say when that has not happened yet.
- **Flaky test passes on retry** → it is still a bug → record it and investigate (see `gamedev-method`).

## Explain to the user

"I ran the game, took a screenshot, read the error log, checked the new files and ran the tests.
Everything passed: here is the picture. One warning remains, about X; it does not affect play and
I noted it for later." If something failed: say what the player would notice, what you will do,
and that nothing is called finished until the check passes.

## Resources

- [visual capture](references/visual-capture.md): read when a change is visual or you need
  before/after images, or when capture fails headless.
- [report template](assets/report-template.md): copy for every report to the user.
- `forjia digest log|tests`, `forjia shot reduce`, `forjia cache run`: the token-saving tools
  used at steps 4–8 (`docs/TOOLKIT.md` in the ForjIA repository lists every option).
- `scripts/summarize_envelopes.py`: run at step 9. `--help`, `--json`, exits 0 pass / 1 fail / 2 bad input.

## Related skills

- `gamedev-method`: what must be tested, audits, performance method.
- `tool-setup`: missing tools (exit 3).
- `release-checklist`: the full sign-off before shipping.
- `playthrough-bot`: a bot plays a level through its controls and proves it can be finished.
- `visual-review`: captures judged against the concept art and the style bible.
- Engine skills (`engine-godot`, `engine-unity`, `engine-unreal`, `engine-o3de`,
  `engine-cryengine`, `engine-threejs`): how each contract operation is implemented and its
  manual fallback.
- `decision-cards`: how every question here is asked.

## Sources

- ForjIA engine contract and envelope: `docs/ENGINE-CONTRACT.md`, `docs/TOOLKIT.md` in this repository.
- Godot command line (`--headless`, `--quit-after`): https://docs.godotengine.org/en/stable/tutorials/editor/command_line_tutorial.html
- Unity command-line arguments (`-batchmode`, `-runTests`, `-logFile`): https://docs.unity3d.com/Manual/EditorCommandLineArguments.html
- Unreal automation test framework: https://dev.epicgames.com/documentation/en-us/unreal-engine/automation-test-framework-in-unreal-engine
- Last verified: 2026-12.
