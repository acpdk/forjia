---
name: playthrough-bot
description: >
  Plays the game through its own controls in Godot, Unity, Unreal or the browser: walks each
  level, talks to NPCs, finishes the quest, records the run and fails on a stuck place, a death
  or a timeout; then proves every level can be finished from its start without cheats. Use for
  "can the game be finished?", "play the level", soft-lock hunting, a bot route or a release
  gate. Not for fun measures or balance (find-the-fun bot mode) or a short browser UI check
  (web-game-playtest).
---

# Playthrough bot

Prove with a bot that a player can finish every level, using only the controls a player has.
The outcome is a route per level in `docs/levels/routes/`, a bot run per route in
`.forjia/bot-runs/` (events in the bot-run log format, captures, the engine log, `result.json`)
and `forjia play check` passing: every level finished from its start, without cheats and
without engine errors.

## When to use

- A level, quest or the whole game is built and someone asks whether it can be finished.
- Before calling a level task done (`level-design`), at integration, and in the final review.
- The `playtest-harness` task of a one-shot run: install the bridge and the hooks once.
- Hunting soft-locks after a geometry, physics or quest change.

**Not this skill:** whether each mechanic and menu button works (`feature-qa`); fun, skill gap
and balance from many bot runs (`find-the-fun`, bot mode);
a scripted browser UI check of a button or score (`web-game-playtest`); how the shots look
(`visual-review`).

## Inputs

- `game.yaml` (engine), `docs/levels/progression.json` (levels in play order, each with its
  `start` scene), the level specs in `docs/levels/`, the input map.
- `.forjia/decisions.json`. Technical choices here (stuck time, reach, tick length) are yours:
  take the defaults below and say what you chose.

## Decision points

Ask each as a decision card (`decision-cards`): the options below, recommended first, and always a
free "Other" option.

In a one-shot run (`collaboration.mode: oneshot` or `phased`) ask none of these: take the option the
brief or the pillars imply, else the recommended one, and record it with `"auto": true`.
Any step that waits on the person is done by a fresh reviewer agent or a bot run instead
(autonomy contract in `game-orchestrator`).

| Question | Options (recommended first) | Ask when |
|---|---|---|
| A level cannot be finished by the bot: what now? | fix the level and replay (recommended) / fix the route if the level is fine and the route was wrong, with the reviewer's agreement / record it in `docs/debt.md` as unproven (never for a release) | At step 6 when `forjia play check` fails |
| The game has a cheat or debug menu: keep it in release builds? | strip it from release builds (recommended) / keep it hidden behind a flag the store build never sets | At step 2 when the hooks report `debug.cheats` |

## Workflow

1. **Bridge.** `forjia play bridge --engine <engine>` copies the hooks template (Godot, web) or
   the bridge source (Unity: `Assets/ForjiaBot/`; Unreal: `Source/<Module>/ForjiaBot/`). It
   never overwrites a file. Godot needs no bridge in the game: it plays through a `-s` script.
2. **Hooks.** Make one object per level answer three read-only calls
   ([the bridge](references/bridge.md)): `forjia_state()` with at least `player.position`, the
   goal key (`level.complete`) and, when they exist, `player.dead`, `dialogue.open`,
   `game.state`, `room.id`, `debug.cheats`; `forjia_targets()` with every NPC, item, exit and
   quest point as `kind:name`; `forjia_events()` with the game's own events (audio, success,
   fail, choice, `progress` and `context` with the ids of `docs/core-loop.json` for
   `fun-review depth`, and `line`, `control` and `objective` when the game has dialogue or
   objectives, for `narrative-review play`). Hooks never change the game. The web, Godot and
   Unity bridges also measure the sound the game really plays and write it to `result.json`
   as `audio_out` (`audible_s`, `longest_s`, and `states`: seconds on screen and seconds heard
   per `ui.screen`, else `game.state`); the game cannot report that measure itself.
3. **Route.** Write `docs/levels/routes/<level id>.json` from the level spec
   ([routes](references/routes.md)): its `start` is the level's start from the progression,
   `controls` are the input map's own names, `goal` is the finished state, and the steps are
   what a player does: `go`, `talk`, `press`, `hold`, `wait`, `expect`, `capture`, `explore`.
   `forjia play validate docs/levels/routes/*.json`. There is no step that sets state or
   teleports, so a passing route proves a player can finish.
4. **Play.** `forjia play run docs/levels/routes/<id>.json`. It starts the game without
   rendering (fast, no GPU), learns which way each move control goes, plays in lockstep and
   writes `.forjia/bot-runs/<id>-scripted-<time>/`. Add `--render` for captures (`capture`
   steps and a `_failure.png` on every failure) and `--record` for a video (Godot Movie Maker,
   browser video). Unity and Unreal take `--build` with a development player build.
5. **Read the result, not the log.** Exit 0: finished. Exit 1: `data.outcome` (`stuck`,
   `lose`, `timeout`, `error`), `data.failed_step`, `data.reason`, `data.position` and the
   `_failure` capture say where and why; `data.log_errors` lists engine errors in one line each.
   Look at the failure capture through `forjia shot reduce`. Fix the level (or the route when
   the reviewer agrees it was wrong), then replay into a new folder.
6. **Prove the game.** Run an `explore` route per level too: it visits every target, talks to
   every `npc:*` and reports what it could not reach. Then
   `forjia play check .forjia/bot-runs --levels docs/levels/progression.json` (add `--first N`
   for a trial, `--full-game` once a `game` route plays from the title to the ending).

## Defaults

| Item | Default | Source |
|---|---|---|
| Tick | 6 frames at 60 fps (0.1 s of game time); the game waits between ticks | common practice |
| Stuck | no closer to the target for 8 s, after two unstick tries (jump, side-step) | common practice; `find-the-fun` uses 20 s for whole-run stuck events |
| Reach | 1.5 world units (set it from the game's scale: about half a character width beyond the interact range) | common practice |
| Level time limit | 300 s, or three times the level's planned length | common practice |
| Deaths allowed in a completion route | 0 | a completion route proves the path, not luck |
| Rendering | off; `--render` only where a capture or video is needed | a headless run needs no GPU and is several times faster |

## Depth by scope

| Scope | What runs |
|---|---|
| jam | One scripted route for the one level; check before the build. |
| indie | Scripted and explore routes for every level; check at integration and before release. |
| aa | Plus the `game` route (title to ending) and routes for each optional quest; check on every level change in CI. |
| aaa | Plus routes per platform build and soak runs of explore on every level nightly; a failing check blocks the build. |

## Review gate

| Check | Command | Pass |
|---|---|---|
| Routes press controls only | `forjia play validate docs/levels/routes/*.json` | exit 0 |
| Each level finished | `forjia play run docs/levels/routes/<id>.json` | exit 0: `outcome` win, `cheats` false, no `log_errors` |
| Nothing unreachable | `explore` route per level | `unreachable` empty, or each target is listed as optional in the level spec |
| The game can be finished | `forjia play check .forjia/bot-runs --levels docs/levels/progression.json` | exit 0, no warnings about missing starts |

## Gotchas

- **The route passes but no player could do it** → the route started from a test scene near the
  goal → give every progression entry its `start`; `play check` refuses a run from elsewhere.
- **"error: no move control moved the player"** → the start is a menu, the player is frozen in
  an intro, or `controls.move` names actions that do not exist → start at the level scene, or
  `wait` for control before moving; use the input map's names.
- **Stuck on a ledge the player clears** → `go` steers on the plane only → add the `jump`
  control (the bot jumps when stuck) or script the jump with `hold` and `press`.
- **Talk never ends** → the game has no `dialogue.open` key, or a choice needs a different key →
  expose `dialogue.open`; for choices, `press` the choice control in the route.
- **Every run passes in seconds** → the goal is already true at the start → an `expect` of the
  opposite state as the first step catches it.
- **Captures are missing** → the run was headless → add `--render` (xvfb on a Linux server).
- **The bot uses a debug key to skip** → a route may only name the input map's controls; and a
  game that reports `debug.cheats` never passes.

## Explain to the user

"A bot played every level with the same controls you have, talked to the characters and reached
the end of each one, with no shortcuts. When it got stuck it stopped and saved a picture of the
spot, and nothing is called finishable until it gets through. It proves the game can be
finished, not that it is fun: that is still for people to say."

## Resources

- [routes](references/routes.md): route fields and every step, with examples. Read at step 3.
- [the bridge](references/bridge.md): the hooks per engine and the protocol. Read at steps 1–2.
- [route template](assets/route-template.json): copy for each level.
- `forjia play validate|run|check|bridge`: `--help` on each; JSON envelope; exit 0 pass, 1
  failed, 2 bad input, 3 missing tool.

## Related skills

- `feature-qa`: test cases per mechanic, menu screen, button and flow, on the same bot and
  routes (`goal_at: "end"`, no `controls.move` for menus).
- `find-the-fun`: bot rounds for fun measures; its harness logs in the same format.
- `level-design`: the level spec, rooms and the `--bot-log` pacing check that reads these runs.
- `web-game-playtest`: short browser checks of UI and inputs.
- `visual-review`: judging the captures the bot takes.
- `verify`: the loop every task ends with.
- `game-orchestrator`: where routes and the check sit in a one-shot run.

## Sources

- Godot command line (`-s`, `--headless`, `--fixed-fps`, `--write-movie`):
  https://docs.godotengine.org/en/stable/tutorials/editor/command_line_tutorial.html
- Godot `Input.parse_input_event` and `InputEventAction`:
  https://docs.godotengine.org/en/stable/classes/class_input.html
- Unity Input System, queueing state events for testing:
  https://docs.unity3d.com/Packages/com.unity.inputsystem@1.11/manual/Testing.html
- Unreal Enhanced Input, injecting input:
  https://dev.epicgames.com/documentation/en-us/unreal-engine/enhanced-input-in-unreal-engine
- Playwright keyboard and video: https://playwright.dev/docs/input, https://playwright.dev/docs/videos
- Building games with a debug state interface and browser-driven tests:
  https://developers.openai.com/ja-JP/blog/how-to-build-games-with-astra
- Last verified: 2026-12-19 (Godot 4.8 and Chromium through Playwright run in the tests; the
  Unity and Unreal bridges follow the documentation and have not run against an editor).
