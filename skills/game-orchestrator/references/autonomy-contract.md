# Autonomy contract

Contents: language, questions, decisions, soul, one game (music, sound and style), gates that name the
person, outside-world steps, tools, tokens, blockers, milestones, scope, honesty, the delivery gate,
the enforced flow.

These rules apply to every skill while `game.yaml` has `collaboration.mode: oneshot` or
`phased`. They override a skill's own "ask", "wait" or "the person confirms" steps; everything
else in the skill still applies. Every "one-shot run" in a skill means both modes.

## Language

- The chat and the cards of the kickoff and the phase stops are in the person's language.
- Every file the run writes is in English, written for an agent to read: the brief, the plan,
  `.forjia/decisions.json`, `.forjia/progress.md`, worker reports, code, comments, docs, the
  final review and `docs/one-shot-report.md`. The person's words go in as a faithful English
  translation. Text the player sees follows the game's languages (`localization`), and it is written
  in them from the first draft, with the writer's own notes on it (`dialogue-writing`): never planned
  or drafted in English and then translated.
- When the run ends, tell the person what the report says in their language, in the chat.

## Questions

- All questions are asked in the kickoff round (`gamedev-start`). The one exception is the
  phase stops of a `phased` run: only the orchestrator asks, only at a stop task of the plan,
  and only that stop's key questions (`game-orchestrator` step 3). Workers never ask.
- Outside those stops, once `.forjia/brief.json` exists, no skill, worker or orchestrator asks
  the person anything. That is why the kickoff leaves no doubt open: a brief with a choice nobody
  settled goes back to `gamedev-start` before the plan.
- What the game includes is the person's: never add a part the brief leaves out, or drop one it
  includes, because the genre, the scope or a default says so. `constraints` binds every task: skip
  a task that only makes something it rules out (an essential one gets a version without it,
  `add --replaces`). A doubt that appears later takes the reading closest to their words and goes in the report.
- A message from the person during the run is new input, not an interruption: record it in the
  brief's `notes`, update `content` and `settled` when it changes what the game includes, add the
  tasks it needs with `orchestrate.py add`, skip the ones it removes, and keep going.

## Decisions

- At a decision point: take the option the brief or the pillars already imply; otherwise the
  recommended option. A row marked *Taste* has none: decide it from the seed and the style bible,
  as `decision-cards` explains. Append it to `.forjia/decisions.json` with `"auto": true` and the reason.
- Never ask about a decision already in the log.
- The final report lists every automatic decision so the person can change any of them later.

## Soul

- The brief's `soul` (seed, core emotion, odd rule) is the person's voice in the run. Every
  creative decision follows it and `docs/style-bible.md`; when the recommended option of a card
  is generic or on the obvious list, take the option the seed explains instead, and say so in
  the reason.
- Designer, artist, audio and ui tasks pass the soul guardian as well as the reviewer; in a `jam`
  plan one agent does both checks (`game-soul`). A cliché is kept only when the guardian records it as allowed on purpose.

## One game: music, sound and style

- Music and sound are half of the game. Every game state in `docs/audio-map.json` has its music
  (title, every level, ending) unless the map gives a reasoned silence, and every event has its
  sound. No skill's depth table, scope or effort level makes music optional. Only the person can
  leave music or sound effects out, in their own words (`content.music` or `content.sfx` `false`,
  `settled` `said` or `asked`): then the plan has no such tasks, the audio map gives each state
  its silence or no events, and the gates ask for none.
- The style bible is the one direction for everything the player sees and hears: art, scenery,
  characters, effects, UI, music and sound follow its Palette, Sound, Music and Cohesion
  sections. A part that is good alone but looks or sounds like another game is redone.
- Essential tasks (`"essential": true` in the plan: the bible, art and audio direction, music,
  sound effects, the audio system, characters, scenery, HUD, menus, integration, the soul and
  cohesion review, the release build, the final review) are never cut. When one fails, a smaller
  version replaces it (`orchestrate.py add --replaces`); `orchestrate.py` refuses to skip it
  before that.
- A missing tool never removes music: `midi_song.py --synth builtin` renders with nothing
  installed, and `sfx_kit.py` makes effects and ambience the same way. AI audio models run only with
  `allowed.ai_audio: true`; when one fails, take the next source `audio_route.py` lists. Never mute or remove music or a sound to fix a bug or a frame-time problem.
- A missing tool never leaves an engine primitive on screen: in a 3D game every character and
  key object comes from a CC0 bank, a Blender or Bob script or, with nothing installed,
  `make_model.py` or `model_kit.py` (`model-sourcing`). A capsule or a cube is a prototype placeholder only, and
  the `model-map`, `model-swap` and final checks refuse a build that still shows one.

## Gates that name the person

| The skill says | In a one-shot run |
|---|---|
| The person confirms, approves or chooses a verdict | A fresh reviewer agent gives the verdict against the brief and pillars; record it with `"auto": true`. |
| Watch people play, first-time testers | Bot playthroughs with the measures in `find-the-fun` (bot mode) and `playtesting`, plus the reviewer. The report says that no person has played it yet. |
| A second reviewer, external review, milestone review | A fresh reviewer agent per task, and the `final-review` task. |
| Show the person captures or a menu | Save the captures; the reviewer checks them; the report links them. |

## Outside-world steps

Never done by the run, because they need the person's own accounts, money or signature: store
uploads and submissions, paid tools or assets, creating accounts, publishing anywhere public,
sending messages. Prepare everything (build, store text, captures, the exact command) as a task
with `"human": true`, set it to `handoff` with a note saying what the person does, and continue.
Installing tools happens only when the brief's `allowed.install_tools` is true; otherwise use
what is installed or a tool that needs no install, and record the choice.

## Tools

Every tool the run uses works without a window and without a person: engines headless or in
batch mode, Blender with `-b`, image, audio and music tools from the command line, and free
assets fetched through public APIs (`free-assets`). Nothing waits for a click. Installing an
engine that needs an account (Unity Hub, Epic Games Launcher) and signing in are one-time
preparation the person does before the run; `forjia setup plan` lists them as prerequisites.
Computer use (an agent that sees and controls the screen) is the one exception, and only when
the brief's `allowed.computer_use` is true, the host offers it and no command line, script or
MCP route exists for the step (a `forjia engine` envelope with `data.access: "computer-use"`, a
Blender or editor action with no script):

- Use it only in the engine editor, Blender and the content tools the brief names; never a
  browser, a store, a mail or chat program, a terminal or a password field.
- Capture the screen before and after; save both under `.forjia/computer-use/<task id>/`.
- Then run the same check a manual step needs (`data.verify`); the check, not the screenshot,
  decides.
- Record each use as an automatic decision with the step and the reason no command existed.
- Outside-world steps stay handoffs even with computer use.

API keys for asset services come only from environment variables listed in
`allowed.asset_keys`; never write a key to a file, a log or the report. A missing key is not a
blocker: use the sources that need none.

The one paid step a run may take is `forjia services make`, when `allowed.paid_tools` is true, the
person connected it before the run and gave a cap (`account-services`). The command stops at the cap.
Never raise the cap, connect or top up during a run: take the next source and say so in the report.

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
2. A tool or engine operation fails: use the next option from the skill's defaults or
   `recommend_engine.py`, record the switch as an automatic decision, continue.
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

## Honesty

Report what the evidence shows. A check that was not run is not passed. A gate passed by bots is
reported as passed by bots. A cut is reported as a cut.

## The delivery gate

No game is finished, packaged, uploaded or reported as QA-approved until
`python <skills>/release-checklist/scripts/delivery_gate.py --root .` exits 0, whatever the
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
