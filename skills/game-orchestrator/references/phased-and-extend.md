# Phased runs, extending a trial and polish rounds

Read this only in a phased run when `next` returns a stop, or when the person asks to extend a
trial to the full game or to polish a delivered game. Any other one-shot run never needs it.

## Phase stop

When `next` returns a task with role `orchestrator`, nothing
else is running. `set ID doing`, show the person what the phase made (captures, the build to
try, the style bible), then ask each question in its `ask` list as a decision card
(`decision-cards`), all in one prompt: "keep going as it is" first and recommended, one or two
concrete changes built from what was made, and "Other". Record each answer in
`.forjia/decisions.json` with `"phase_stop": true`, plus `"reopen": true` when `extend`
reopened the stop and its questions are asked a second time. Turn each change into a task with
`orchestrate.py add ... --feeds <a task that waits for this stop>` for every task that must
build on it, then `set ID done --note "<the answers>"` and go on. Never ask anything else, and
never ask a detail: the rest you decide and record.

## Extend a trial

Append "extended to the full game" and the date to the brief's `notes`,
then `orchestrate.py extend .forjia/plan.json --brief .forjia/brief.json --dry-run`, then
without `--dry-run`. It adds the missing levels (from the progression already written for
every level), new improvement passes (only when the trial was polished) and the store page when the brief asks for
one, and reopens only what must replay with the bigger game: scenery for the new levels,
integration, reviews, builds, and in a phased run the later phase stops, which the new
passes wait for. It also adds `completion-contract-full`: the trial closed like a demo, so
`docs/completion.json` is rewritten for the full game before anything else (`forjia flow` holds
game code until it is). Finished levels, art, music and passes stay done.

## Polish round

Only on a delivered game (`final-review` done), and only when the person asks.

1. `git tag forjia/delivered-<n>` first, so the playable game is always one step away.
2. How many passes: from their words ("a quick polish" 3, "polish it well" 8), else 3. Do not ask.
   `orchestrate.py polish .forjia/plan.json --brief .forjia/brief.json --effort quick --dry-run`,
   then without `--dry-run`. It adds the passes and the full playtest, and reopens `feature-qa`
   (now with every case), the reviews, the performance check and the builds. Levels, art and
   music stay done.
3. Each thing the person named ("the jump feels heavy") is a task before the passes:
   `orchestrate.py add ... --feeds <the first new pass>`. The passes start with the judges' notes
   (`polish` copies the plan's `polish_list` to the first pass), the flaws in `docs/debt.md` and the cases marked `later` in `docs/qa/coverage.md`.
   A task that changes the look of the game follows `changing-a-look.md` of `art-style-profiles`.
4. When the round is delivered, stop and say what changed. The person decides on another round.

## Gotchas

| Symptom | Cause | Fix |
|---|---|---|
| A phased run asks about colours, names or timings | Treating a phase stop like guided mode | Ask only the stop's `ask` list, one to three cards; decide every detail and record it |
| Extending a trial rebuilds the first level or the art | The plan was re-initialised | `orchestrate.py extend`, never `init --force`: it keeps every finished task and reopens only what must replay |
| The trial's levels do not fit the later ones | The progression covered only the trial | `level-progression` always plans every level of `content.levels`; a trial builds the first ones from it |
