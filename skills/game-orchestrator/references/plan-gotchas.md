# Why the plan has each task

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
