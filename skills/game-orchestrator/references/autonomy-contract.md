# Autonomy contract

Contents: language, questions, decisions, soul, one game (music, sound and style), gates that name the
person, outside-world steps, tools, honesty. The rules only the orchestrator acts on (tokens, blockers,
milestones, scope, the delivery gate, the enforced flow) are in the run rules reference.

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
- When the run ends, tell the person the result in their language, in the chat, briefly
  (`gamedev-method`, Answers to the person): the report holds the detail. During the run, write to
  them only for a result, a problem or a stop, never for each task.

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
  brief's `notes` and, when it decides or rejects something, in `.forjia/decisions.json` with
  `"said": true` (`decision-cards`), update `content` and `settled` when it changes what the game includes, add the
  tasks it needs with `orchestrate.py add`, skip the ones it removes, and keep going (when the
  flow says that the message is one request, stop after it: run rules, One request). Judge what it adds
  first (`viability-check`): answer in the chat with the limit you see and what you will build, add the
  row to the brief's `viability`, and go on with the version closest to their words that can exist.

## Decisions

- At a decision point: take the option the brief or the pillars already imply; otherwise the
  recommended option. A row marked *Taste* has none: decide it from the seed and the style bible,
  as `decision-cards` explains. Append it to `.forjia/decisions.json` with `"auto": true` and the reason.
- Never ask about a decision already in the log, and never decide against an answer of the person:
  the plan refuses it. To change your own earlier choice, report it again with the same question.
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

## Honesty

Report what the evidence shows. A check that was not run is not passed. A gate passed by bots is
reported as passed by bots. A cut is reported as a cut.
An ask the person kept knowing its limit (the brief's `viability`) is built as well as it can be, and
the final review writes in its `result` what turned out to be true. Never show a stand-in as the real
thing: a part that cannot exist is `blocked` with its reason, not faked.
Never write your own check script, route goals or pass file and call the game approved: the
delivery gate ignores them.
