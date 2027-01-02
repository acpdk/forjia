# Run rules

Contents: tokens, blockers, milestones, scope, the delivery gate, the enforced flow.

What the orchestrator of a one-shot or phased run does beside the autonomy contract. Workers do not
read this file: their part is in the contract and in the role briefs.

## Tokens

The brief's `budget` (`max`, `balanced`, `min`) sets each role's model and effort and a token
allowance per task (`forjia tokens report`). Every worker reads through the map, the digests
and reduced captures (roles, Every worker), so a run spends on decisions, not on raw output.

- `warn` (80% of a phase's allowance): nothing changes but stricter reading: no `--full`, no
  raw logs, no full-size captures unless a digest points at a line or a detail.
- `over`: for the rest of that phase, artist, audio, ui, qa and reviewer tasks that are not
  essential run one tier lower (strong to fast, fast to cheap) at the same effort. Designer,
  programmer, guardian, reader, essential tasks, a task that writes what characters say with its
  judges, and the last review round never move down. Record it
  in `.forjia/decisions.json` with `"auto": true`.
- Tokens never stop the run, cut a task or skip a review: a game finished over budget is
  reported as over budget, with the phase and the tasks that spent most.

## Blockers

1. A task fails review `max_attempts` times: split it into smaller tasks or simplify it
   (`orchestrate.py add --replaces`), mark the original `skipped` with the reason, continue. An
   essential task is always replaced this way, never cut.
2. A tool or engine operation fails: use the next option from the skill's defaults, record the switch
   as an automatic decision, continue. Never switch the engine: only the person changes it.
3. Something needs the person and has no workaround: make it a `handoff` task and continue with
   everything that does not depend on it.
4. Stop only when no task can make progress at all; then write the report with the exact blocker
   and what the person can do about it.

## Milestones

Milestones are checkpoints, never pauses. When `orchestrate.py status` reports a new
`milestone_reached`, run `scope-and-milestones/scripts/set_milestone.py` to move `game.yaml`,
commit, and continue with the next phase in the same run.

## Scope

Every scope runs every phase from setup to release. A larger scope means more tasks (more
levels, more content, more checks), so the run takes longer; it never means stopping after a
milestone. The first delivery is complete and playable, not perfect: improvement passes run
before it only with the brief's `polish: now`, else in a polish round the person asks for.

## The delivery gate

No game is finished, packaged, uploaded or reported as QA-approved until
`forjia run release-checklist/delivery_gate.py --root .` exits 0, whatever the
mode, scope or effort, and also outside a one-shot run:

- `docs/qa/coverage.md`, written by `feature-qa`'s `qa_cases.py check --report`, with every case
  of the plan generated from `docs/mechanics.json` and `docs/menu-flow.json` green (the first,
  playable delivery may leave mechanic limits, combinations and rapid input `later`);
- music the bot heard at the game's real output (the bridge's `audio_out` measure: at least
  8 s of sound in a row) and every state's cue in the bot logs;
- the end reached: `docs/completion.json` covers what the person asked for and the bot played
  from the title through the climax to the ending (`game-completion`, `check_completion.py
  play`). Never lower a full game to a demo to finish sooner;
- depth in play: every progression step, variation and choice of `docs/core-loop.json` met by
  the bot, and the loop repeated (`fun-review`, `fun_review.py depth`);
- the known errors: `docs/design-review.json` answers each one this game can have, and the full
  bot runs keep the play rules (`fun_review.py play`), except an error accepted with its reason;
- the plan done: every other task finished and accepted by its judges, in a tech demo too, whose
  `look-and-sound` task reviews what is seen and heard. A game with a brief and no plan fails;
- `CREDITS.md` at the root and inside every build.

Never write your own check script, route goals or pass file (`tools/check.js`,
`.forjia/qa.json`) and call the game approved: the gate ignores them. `orchestrate.py` refuses
`final-review` done and its report says "blocked" while the gate fails; `ship_check.py` fails
every build. A failure becomes fix tasks, never a waiver.

## The enforced flow

`forjia flow next` (or the `flow_next` MCP tool) names the one step to do now, checked from the
game's files: kickoff, plan, design, fun gate, every level played, depth, ending, delivery, finished.
Run it before the first task and after every checkpoint. `forjia install` adds hooks to Claude
Code, Codex, Gemini CLI and Cursor that enforce it for any model: game code is refused until the
design passes, the run cannot end while a stage fails (after three stops with no change it may,
to tell the person what blocks it), and the coverage report, the bot runs and the flow's own
files are refused to file tools. A refusal names the stage and what to do; do that, never work
around it. Only the person turns the flow off (`forjia flow off`, in their own terminal).

## One request

A program such as ForjIA Editor sends each message of the person as a request of its own; the
flow's text says so when it does. Then the run goes on only when the person says to continue it:

1. A question: answer it. Change nothing.
2. A change: record what it decides (`decision-cards`) and judge it (`viability-check`). Add it to
   the plan with `orchestrate.py add`, and `--feeds` for each unfinished task that must build on it.
   Take that task alone to `done`, with its worker and its judges. Without a plan, build it with the
   skills that `gamedev-router` names.
3. When the change breaks a finished task's check or needs a stage that has not passed, say which
   one. Repair what the change itself broke; leave the rest to the run.
4. "Polish it" and "extend to the full game" are requests too: make the plan's new tasks, start
   them, and say that "continue" finishes them if the turn ends before they do.
5. Say the result and stop. Start no other task of the plan.
