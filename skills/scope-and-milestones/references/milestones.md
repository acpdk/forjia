# Milestones and exit criteria

Contents: concept, prototype, vertical slice, alpha, beta, release, scope notes.
Each criterion names the artifact that proves it. Adapt the wording to the game; keep it checkable.
In a one-shot or phased run each milestone closes when the plan finishes a phase, so its criteria ask
only for what the tasks up to that phase make: concept after `design`, prototype after `fun-gate`,
vertical slice after `production`, alpha after `systems` (its `integration` task plays the game from
the title to the ending), beta after `polish`, release after `release`.

## Concept

- One-page pitch: what, for whom, why now (`game.yaml` pitch filled). *Artifact: pitch file.*
- Pillars confirmed by the person (indie+: game sheet passes `check_sheet.py`).
- Scope tier, targets and engine chosen; `forjia project validate` passes.
- Top 5 risks named with the milestone that retires each.
- Empty engine project opens headless without errors (`verify`).

## Prototype

- The core verb is playable in greybox (boxes, default fonts), within the timebox.
- The biggest design risk has a keep / kill / retune decision written (upstream `prototype-fast`
  `BRIEF.md`).
- At least one playtest with someone who did not build it; notes saved.
- The fun gate passes: `python <skills>/find-the-fun/scripts/check_fun_gate.py
  .forjia/fun-gate.json --require-passed` exits 0 (jam: unless the person chose to skip it).
- Code that will survive is identified; throwaway code stays in `prototypes/`.

## Vertical slice

- One short section (common practice: 5–15 minutes of play) at final quality in every
  discipline the game uses: art, animation, audio, UI, narrative, level design, VFX.
- Every asset went through the real pipeline (source → `forjia export` → engine) and passes
  `forjia asset check --strict`.
- Performance within budget on reference hardware: `perf_summary.py` over 10 runs.
- Saves work and their guarantees have tests (if the game saves).
- Cost per minute of content measured (hours per asset type, per level minute) and the full
  production estimate derived from it. *Artifact: estimate in `docs/milestones.md`.*
- Playtest with people outside the project (a one-shot run: bot runs and a fresh reviewer); the
  core loop is understood without help.

## Alpha

- Feature complete: every system in the GDD is in the game; anything not in is cut on record.
- The whole game is playable start to end, placeholders allowed (asset list states show it).
- No critical debt (`check_debt.py --closing alpha`).
- Full CI green; builds for every target produced by `forjia engine build`.

## Beta

- Content complete: every asset in the asset list is `verified`; no placeholders.
- Only bug fixing, tuning, localisation, accessibility and certification work remain.
- Soak test passes (memory stable); worst 1 % frame time within budget on minimum hardware.
- Localisation strings complete for each launch language (`localization`).
- Accessibility basic tier done (`accessibility`).
- External playtests (aa/aaa: larger groups) with tracked issues.

## Release

- `release-checklist` passes for every target platform.
- No high or critical debt open (`check_debt.py --closing release`).
- Store pages handed to `steam-publish` / `itch-publish`; console certification passed when targeted.
- The person played the release build on their own hardware and approved it.

## Scope notes

- jam: concept and prototype collapse into the first hours; release is the submission.
- aa/aaa: add production sub-milestones between vertical slice and alpha (for example one per
  region or act), each with content counts and quality bars.
