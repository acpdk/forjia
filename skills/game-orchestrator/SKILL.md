---
name: game-orchestrator
description: >
  Runs a whole game from brief to release build, with no stops for the person (one shot) or a
  few key cards at the end of each phase (phased): turns .forjia/brief.json into a phased task plan, sends each task to a role subagent with the files
  it owns, verifies it, has a fresh reviewer and a soul guardian accept or return it,
  checkpoints and resumes on its own, and ends with a report. Use after the kickoff in
  gamedev-start, for "make the whole game", "continue the run", resuming, "extend to the full
  game" after a trial of one level or a few, or "polish it" after a delivery.
  Not for one change in a guided project (use gamedev-router) or the kickoff questions (use
  gamedev-start).
---

# Game orchestrator

Take a finished kickoff (a validated `game.yaml` with `collaboration.mode: oneshot` or `phased`
and a checked `.forjia/brief.json`) to a released, verified game. In one shot you ask the person
nothing more; in a phased run you stop only at the phase stops of the plan and ask their key
cards, nothing else. The brief's `reach` says how much to build now: the full game, or a finished
trial of one level or a few whose whole design is written so it grows later without rework. You
plan, dispatch, verify and decide; role workers build; fresh reviewers judge, and a soul guardian
rejects anything generic, so the game keeps the person's seed (`game-soul`). The brief's
`deliverable` says what was asked: a full game and a demo get the whole plan, a tech demo or a
prototype a short one with no levels, story or music, and no guardian when it has no soul. The outcome is every
task in `.forjia/plan.json` finished, release builds that start, `docs/final-review.md` with
evidence for each acceptance criterion, and `docs/one-shot-report.md` for the person.

The plan is as long as the game is big. A `jam` game gets a short one: tasks that overlap are
joined, so something can be played after three steps, and one agent judges each task. A joined task
keeps every check of its parts. Larger scopes get one task per subject and both judges.

## When to use

- `gamedev-start` finished a one-shot kickoff and handed over.
- `game.yaml` has `collaboration.mode: oneshot` or `phased` and `.forjia/plan.json` has
  unfinished tasks (a new session, a crash, "continue", "keep going"): resume.
- A finished trial (`reach` `one-level` or `few-levels`) and the person says "extend to the full
  game": step 10.
- A delivered game and the person says "polish it", "improve it" or "one more pass": step 11.
- The person asks to build the whole game from an existing brief.

**Not this skill:** the kickoff questions and the brief (`gamedev-start`); one change in a guided
project (`gamedev-router`); a single test of one mechanic (`prototype-fast`).

## Inputs

- `game.yaml` (`forjia project validate` must pass) and `.forjia/brief.json`
  ([brief format](references/brief-format.md)).
- `.forjia/plan.json` and `.forjia/progress.md` when resuming.
- `.forjia/decisions.json`: every kickoff answer and every automatic decision.
- The brief's `platform`: the devices (PC, mobile) and screens the whole game is designed for;
  `platform-plan` turns it into `docs/platform.json`, which every later task builds to.
- [The autonomy contract](references/autonomy-contract.md): the rules every skill follows in a
  one-shot run. Read it before the first task and give it to every worker.
- Decide yourself and record: worker count, task splits, replans, tool fallbacks, when an `ultra`
  run adds passes.

## First delivery and polish

The first delivery is a complete, playable game, not a perfect one: every level, menu, sound,
the music and the ending work, each proven once. A part the person left out (`content` in the
brief, music included) is never asked for by QA. Improvement passes and the finer QA (mechanics
at their limits, combinations, rapid input, one replay per device) wait for a polish round the
person asks for, unless the brief says `polish: now`. In the first delivery:

- A case is played once, in `feature-qa`. After a fix, replay only the cases that failed and the
  cases of the mechanic or screen you changed, never the whole plan.
- A case that still fails after two fixes is not tried a third time: make the feature simpler,
  or remove it from the game and its design file when it is not a core mechanic.
- A flaw that does not stop the person from playing to the end goes to `docs/debt.md`
  (phase `post-release`) for the polish round. It never becomes a fix task.

## Decision points

This skill runs after the person answered every question at kickoff. In a one-shot run it asks
none. The table's last row is the only one ever asked, and only in a phased run; every other one it answers itself with the
recommended option and records with `"auto": true` (`decision-cards`).

| Question | Options (recommended first) | Ask when |
|---|---|---|
| A task failed review at the plan's `max_attempts` (4, 3 or 2 by budget): what now? | split it into smaller tasks / simplify it to the smallest version that meets the brief / cut it and record the cut (never an essential task: the fun gate, a level, music, sound, art, integration) | Never asked: decided at step 6 and listed in the report |
| A phase spent its token allowance (`forjia tokens report` says `over`): what now? | keep going with the Tokens rule of the autonomy contract (digests only, one tier lower for the roles it allows) / keep going unchanged and report it | Never asked: decided at step 7 and listed in the report |
| Keep adding improvement passes in an ultra run? | add one more pass while the last two found real gains / stop when two passes in a row found nothing worth changing | Never asked: decided at step 8 |
| A phase stop's key questions (the `ask` list of an `ask-*` task: direction after design, the prototype's feel, the whole game playable, the polished build) | keep going as it is / change one thing, in their words / Other | Only in a phased run, at step 3 when `next` returns the stop; one to three cards, never a detail |

## Workflow

1. **Check the start.** `forjia project validate`, then
   `python scripts/orchestrate.py check-brief .forjia/brief.json`. A problem goes back to
   `gamedev-start`, the only place that asks the person.
2. **Plan or resume.** No plan: `python scripts/orchestrate.py init --brief .forjia/brief.json
   --out .forjia/plan.json` ([plan format](references/plan-format.md)), then skip each task that only
   makes something the brief's `constraints` rule out, with their words as the note. A plan exists: run
   `orchestrate.py status .forjia/plan.json`, set each `doing` task back to `todo` (its worker
   ended with the session) and send each `review` task to a fresh reviewer again; never set a
   `review` task to `todo` on resume, which would count a review round. Never re-init over a
   plan.
3. **Fill the free slots.** `orchestrate.py next .forjia/plan.json --max 4 --json`. It returns
   only tasks whose owned paths overlap nothing running, longest remaining chain first, and
   counts only workers building (`doing`): a task in review keeps its paths but frees its slot.
   Never wait for a whole batch: call `next` again every time a worker or a judge returns, and
   start what it gives. When the host's calls return only together, when the last worker ends, add
   `--together`: it groups tasks of similar length, because a batch lasts as long as its slowest
   one; never put a long search or simulation beside short tasks. Use `--max 1` when the host has
   no subagents.
   **Early start.** The `early` list of `next` names tasks that wait only for judges: everything they
   build on is in review. With a free slot, `set ID doing --early` starts one, so a review does not
   hold up the work that joins its parts. Its `done` is refused until all it depends on is accepted;
   if one of those goes back, the plan notes it, drops the verdicts given so far and you tell the
   worker. Do not start early on work you expect to come back.
   **Phase stop (phased only).** When `next` returns a task with role `orchestrator`, follow
   [phased runs and extending](references/phased-and-extend.md), Phase stop.
4. **Dispatch.** For each task `set ID doing`, then start its role worker as a subagent, all of
   them in one message so they run at once. Never build a task in your own session while the
   host has a subagent tool: that runs the plan one task at a time and fills your context.
   - Claude Code: the agent `game-<role>` (`forjia:game-<role>` from the plugin) through the
     Agent tool.
   - OpenCode: the subagent `game-<role>` that `forjia install` writes to
     `~/.config/opencode/agents/`. V1: the `task` tool, one call per task, all in the same
     message, with `subagent_type: "game-<role>"`; the calls return together when the last
     worker ends, so put every task and every waiting review in that message, and give fixes to
     the same worker with its `task_id`. V2: the `subagent` tool, which returns at once; a
     `<subagent>` message arrives when each worker ends, so go back to step 3 meanwhile.
   - Codex: the custom agent `game-<role>` in `~/.codex/agents/`, spawned by name.
   - Gemini CLI: the subagent tool `game-<role>` from `~/.gemini/agents/`.
   - Any other host, or `game-<role>` missing: the host's general subagent, with the "Every
     worker" and role sections of [roles](references/roles.md) as its prompt.
   - Only a host with no subagent tool at all runs the task in the main session, with `--max 1`;
     record that as an automatic decision.
   Before each dispatch run `forjia map` (incremental, seconds) so `.forjia/map.json` is
   current. Give the worker the text of `orchestrate.py order PLAN ID --host <host>` and the path
   of the autonomy contract, nothing else. The order fits its steps to the model: open for a
   strong tier, closed for a cheap one, one level more closed after a review's `fix`. Pass
   `--tier` instead when you chose the worker's tier yourself (a phase over its tokens,
   OpenCode with an id per tier); leave both out when you do not know the model.
   Each role's model and effort come from the brief's token `budget` (`max`, `balanced`,
   `min`) and the Models table of [roles](references/roles.md): `orchestrate.py models PLAN
   --host <host>` prints them, with the last round's escalation. Claude Code takes them on the
   Agent call; in Codex, Gemini CLI and OpenCode the agent file wins, so run `forjia install
   --agents <host> --budget <budget> --no-mcp` once before the first dispatch (details and the
   last round in [roles](references/roles.md), Models).
5. **Verify.** `set ID review`. The plan checks the worker's report, the owned paths, the
   evidence, the code size and every `accept` command it can run; it records the decisions and
   copies each request to the notes of every waiting task it names. A request about a file whose
   owner has finished goes to `integration` with the right to change it: that task puts every
   finished asset into the game. A warning lists every name
   that reached no task: `orchestrate.py add` one for it, or drop it with your reason. When a
   worker cannot finish without one file outside its paths and no running task owns it, let it on the record:
   `orchestrate.py grant PLAN ID PATH --note "<why>"`. When it
   refuses, the task stays `doing`: send the printed problems to the same worker. A task that writes
   what characters say (`dialogue`, `cinematics`, the joined `scenes`) also stays until its **cold
   read** is clean: start a fresh `game-reader` whose whole prompt is the text of `orchestrate.py order
   PLAN ID --for reader`, never this session or the worker, and record its JSON as it came with
   `verdict PLAN ID --by reader`. Add no story and no hint: it answers for a player, who has neither.
   What it did not follow goes to the same worker, and the new text to a new reader. Read its
   warnings: a file changed outside the task's paths belongs to another running task or to the
   person, or goes back.
6. **Review.** Start a fresh `game-reviewer` subagent (never the worker that built it) with the text of
   `orchestrate.py order PLAN ID --for reviewer`. `set ID review` names the judges of the round. A
   creative task (designer, artist, audio, ui, and `soul-review`) also has a fresh `game-guardian`:
   start both in the same message, so they judge at once. In a `jam` plan each task has one
   judge, who does both checks: the guardian on a creative task, the reviewer on the others. A
   judge gets the text of `order PLAN ID --for <judge>` and nothing else: on a first round the
   guardian's leaves out the notes, because it writes its own list before it reads anyone's. When the
   host leaves you one agent for both judges, give it the guardian's order first and the reviewer's
   only after its `blind.md` exists. Go back to step 3 while they judge. Record each answer as it came:
   `orchestrate.py verdict PLAN ID --by reviewer` (or `guardian`) with its JSON on stdin. Never
   write a verdict yourself, nor a score in `.forjia/fun/review.json`. In Claude Code and Codex the
   flow hook keeps what each `game-reviewer` and `game-guardian` answers: `verdict` records that
   answer, not your text, and refuses one nobody gave. Elsewhere it is recorded as unproven, and the
   delivery gate and the report say so. Add each cliché id in the guardian's `allowed` to the bible's
   "Allowed on purpose" section with its reason. The command names the next step: `set ID done`,
   which is refused until every judge accepted this round and every `accept` command passes, or
   `set ID todo`, which hands their blockers to the next worker; the next round is judged only on
   those, by the judges that raised them. A judge sends a task back only for a blocker (the game
   breaks, cannot be finished, breaks what the person asked, a player would notice, an `accept`
   line is not true); its `notes` stay in the plan's `polish_list` and never become a fix task. A guardian `fix` on
   `soul-review` names files other tasks own: for each, `orchestrate.py add` a fix task with that
   task's role and owned paths and `--feeds soul-review`, then `set soul-review todo`. A task that reaches
   `failed`: add its split or simplified version with
   `orchestrate.py add .forjia/plan.json --task '<json>' --replaces ID` (everything that waited
   for ID now also waits for the new task), then `set ID skipped --note "<replaced by ...>"`.
   A worker result `blocked` is handled the same way. `set ID todo` on a `failed` task resets its
   review rounds. An essential task (the fun gate, a level, music, sound, art, integration...) is never cut: `set ID
   skipped` is refused until a smaller version replaces it, and that version is essential too.
7. **Checkpoint.** Run `forjia flow next` before the first dispatch and at every checkpoint:
   it checks the game's files and names the stage the run is really at; a stage the plan marks
   done but the flow still fails becomes fix tasks. Each time a worker, reviewer or guardian returns, record what it spent:
   `forjia tokens add --task ID --role ROLE --input N --output N --cache-read N --cache-write N`
   from the report's `usage` or the host's own figure (Claude Code shows it on the Agent
   result), else `--estimate-from` the prompt and report files. Each time a task reaches
   `done`, `skipped` or `handoff`: `forjia tokens report`, and on a phase `over` apply the
   Tokens rule of the [autonomy contract](references/autonomy-contract.md); then
   `orchestrate.py status .forjia/plan.json --progress .forjia/progress.md`, then commit only
   that task's owned paths, the shared ledgers and `.forjia/` with message `checkpoint: <task id>`, since other
   workers are still writing theirs (a task with no `owns` ran alone: commit everything). When
   `milestone_reached` is past the milestone in `game.yaml`, run
   `python <skills>/scope-and-milestones/scripts/set_milestone.py --to NEXT` one step at a time
   until `game.yaml` matches, where
   `<skills>` is the folder that holds this skill's folder. When `status` lists a phase in
   `finished_phases` for the first time, tag it: `git tag forjia/phase-<phase>`, and save
   `forjia tokens report > .forjia/checkpoints/<phase>-tokens.json`; a later session can go
   back to that tag. Keep going from step 3 until `next` says the plan is complete.
8. **Phase rules.** `fun-gate`: `find-the-fun` in bot mode; it owns no paths, so it runs alone
   and each round's one change may touch the core code and `docs/mechanics.json`; a `kill`
   verdict replans the prototype and the production tasks around the lesson, it never ends the
   run. `level-progression` plans every level of the whole game, also in a trial, and runs before every `level` task, so levels built in parallel share
   one plan of mechanics and difficulty; a level that needs another mechanic or difficulty asks
   for it in `requests`, never changes the progression itself. `polish` (only with `polish: now` or in a polish
   round): each pass follows `game-loop` (play, pick the weakest moment, change one thing, replay) and
   must keep every cue and sound (`check_audio_map.py play` on its replay); two
   passes in a row that the reviewer finds not worth keeping end the passes early (mark the rest
   `skipped`); in `ultra` add passes while they still pay off, each with
   `--feeds full-playtest` and depending on the last pass. `platform-plan` runs before
   `mechanics` and `hud`, so rules, levels and screens are designed per device from the start;
   a brief with a mobile profile adds `touch-controls` and `mobile-lifecycle`, and
   `platform-review` proves every screen at every resolution of every profile before the final
   review. A mobile profile is never the PC game with buttons added: a reviewer returns any
   task that ignores `docs/platform.json`. `human` tasks: the worker prepares
   everything, then `set ID handoff --note "<what the person does>"` instead of the review.
9. **Finish.** `final-review` reaches `done` only when release-checklist's
   `delivery_gate.py` passes (`orchestrate.py set` runs it: feature-qa coverage all green,
   music the bot heard, the ending reached, CREDITS in the root and the builds); a failure becomes fix tasks with
   `--feeds final-review`. Then run `orchestrate.py report .forjia/plan.json --brief
   .forjia/brief.json --out docs/one-shot-report.md` (it exits 1 and says "blocked" while the
   gate fails), commit, and tell the person with Explain to the user. After a trial, add that the whole game is designed and "extend to the
   full game" continues from there. After a playable delivery, say that it can be played now
   and that "polish it" starts a short round of improvements.
10. **Extend a trial.** Follow [phased runs and extending](references/phased-and-extend.md),
    Extend a trial, then continue from step 3.
11. **Polish round.** Follow [phased runs, extending and polish](references/phased-and-extend.md),
    Polish round, then continue from step 3. Only when the person asks: never start one yourself.

## Defaults

| Item | Default | Source |
|---|---|---|
| Workers building at once | 4; 1 without subagents; reviews and guardians run on top | common practice |
| Model and effort per role | the Models table in [roles](references/roles.md) | Claude Code subagent docs (aliases, effort order); Anthropic's effort guidance for the current families (`xhigh` for coding and agentic work, `high` as the floor for judgement), checked 2026-12 |
| Review rounds before a task fails | 3 | common practice |
| One search for numbers by bots or simulation | jam 200 runs or 10 min, indie 1,000 or 30, aa 3,000 or 60, aaa 10,000 or 120, whichever ends first; each order says it | common practice |
| First delivery | playable: no improvement passes, each QA case played once; `polish: now` runs the passes first | common practice |
| Polish round | 3 passes (`quick`), then deliver again; repeat as often as the person asks | common practice |
| Improvement passes | quick 3, arcade 8, overdrive 16, insane 32, ultra 32 then open-ended | `game-loop` effort table |
| Effort by scope when the person did not choose | jam arcade, indie overdrive, aa insane, aaa ultra | common practice |
| Levels when the brief has no number | jam 1, indie 5, aa 12, aaa 30 | common practice |
| Mode when the brief has none | `oneshot`: no stops after the kickoff | the kickoff's recommended option |
| Phase stops in a phased run | after design, after the fun gate, after production and systems, after polish; one to three key cards each | common practice |
| Reach | `full`; `one-level` builds level 1, `few-levels` the first 3; both design every level and build every system, the art, music and polish, so the trial is a finished game | common practice |
| Checkpoint | after every finished task: progress file and a commit of its paths | common practice |
| Context per worker | the task, its skills and its owned files only | common practice |
| Soul guardian | every designer, artist, audio and ui task, and `soul-review`; at `jam` it is the task's only judge | `game-soul` |
| Music and sound | a cue for every game state and a sound for every event, proved by bot logs; essential, never cut | common practice |
| Story scenes | the brief's `cinematics`: `short` (intro and ending) is recommended for a story at any scope | this skill |
| Style | one direction in the style bible (palette, music, sound, cohesion rules) for every domain | `game-soul` |
| Device and screen | the brief's `platform`; when absent at kickoff, PC, landscape, 1920x1080 | `platform-profile` |

## Depth by scope

| Scope | What changes |
|---|---|
| jam | About 16 to 18 joined tasks with one level, one more per extra level; one judge per task; few systems; the whole run is hours. The cold read and the verdict on what characters say are never dropped. |
| indie | About 50 tasks with levels, menus, save and accessibility. |
| aa | Adds CI and more levels; runs for days. Story, cinematics, voice and languages follow the brief at every scope. |
| aaa | The most tasks and passes; the same phases with no milestone stops, so only the time grows. The art direction, every level and the final review are scored against the style target (the AAA target with `visual_target: aaa`) and the gap is reported. |

## Review gate

| Check | Command | Pass |
|---|---|---|
| Brief valid | `python scripts/orchestrate.py check-brief .forjia/brief.json` | exit 0 |
| Plan valid | `python scripts/orchestrate.py check .forjia/plan.json` | exit 0: every phase present, no cycle |
| Plan finished | `python scripts/orchestrate.py status .forjia/plan.json --json` | `data.complete` true, `data.failed` empty |
| Fun gate | `python <skills>/find-the-fun/scripts/check_fun_gate.py .forjia/fun-gate.json --require-passed` | exit 0 |
| Acceptance | `docs/final-review.md` from the reviewer | every criterion in the brief has evidence that passes |
| Soul | `python <skills>/game-soul/scripts/check_soul.py screenshots .forjia/soul/screenshot-test.json` and the guardian on `soul-review` | exit 0 and `accept` |
| Music and sound heard | `python <skills>/audio-to-engine/scripts/check_audio_map.py play docs/audio-map.json <full bot run logs>` | exit 0: every state visited with its music, every sound played |
| Built for each device | `python <skills>/platform-profile/scripts/check_platform.py plan docs/platform.json --brief .forjia/brief.json`, then `ui` and `captures` on `.forjia/platform/` | exit 0: every profile planned on every axis, every screen at every resolution |
| Real models (3D) | `python <skills>/model-sourcing/scripts/check_model_map.py files docs/model-map.json --final`, then `scenes docs/model-map.json --root .` | exit 0: no character or key object is an engine primitive |
| One style | `python <skills>/game-soul/scripts/check_soul.py cohesion .forjia/soul/cohesion.json --bible docs/style-bible.md --levels docs/levels/progression.json` | exit 0 |
| Style target (AAA with `visual_target: aaa`) | `forjia review visual-verdict` on the art direction's style test and on each level, run with `--target` the brief's `visual_target`, else its `style_family` (and `--references docs/style-references` when it holds images) | exit 0: every pillar scored with evidence and gap; `docs/final-review.md` gives the percent per level and the widest gaps |
| Played to its end | `python <skills>/game-completion/scripts/check_completion.py play --root .` | exit 0: the bot reached the ending from the title; a tech demo or prototype showed each promised item |
| Code stays maintainable | `python <skills>/game-code-quality/scripts/check_code_size.py . --baseline .forjia/code-size-baseline.json` (also run by `set ID review` on each code task) | exit 0: no file over 500 lines, no function over 120 |
| Delivery gate | `python <skills>/release-checklist/scripts/delivery_gate.py --root .` (also run by `set final-review done` and `report`) | exit 0: every feature-qa case this delivery asks for green, music heard by the bot, the ending reached, CREDITS |
| Report | `python scripts/orchestrate.py report ... --out docs/one-shot-report.md` | exit 0 |

## Gotchas

| Symptom | Cause | Fix |
|---|---|---|
| The run stops to ask "should I continue?" | Habit from guided mode | The autonomy contract: never ask after kickoff; continue |
| Two workers overwrite the same scene | Shared file not owned by one task | Start only what `next` returns: it never starts a task whose paths overlap a running one; shared files go through `requests` |
| A racing game is built with no vehicle or physics skill | The brief has no `technology`, or lists too little | `check-brief` warns with what it assumed; list every entry of the technology table the game needs before `init` |
| Workers sit idle while one slow task finishes | Waiting for the whole batch | Call `next` each time anything returns; reviews do not hold a slot; `next --together` when the host cannot |
| A small game takes a day | Every document, screen and detail its own task and its own second round | The plan joins tasks at `jam`; only a blocker sends a task back, the rest waits in `polish_list` |
| Every worker runs on the most expensive model, or all on one model | No model per role, or `CLAUDE_CODE_SUBAGENT_MODEL_FORCE` / `CLAUDE_CODE_EFFORT_LEVEL` set | The role agents carry the Models table; unset those two variables; in OpenCode `forjia install --strong-model provider/model --fast-model provider/model` sets it; elsewhere pass it |
| Everything runs in the main session, one task after another | The host has no `game-<role>` agents, or the orchestrator did the work itself | `forjia install` writes them for Claude Code, OpenCode, Codex and Gemini CLI; step 4 always starts a subagent when the host has one |
| The game is built first and the plan is filled in at the end, all in a few seconds | The orchestrator followed `forjia flow next` stage by stage in its own session | The stage says what must be true, the plan says who does it: call `next` and dispatch before any design or code |
| The orchestrator's context fills up | It read assets and code itself | Read only plan, reports and check output; workers read files |
| A long run spends far more than its budget | Workers read whole logs, full-size captures and walk the repository on every task | The map, the digests, `shot reduce` and `cache run` (roles, Every worker); `forjia tokens report` at each checkpoint shows the phase that overspends |
| QA never ends: the same cases replay in every task and small flaws keep adding fixes | Polishing before delivering | First delivery and polish: play each case once, replay only what changed, leave the rest for the polish round |
| A crash loses an hour of work | No checkpoint | Status, progress file and a commit after every finished task; a tag per finished phase |
| The run stopped overnight and nobody said "continue" | The session ended (crash, usage limit, full context) with no one watching | Start long runs under `forjia supervise --host <host>`: it resumes from the plan in a fresh session until the plan is complete |
| A run skips a quality task or a reviewer lets a generic result through | The task looks optional when read alone | Read [why the plan has each task](references/plan-gotchas.md) before you skip, replace or accept a design, art, audio, platform or level task |
| A store upload blocks the run | Outside-world step | `human` task, `handoff`, keep going |
| A model skips the orchestrator and writes the game directly, or stops halfway | The skills are text it may not read | The flow hooks (`forjia install`) refuse game code before the design and the end of the run while a stage fails; `forjia flow next` names the step |
| The game looks stunning on its first screen but is empty | The effect was built, not the game | The core-loop card's progression, variations and choices must show in bot play (`fun_review.py depth`, part of the delivery gate) |

## Explain to the user

"I built the whole game from your answers and from the true thing you told me at the start.
Every task was checked by a separate reviewer, a second one threw out anything generic or out of
style, bots proved the music and sounds play in every part of the game, and the
report lists each decision I took for you, the steps that need your own accounts (like uploading
to a store: say "guide me to publish it" and we do them one by one), and anything I had to cut. It is complete and ready to play, not perfect: say
"polish it" and I do a short round of improvements, as many times as you want. The fun was tested by bots playing it; watch two or three
people play before you spend money on it."

## Resources

- [brief format](references/brief-format.md): the kickoff contract. Read at step 1.
- [plan format](references/plan-format.md): tasks, owned paths, states, slots and the critical path. Read at step 2.
- [roles](references/roles.md): worker and reviewer briefs. Give the right sections at steps 4
  and 6.
- [autonomy contract](references/autonomy-contract.md): one-shot rules for every skill. Read
  before step 3 and pass to every worker.
- [phased runs, extending and polish](references/phased-and-extend.md): the phase stop, `extend`
  and `polish`. Read only when `next` returns a stop, or the person extends or polishes a game.
- [why the plan has each task](references/plan-gotchas.md): the failures each quality task
  prevents. Read before you skip, replace or accept such a task.
- [plan template](assets/plan-template.json): the tasks a brief expands into; edit it to change
  every future plan.
- [technology table](assets/technology.json): the physics, movement, world and netcode a game can
  need, the genres and words that bring each one, and the skills and tasks it adds.
- [engine table](assets/engine-skills.json): the skills each `{placeholder}` of the plan template
  stands for per engine, look and store, and where each engine keeps content, code and settings.
- `scripts/orchestrate.py`: `check-brief`, `init`, `check`, `next`, `set`, `add`, `extend`,
  `polish`, `models`, `order`, `grant`, `verify`, `verdict`, `status`, `report`. `--help` on each; `--json`; exit 0 ok, 1 problems or unfinished, 2 bad input.
- `<skills>/audio-to-engine/scripts/check_audio_map.py`: the audio map, its files and bot
  proof that music and sounds are heard.
- `forjia supervise`, `forjia tokens`, `forjia map`: unattended resumption, the token meter and
  the project map workers read.
- `references/skill-sources.md`: where the numbers come from; only to check or update one.

## Related skills

- `scope-and-milestones`: moving `game.yaml` at each checkpoint.
- `verify`, `playtesting`: the evidence reviewers ask for.
