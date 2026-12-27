# Why the plan has each task, and what goes wrong in a run

Contents: why the plan has each task, what goes wrong in a run.

## Why the plan has each task

Each row is a failure seen in one-shot runs and the plan task or check that prevents it. Read
this before you skip, replace or accept a design, art, audio, platform or level task: the task
is there because of the failure in its row.

| Symptom | Cause | Fix |
|---|---|---|
| Levels repeat each other or the difficulty zigzags | Each level designed alone | `level-progression` first; integration reruns its checker with `--levels` |
| The fun gate passes a loop where mashing wins | Only learnability measured | The bot gate requires skill gap and single-action wins in band |
| AAA stops after the vertical slice | Milestones treated as pauses | Milestones are checkpoints; run every phase |
| A run ships clean, empty, evenly lit scenes and calls them done | Art tasks aimed at "tidy" instead of the target | Every style family has a target (`art-style-profiles`, AAA with `visual_target: aaa`): it goes into the art direction, a scored review into every level and the measured gap into the final review; reviewers score against the written target and the person's references, never the last build |
| The game works but feels like every other one | Workers took each skill's recommended option, which is the genre default | The guardian judges every creative task against the seed and the style bible; generic is a `fix` |
| The game works but its code is one huge file nobody dares to change | The worker was never given the code rules, and nothing measured the result | Every code task loads `game-code-quality`, and `set ID review` refuses files over 500 lines and functions over 120 |
| The same kind of bug comes back in another place | The case was patched, not its cause | Workers fix from the root cause with a test and a search for the pattern (`gamedev-method`, fix the class); a task sent back needs the cause in its note |
| Conversations make no sense, or read like a bad translation | Lines were planned in English and polished for voice before anybody could follow them; the reviewer knew the story, so it read what was not on the page, and in a small game nobody scored them | `dialogue` and `cinematics` export only what the player meets; a `game-reader` who sees nothing else understands every line before `set ID review` passes; `sense` and `language` pass only at 3 of 4, at every scope, on a strong model |
| The seed shows up only in the intro | The bible was written and then ignored | `soul-bible` comes first, every creative task loads `game-soul`, and `soul-review` checks the whole game |
| The game ships with no music | The music task was cut after a tool failed, or the tracks were made but never played in a state | Music, sfx and the audio system are essential (replaced, never cut); `midi_song.py --synth builtin` needs no tool; integration, every polish pass and the final review run `check_audio_map.py play` on bot logs |
| A 3D game ships with capsules, cubes and spheres for its characters and objects | The greybox was never replaced, or Blender was missing and the worker kept the primitive | 3D plans add `model-map` (every model and its source: CC0, Blender or Bob, `make_model.py` or `model_kit.py` with no tools) and `model-swap`; `check_model_map.py` fails the art tasks, the swap and the final review while a primitive stands in |
| The phone version is the PC game with on-screen buttons | Device treated as an export setting | `platform-plan` designs each device (controls, mechanics, UI sizes, sessions, levels, budgets); its check refuses identical profiles; reviewers check every task against `docs/platform.json` |
| Levels, UI and music look and sound like different games | Each task followed its own skill's defaults, or free assets came from many packs | The bible's Music and Cohesion sections bind every domain; the guardian compares each task with the finished work of the others; `soul-review` judges every capture and cue with `check_soul.py cohesion` |

## What goes wrong in a run

| Symptom | Cause | Fix |
|---|---|---|
| The run stops to ask "should I continue?" | Habit from guided mode | The autonomy contract: never ask after kickoff; continue |
| Two workers overwrite the same scene | Shared file not owned by one task | Start only what `next` returns: it never starts a task whose paths overlap a running one; shared files go through `requests` |
| Workers sit idle while one slow task finishes | Waiting for the whole batch | Call `next` each time anything returns; reviews do not hold a slot; `next --together` when the host cannot |
| A small game takes a day | Every document, screen and detail its own task and its own second round | The plan joins tasks at `jam`; only a blocker sends a task back, the rest waits in `polish_list` |
| Everything runs in the main session, one task after another | The host has no `game-<role>` agents, or the orchestrator did the work itself | `forjia install` writes them for Claude Code, OpenCode, Codex and Gemini CLI; step 4 always starts a subagent when the host has one |
| A long run spends far more than its budget | Workers read whole logs, full-size captures and walk the repository on every task | The map, the digests, `shot reduce` and `cache run` (roles, Every worker); `forjia tokens report` at each checkpoint shows the phase that overspends |
| QA never ends: the same cases replay in every task and small flaws keep adding fixes | Polishing before delivering | First delivery and polish: play each case once, replay only what changed, leave the rest for the polish round |
| A crash loses an hour of work | No checkpoint | Status, progress file and a commit after every finished task; a tag per finished phase |
| A store upload blocks the run | Outside-world step | `human` task, `handoff`, keep going |
| A model skips the orchestrator and writes the game directly, or stops halfway | The skills are text it may not read | The flow hooks (`forjia install`) refuse game code before the design and the end of the run while a stage fails; `forjia flow next` names the step |
| The game looks stunning on its first screen but is empty | The effect was built, not the game | The core-loop card's progression, variations and choices must show in bot play (`fun_review.py depth`, part of the delivery gate) |
