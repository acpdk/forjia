---
name: game-orchestrator
description: >
  Runs a whole game from brief to release build, with no stops for the person (one shot) or a
  few key cards at the end of each phase (phased): turns .forjia/brief.json into a phased task plan, sends each task to a role subagent with the files
  it owns, verifies it, has a fresh reviewer and a soul guardian accept or return it,
  checkpoints and resumes on its own, and ends with a report. Use after the kickoff in
  gamedev-start, for "make the whole game", "continue the run", resuming, or "extend to the full
  game" after a trial of one level or a few.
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
rejects anything generic, so the game keeps the person's seed (`game-soul`). The outcome is every
task in `.forjia/plan.json` finished, release builds that start, `docs/final-review.md` with
evidence for each acceptance criterion, and `docs/one-shot-report.md` for the person.

## When to use

- `gamedev-start` finished a one-shot kickoff and handed over.
- `game.yaml` has `collaboration.mode: oneshot` or `phased` and `.forjia/plan.json` has
  unfinished tasks (a new session, a crash, "continue", "keep going"): resume.
- A finished trial (`reach` `one-level` or `few-levels`) and the person says "extend to the full
  game": step 10.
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

## Decision points

This skill runs after the person answered every question at kickoff. In a one-shot run it asks
none. The table's last row is the only one ever asked, and only in a phased run; every other one it answers itself with the
recommended option and records with `"auto": true` (`decision-cards`).

| Question | Options (recommended first) | Ask when |
|---|---|---|
| A task failed review at the plan's `max_attempts` (4, 3 or 2 by budget): what now? | split it into smaller tasks / simplify it to the smallest version that meets the brief / cut it and record the cut (never an essential task: music, sound, art, integration) | Never asked: decided at step 6 and listed in the report |
| A phase spent its token allowance (`forjia tokens report` says `over`): what now? | keep going with the Tokens rule of the autonomy contract (digests only, one tier lower for the roles it allows) / keep going unchanged and report it | Never asked: decided at step 7 and listed in the report |
| Keep adding improvement passes in an ultra run? | add one more pass while the last two found real gains / stop when two passes in a row found nothing worth changing | Never asked: decided at step 8 |
| A phase stop's key questions (the `ask` list of an `ask-*` task: direction after design, the prototype's feel, the whole game playable, the polished build) | keep going as it is / change one thing, in their words / Other | Only in a phased run, at step 3 when `next` returns the stop; one to three cards, never a detail |

## Workflow

1. **Check the start.** `forjia project validate`, then
   `python scripts/orchestrate.py check-brief .forjia/brief.json`. A problem goes back to
   `gamedev-start`, the only place that asks the person.
2. **Plan or resume.** No plan: `python scripts/orchestrate.py init --brief .forjia/brief.json
   --out .forjia/plan.json` ([plan format](references/plan-format.md)). A plan exists: run
   `orchestrate.py status .forjia/plan.json`, set each `doing` task back to `todo` (its worker
   ended with the session) and send each `review` task to a fresh reviewer again; never set a
   `review` task to `todo` on resume, which would count a review round. Never re-init over a
   plan.
3. **Fill the free slots.** `orchestrate.py next .forjia/plan.json --max 4 --json`. It returns
   only tasks whose owned paths overlap nothing running, longest remaining chain first, and
   counts only workers building (`doing`): a task in review keeps its paths but frees its slot.
   Never wait for a whole batch: call `next` again every time a worker or a judge returns, and
   start what it gives. Use `--max 1` when the host has no subagents.
   **Phase stop (phased only).** When `next` returns a task with role `orchestrator`, nothing
   else is running. `set ID doing`, show the person what the phase made (captures, the build to
   try, the style bible), then ask each question in its `ask` list as a decision card
   (`decision-cards`), all in one prompt: "keep going as it is" first and recommended, one or two
   concrete changes built from what was made, and "Other". Record each answer in
   `.forjia/decisions.json` with `"phase_stop": true`, plus `"reopen": true` when `extend`
   reopened the stop and its questions are asked a second time. Turn each change into a task with
   `orchestrate.py add ... --feeds <a task that waits for this stop>` for every task that must
   build on it, then `set ID done --note "<the answers>"` and go on. Never ask anything else, and
   never ask a detail: the rest you decide and record.
4. **Dispatch.** For each task `set ID doing`, then start its role worker as a subagent, all of
   them in one message so they run at once. Never build a task in your own session while the
   host has a subagent tool: that runs the plan one task at a time and fills your context.
   - Claude Code: the agent `game-<role>` (`forjia:game-<role>` from the plugin) through the
     Agent tool.
   - OpenCode: the subagent `game-<role>` that `forjia install` writes to
     `~/.config/opencode/agents/`, through the `task` tool (V1) or the `subagent` tool (V2,
     which returns at once; a `<subagent>` message arrives when each worker ends, so go back to
     step 3 meanwhile).
   - Codex: the custom agent `game-<role>` in `~/.codex/agents/`, spawned by name.
   - Gemini CLI: the subagent tool `game-<role>` from `~/.gemini/agents/`.
   - Any other host, or `game-<role>` missing: the host's general subagent, with the "Every
     worker" and role sections of [roles](references/roles.md) as its prompt.
   - Only a host with no subagent tool at all runs the task in the main session, with `--max 1`;
     record that as an automatic decision.
   Before each dispatch run `forjia map` (incremental, seconds) so `.forjia/map.json` is
   current. Give the worker the task JSON, the paths of `game.yaml`, `.forjia/brief.json`,
   `.forjia/map.json` and the autonomy contract, nothing else. Workers return JSON reports.
   Each role's model and effort come from the brief's token `budget` (`max`, `balanced`,
   `min`) and the Models table of [roles](references/roles.md): `orchestrate.py models PLAN
   --host <host>` prints them, with the last round's escalation. Claude Code takes them on the
   Agent call; in Codex, Gemini CLI and OpenCode the agent file wins, so run `forjia install
   --agents <host> --budget <budget> --no-mcp` once before the first dispatch (details and the
   last round in [roles](references/roles.md), Models).
5. **Verify.** For each report: every path in `changed` lies under the task's `owns` (a task
   with no `owns` runs alone and may change any path), and `git status --porcelain`, leaving
   out `.forjia/`, shows nothing outside the owned paths of the tasks running. Run the cheap `accept`
   commands yourself. Append the report's `decisions` to `.forjia/decisions.json` with today's
   `date`, `"auto": true` and a `reason` (only you write that file), and turn `requests` into
   new tasks (`orchestrate.py add`). Then `set ID review`.
6. **Review.** Start a fresh `game-reviewer` subagent (never the worker that built it) with the task, the
   report and the changed paths. For a designer, artist, audio or ui task, and for
   `soul-review`, also start a fresh `game-guardian` (the guardian role in
   [roles](references/roles.md)) with the same inputs, in the same message as the reviewer so
   both judge at once; both must answer `accept`. Go back to step 3 while they judge. Add each
   cliché id in the guardian's `allowed` to the bible's "Allowed on purpose" section with its
   reason. All accept: `set ID done --note "<evidence>"`. Any `fix`:
   `set ID todo --note "<both fix lists>"`; the next worker gets the list. A guardian `fix` on
   `soul-review` names files other tasks own: for each, `orchestrate.py add` a fix task with that
   task's role and owned paths and `--feeds soul-review`, then `set soul-review todo`. A task that reaches
   `failed`: add its split or simplified version with
   `orchestrate.py add .forjia/plan.json --task '<json>' --replaces ID` (everything that waited
   for ID now also waits for the new task), then `set ID skipped --note "<replaced by ...>"`.
   A worker result `blocked` is handled the same way. `set ID todo` on a `failed` task resets its
   review rounds. An essential task (music, sound, art, integration...) is never cut: `set ID
   skipped` is refused until a smaller version replaces it, and that version is essential too.
7. **Checkpoint.** Each time a worker, reviewer or guardian returns, record what it spent:
   `forjia tokens add --task ID --role ROLE --input N --output N --cache-read N --cache-write N`
   from the report's `usage` or the host's own figure (Claude Code shows it on the Agent
   result), else `--estimate-from` the prompt and report files. Each time a task reaches
   `done`, `skipped` or `handoff`: `forjia tokens report`, and on a phase `over` apply the
   Tokens rule of the [autonomy contract](references/autonomy-contract.md); then
   `orchestrate.py status .forjia/plan.json --progress .forjia/progress.md`, then commit only
   that task's owned paths and `.forjia/` with message `checkpoint: <task id>`, since other
   workers are still writing theirs (a task with no `owns` ran alone: commit everything). When
   `milestone_reached` is past the milestone in `game.yaml`, run
   `python <skills>/scope-and-milestones/scripts/set_milestone.py --to NEXT` one step at a time
   until `game.yaml` matches (the vertical slice is passed on the way to alpha), where
   `<skills>` is the folder that holds this skill's folder. When `status` lists a phase in
   `finished_phases` for the first time, tag it: `git tag forjia/phase-<phase>`, and save
   `forjia tokens report > .forjia/checkpoints/<phase>-tokens.json`; a later session can go
   back to that tag. Keep going from step 3 until `next` says the plan is complete.
8. **Phase rules.** `fun-gate`: `find-the-fun` in bot mode; it owns no paths, so it runs alone
   and each round's one change may touch the core code and `docs/mechanics.json`; a `kill`
   verdict replans the prototype and the production tasks around the lesson, it never ends the
   run. `level-progression` plans every level of the whole game, also in a trial, and runs before every `level` task, so levels built in parallel share
   one plan of mechanics and difficulty; a level that needs another mechanic or difficulty asks
   for it in `requests`, never changes the progression itself. `polish`:
   each pass follows `game-loop` (play, pick the weakest moment, change one thing, replay) and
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
9. **Finish.** After `final-review`, run `orchestrate.py report .forjia/plan.json --brief
   .forjia/brief.json --out docs/one-shot-report.md`, commit, and tell the person with
   Explain to the user. After a trial, add that the whole game is designed and "extend to the
   full game" continues from there.
10. **Extend a trial.** Append "extended to the full game" and the date to the brief's `notes`,
    then `orchestrate.py extend .forjia/plan.json --brief .forjia/brief.json --dry-run`, then
    without `--dry-run`. It adds the missing levels (from the progression already written for
    every level), a new set of improvement passes and the store page when the brief asks for
    one, and reopens only what must replay with the bigger game: scenery for the new levels,
    integration, reviews, builds, and in a phased run the later phase stops, which the new
    passes wait for. Finished levels, art, music and passes stay done.
    Continue from step 3.

## Defaults

| Item | Default | Source |
|---|---|---|
| Workers building at once | 4; 1 without subagents; reviews and guardians run on top | common practice |
| Model and effort per role | the Models table in [roles](references/roles.md) | Claude Code subagent docs (aliases, effort order); Anthropic's effort guidance for the current families (`xhigh` for coding and agentic work, `high` as the floor for judgement), checked 2026-12 |
| Review rounds before a task fails | 3 | common practice |
| Improvement passes | quick 3, arcade 8, overdrive 16, insane 32, ultra 32 then open-ended | `game-loop` effort table |
| Effort by scope when the person did not choose | jam arcade, indie overdrive, aa insane, aaa ultra | common practice |
| Levels when the brief has no number | jam 1, indie 5, aa 12, aaa 30 | common practice |
| Mode when the brief has none | `oneshot`: no stops after the kickoff | the kickoff's recommended option |
| Phase stops in a phased run | after design, after the fun gate, after production and systems, after polish; one to three key cards each | common practice |
| Reach | `full`; `one-level` builds level 1, `few-levels` the first 3; both design every level and build every system, the art, music and polish, so the trial is a finished game | common practice |
| Checkpoint | after every finished task: progress file and a commit of its paths | common practice |
| Context per worker | the task, its skills and its owned files only | common practice |
| Soul guardian | every designer, artist, audio and ui task, and `soul-review` | `game-soul` |
| Music and sound | a cue for every game state and a sound for every event, proved by bot logs; essential, never cut | common practice |
| Style | one direction in the style bible (palette, music, sound, cohesion rules) for every domain | `game-soul` |
| Device and screen | the brief's `platform`; when absent at kickoff, PC, landscape, 1920x1080 | `platform-profile` |

## Depth by scope

| Scope | What changes |
|---|---|
| jam | About 30 tasks; few systems; the whole run is hours. |
| indie | About 50 tasks with story, levels, menus, save and accessibility. |
| aa | Adds CI, voice, localization and more levels; runs for days. |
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
| Report | `python scripts/orchestrate.py report ... --out docs/one-shot-report.md` | exit 0 |

## Gotchas

| Symptom | Cause | Fix |
|---|---|---|
| The run stops to ask "should I continue?" | Habit from guided mode | The autonomy contract: never ask after kickoff; continue |
| A phased run asks about colours, names or timings | Treating a phase stop like guided mode | Ask only the stop's `ask` list, one to three cards; decide every detail and record it |
| Extending a trial rebuilds the first level or the art | The plan was re-initialised | `orchestrate.py extend`, never `init --force`: it keeps every finished task and reopens only what must replay |
| The trial's levels do not fit the later ones | The progression covered only the trial | `level-progression` always plans every level of `content.levels`; a trial builds the first ones from it |
| Two workers overwrite the same scene | Shared file not owned by one task | Start only what `next` returns: it never starts a task whose paths overlap a running one; shared files go through `requests` |
| Workers sit idle while one slow task finishes | Waiting for the whole batch | Call `next` each time anything returns; reviews do not hold a slot |
| Every worker runs on the most expensive model, or all on one model | No model per role, or `CLAUDE_CODE_SUBAGENT_MODEL_FORCE` / `CLAUDE_CODE_EFFORT_LEVEL` set | The role agents carry the Models table; unset those two variables; in OpenCode `forjia install --strong-model provider/model --fast-model provider/model` sets it; elsewhere pass it |
| Everything runs in the main session, one task after another | The host has no `game-<role>` agents, or the orchestrator did the work itself | `forjia install` writes them for Claude Code, OpenCode, Codex and Gemini CLI; step 4 always starts a subagent when the host has one |
| The orchestrator's context fills up | It read assets and code itself | Read only plan, reports and check output; workers read files |
| A long run spends far more than its budget | Workers read whole logs, full-size captures and walk the repository on every task | The map, the digests, `shot reduce` and `cache run` (roles, Every worker); `forjia tokens report` at each checkpoint shows the phase that overspends |
| A task passes on "looks good" | The worker reviewed itself | A fresh reviewer for every task, with evidence |
| The same task loops forever | No attempt limit | `set ... todo` counts attempts; at the plan's `max_attempts` it fails and is replanned |
| A crash loses an hour of work | No checkpoint | Status, progress file and a commit after every finished task; a tag per finished phase |
| The run stopped overnight and nobody said "continue" | The session ended (crash, usage limit, full context) with no one watching | Start long runs under `forjia supervise --host <host>`: it resumes from the plan in a fresh session until the plan is complete |
| A store upload blocks the run | Outside-world step | `human` task, `handoff`, keep going |
| Levels repeat each other or the difficulty zigzags | Each level designed alone | `level-progression` first; integration reruns its checker with `--levels` |
| The fun gate passes a loop where mashing wins | Only learnability measured | The bot gate requires skill gap and single-action wins in band |
| AAA stops after the vertical slice | Milestones treated as pauses | Milestones are checkpoints; run every phase |
| A run ships clean, empty, evenly lit scenes and calls them done | Art tasks aimed at "tidy" instead of the target | Every style family has a target (`art-style-profiles`, AAA with `visual_target: aaa`): it goes into the art direction, a scored review into every level and the measured gap into the final review; reviewers score against the written target and the person's references, never the last build |
| The game works but feels like every other one | Workers took each skill's recommended option, which is the genre default | The guardian judges every creative task against the seed and the style bible; generic is a `fix` |
| The seed shows up only in the intro | The bible was written and then ignored | `soul-bible` comes first, every creative task loads `game-soul`, and `soul-review` checks the whole game |
| The game ships with no music | The music task was cut after a tool failed, or the tracks were made but never played in a state | Music, sfx and the audio system are essential (replaced, never cut); `midi_song.py --synth builtin` needs no tool; integration, every polish pass and the final review run `check_audio_map.py play` on bot logs |
| A 3D game ships with capsules, cubes and spheres for its characters and objects | The greybox was never replaced, or Blender was missing and the worker kept the primitive | 3D plans add `model-map` (every model and its source: CC0, Blender, `make_model.py` with no tools) and `model-swap`; `check_model_map.py` fails the art tasks, the swap and the final review while a primitive stands in |
| The phone version is the PC game with on-screen buttons | Device treated as an export setting | `platform-plan` designs each device (controls, mechanics, UI sizes, sessions, levels, budgets); its check refuses identical profiles; reviewers check every task against `docs/platform.json` |
| Levels, UI and music look and sound like different games | Each task followed its own skill's defaults, or free assets came from many packs | The bible's Music and Cohesion sections bind every domain; the guardian compares each task with the finished work of the others; `soul-review` judges every capture and cue with `check_soul.py cohesion` |

## Explain to the user

"I built the whole game from your answers and from the true thing you told me at the start.
Every task was checked by a separate reviewer, a second one threw out anything generic or out of
style, bots proved the music and sounds play in every part of the game, and the
report lists each decision I took for you, the steps that need your own accounts (like uploading
to a store), and anything I had to cut. The fun was tested by bots playing it; watch two or three
people play before you spend money on it."

## Resources

- [brief format](references/brief-format.md): the kickoff contract. Read at step 1.
- [plan format](references/plan-format.md): tasks, owned paths, states, slots and the critical path. Read at step 2.
- [roles](references/roles.md): worker and reviewer briefs. Give the right sections at steps 4
  and 6.
- [autonomy contract](references/autonomy-contract.md): one-shot rules for every skill. Read
  before step 3 and pass to every worker.
- [plan template](assets/plan-template.json): the tasks a brief expands into; edit it to change
  every future plan.
- `scripts/orchestrate.py`: `check-brief`, `init`, `check`, `next`, `set`, `add`, `extend`,
  `status`, `report`. `--help` on each; `--json`; exit 0 ok, 1 problems or unfinished, 2 bad input.
- `<skills>/audio-to-engine/scripts/check_audio_map.py`: the audio map, its files and bot
  proof that music and sounds are heard.
- `forjia supervise`, `forjia tokens`, `forjia map`: unattended resumption, the token meter and
  the project map workers read.

## Related skills

- `gamedev-start`: the kickoff round and the brief.
- `game-soul`: the seed, the style bible, the cliché checks and the guardian.
- `platform-profile`: what each device and screen changes, and the checks that prove it.
- `decision-cards`: how automatic decisions are recorded.
- `find-the-fun`: the fun gate, in bot mode here.
- `game-loop`: each improvement pass.
- `scope-and-milestones`: moving `game.yaml` at each checkpoint.
- `verify`, `playtesting`: the evidence reviewers ask for.
- `gamedev-router`: guided work, and resuming a one-shot run.

## Sources

- Codex persistent mode (a goal with checkable success criteria, run until met):
  https://the-decoder.com/openai-details-codexs-persistent-mode-for-keeping-gpt-6-3-astra-working-without-repeated-prompts/
- Orchestrator pattern with file-ownership contracts and a fresh reviewer (astra-orchestrator):
  https://www.agensi.io/skills/astra-orchestrator
- Building games with Astra (debug state interface, named test scenes, browser-driven tests):
  https://developers.openai.com/ja-JP/blog/how-to-build-games-with-astra
- Claude Code plugin agents (`agents/` folder): https://code.claude.com/docs/en/plugins-reference
- OpenCode agents (`mode: subagent`, the `subagent` tool, V1 frontmatter still read):
  https://opencode.ai/docs/agents/, https://opencode.ai/docs/tools/,
  https://opencode.ai/docs/migrate-v1/
- Last verified: 2026-12-18.
