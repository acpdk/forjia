---
name: feature-qa
description: >
  Final QA that plays every feature: turns the mechanics sheet and the menu flow into a test
  plan with one case per mechanic, mechanic limit, combination, menu screen, button, cancel and
  game flow (pause, game over and retry, settings that persist, save and continue), proves each
  with a bot route through the game's own controls, and fails the build on any case not proven.
  Use for "test every mechanic", "the menus are broken", "QA the game", a release gate.
  Not for proving levels can be finished (playthrough-bot) or fun (find-the-fun, fun-review).
---

# Feature QA

Prove that every mechanic and every menu works in the running game, one case at a time, through
the controls a player has. A level route proves a path to the end; it does not press Settings,
does not retry after a death and never uses a verb at zero ammo, so a game can pass every
completion check with a dead button, a pause that leaks time and a mechanic that ignores its own
rule. The outcome is `docs/qa/test-plan.json` generated from the design files, one route per case
in `docs/qa/cases/`, a bot run per case in `.forjia/bot-runs/<task id>/`, issues for every
failure, and `docs/qa/coverage.md` with `qa_cases.py check` passing.

## When to use

- The `test-plan`, `integration`, `feature-qa` and `final-review` tasks of a one-shot run.
- After any change to mechanics, menus, settings, save or the game flow: replay the cases of
  that kind (`--only`).
- The person reports a broken button, a menu that traps the player or a mechanic that does not
  do what it says.

**Not this skill:** finishing every level (`playthrough-bot`); fun, skill gap and balance
(`find-the-fun`, `fun-review`); a short browser smoke test of one page (`web-game-playtest`);
how screens look at each resolution (`platform-profile`).

## Inputs

- `docs/mechanics.json` (`mechanics-design`) and `docs/menu-flow.json` (`menu-system`): the
  cases come from them, so a mechanic or a button missing there is never tested. Fix the source,
  not the plan.
- `docs/platform.json`: each profile's input scheme; menu cases press that profile's controls.
- The bot bridge and hooks (`playthrough-bot`), with the menu keys below.
- `.forjia/decisions.json`. Technical choices (tick length, case timeouts, run folders) are
  yours: take the defaults below.

## Decision points

Decision cards (`decision-cards`). One-shot or phased run: ask none; take the recommended option
and record it with `"auto": true`. A failing case is never waved through: it becomes an issue and a
fix task (autonomy contract in `game-orchestrator`).

| Question | Options (recommended first) | Ask when |
|---|---|---|
| A case fails and the fix is large: what now? | fix it before release (recommended) / remove the feature or button from the game and its design file, then regenerate the plan / ship with it listed in `docs/debt.md` (never a core mechanic, never a menu item still on screen) | At step 6, when a fix would take more than a day |

## Workflow

1. **Hooks for menus.** Besides the level keys of `playthrough-bot`, `forjia_state()` returns
   `ui.screen` (the screen id from `docs/menu-flow.json`, `gameplay` while playing), `ui.focus`
   (the focused item id), `game.paused`, each setting as `settings.<name>` and, on a quit
   confirm, `app.quit_requested` (in a bot run the game sets it and waits instead of closing).
   Put the hooks node in an autoload or the main scene, so it answers on every screen, not only
   inside a level.
2. **Plan.** `forjia run feature-qa/qa_cases.py plan --mechanics docs/mechanics.json --menus
   docs/menu-flow.json --out docs/qa/test-plan.json`. Rerunning it keeps each case's `route` and
   `notes`, adds new cases and drops cases whose source is gone. Add a case the sources cannot
   produce (a bug found by hand, a genre rule) with `"kind": "extra"`; it survives regeneration.
3. **One route per case.** Fill in `docs/qa/menu-input.json` ([menu input](references/menu-input.md)):
   the menu controls and how play causes each gameplay event. `forjia play cases` then writes the
   route of every screen, item and cancel case, and lists under `by_hand` the ones left with what
   is missing; add that to the file and run it again. Write by hand only the rest (mechanics, limits,
   combinations, flows) as `docs/qa/cases/<case id>.json` ([case routes](references/case-routes.md)):
   `level` is `qa.<case id>`, `goal_at` is `"end"`, `start` is the game's main scene for menu
   and flow cases and any scene that holds the mechanic for mechanic cases. The steps check the
   state, press the controls, then check the state again: read the case's `check` and turn each
   number and screen in it into an `expect` or `wait`; a case with a `state` first plays until the
   game is in it (no step sets state) and expects it. `forjia play validate docs/qa/cases/*.json`,
   then `forjia run feature-qa/qa_cases.py check docs/qa/test-plan.json --routes-only`: it refuses a
   route that checks nothing before or after its input, or whose input changes nothing it checks.
4. **Play every case once.** In a first, playable delivery (`delivery: playable` in
   `.forjia/plan.json`) the cases `limit.*`, `combo.*` and `flow.rapid-input` may wait for the
   polish round: pass `--delivery playable` to `check`, which marks them `later`. All in one
   command: `forjia play run docs/qa/cases/*.json --out .forjia/bot-runs/<task id>`. It plays
   them side by side and lists every failure, grouped by cause; add `--render` when a failure
   needs its picture and the engine is not the browser. In a polished
   delivery, once per device profile of `docs/platform.json` when the profiles use different controls (copy the routes per profile
   with that profile's controls; `forjia play cases --profile mobile --out <folder>` writes the menu
   ones). A browser game plays on its first profile; each copy names its own
   (`"profile": "mobile"`) and presses `touch:<target id>` controls on a phone.
5. **Check.** `forjia run feature-qa/qa_cases.py check docs/qa/test-plan.json --runs
   .forjia/bot-runs/<task id> --report docs/qa/coverage.md`. A case passes only with a winning
   run of its current route, without cheats or engine errors.
6. **File and fix.** Each failing case is an issue in `docs/qa/issues.md`: case id, the failed
   step, expected and actual state, the capture, and the steps to reproduce. In a one-shot run
   each issue goes to the orchestrator under `requests`, which adds a fix task with
   `--feeds <this task>`. Fix the game, not the route; change a route only when a fresh reviewer
   agrees the route was wrong. Read the whole list first and fix every cause in one pass, then
   build once and repeat the command of step 4 with `--pending`: it replays the cases that have
   not passed. Replay too the cases of the mechanic or screen you changed, never the whole plan. After two
   fixes that did not work, make the feature simpler, or remove it with its design entry when it
   is not a core mechanic.
7. **Keep the plan current.** `forjia run feature-qa/qa_cases.py plan ... --check` exits 1 when the
   design files gained or lost a mechanic, screen or item since the plan was written.
8. **Nothing else counts as QA.** The game is QA-approved only by this plan and its runs:
   release-checklist's `delivery_gate.py` rereads `docs/qa/coverage.md`, reruns `check` on
   the bot runs, and blocks delivery when the report is missing, written with `--only`, edited
   by hand, or older than the design files. A check script, route goals or a pass file the
   worker wrote itself (`tools/check.js`, `.forjia/qa.json`) never replace it.

## Defaults

| Item | Default | Source |
|---|---|---|
| Case route time limit | 30 s for menu cases, 120 s for mechanic and flow cases | common practice |
| Menu press | one `press` per button, then an `expect` on `ui.screen` or `ui.focus` | common practice |
| Rapid input | accept and back alternately, 20 presses one tick apart | common practice |
| Fix rounds per case | 2, then simplify or remove the feature | common practice |
| Failure capture | `--render` on every menu case (the browser always captures) | a failed menu step is understood from a picture |
| Cases per mechanic | one for the rule; core mechanics add one for its limits | common practice |
| Run folder | `.forjia/bot-runs/<task id>/<case id>` | `playthrough-bot` layout |

## Depth by scope

| Scope | What runs |
|---|---|
| jam, indie | First delivery: each case it asks for once, on the wired game. Polish round: every case once, after the passes. |
| aa | Plus every case per device profile, and the menu cases in CI on each change to `ui/`. |
| aaa | Plus every case nightly on every platform build; one failing case blocks the build. |

## Review gate

| Check | Command | Pass |
|---|---|---|
| Plan matches the design | `forjia run feature-qa/qa_cases.py plan --mechanics docs/mechanics.json --menus docs/menu-flow.json --out docs/qa/test-plan.json --check` | exit 0 |
| Routes test something | `forjia play validate docs/qa/cases/*.json` and `qa_cases.py check docs/qa/test-plan.json --routes-only` | exit 0 |
| Every case proven | `forjia run feature-qa/qa_cases.py check docs/qa/test-plan.json --runs .forjia/bot-runs/<task id> --report docs/qa/coverage.md` (`--delivery playable` in a first delivery) | exit 0: every case `pass`, or `later` in a first delivery, a flow case `n/a` only with its reason |
| Issues closed | `docs/qa/issues.md` | every issue names the run that passes after its fix |
| Delivery | `forjia run release-checklist/delivery_gate.py --root .` | exit 0: the gate reruns this check and reads `coverage.md` |

## Gotchas

| Symptom | Cause | Fix |
|---|---|---|
| Every level passes and the Settings button does nothing | Completion routes never open a menu | A case per screen and per item, generated from `docs/menu-flow.json` |
| A case wins at the first tick | The goal already held at the start | `goal_at: "end"`: the goal is checked only after every step passed |
| A case passes though the button is dead | The route checks only the state after the press, which already held | `check` needs a key whose value before the input differs after it |
| "the game reports no player.position" on a menu case | Old route with `controls.move` | Leave `controls.move` out of a route that never walks; the bot then skips calibration |
| The hooks answer only inside a level | The hooks node sits in the level scene | Put it in an autoload or the main scene and report `ui.screen` everywhere |
| The plan misses a new button | The button was added to the scene, not to `docs/menu-flow.json` | Update the menu flow, rerun `plan`; `plan --check` fails until you do |
| QA takes longer than building the game | One case played, read and fixed at a time, or the whole plan replayed after each fix | One command for all the cases, all the causes fixed together, then `--pending` |
| The menu routes are written one by one | `forjia play cases` was not used, or its `by_hand` list was taken as final | Complete `docs/qa/menu-input.json` and run it again |
| The worker writes a second test script (Playwright, Node) beside the cases | It wants more proof | The bot already plays, captures and measures; nothing else counts in the delivery gate |
| An old run passes a changed route | Runs were matched by name only | `check` compares the played `route.json` with the current route and asks for a new run |
| Retry starts with the player dead or still moving | State and held input not reset on retry | `flow.game-over-retry` expects the state an attempt begins with, and no input held |
| QA "passed" in 1 s with goals like `scored` or `audioOK` | The worker wrote its own check and its own goals instead of this plan | Only the plan generated from the design files counts; the delivery gate ignores any other pass file |
| The worker changed the expectation to make a case pass | Testing what the game does instead of what the design says | The expectation comes from the case's `check`; a reviewer returns any edit that weakens it |

## Resources

- [case routes](references/case-routes.md): the route of each case kind, with examples. Read
  at step 3.
- [menu input](references/menu-input.md): the file that `forjia play cases` and
  `forjia play screens` read. Read at step 3.
- [menu input blank](assets/menu-input.json): copy to `docs/qa/menu-input.json`.
- [case route example](assets/case-route.json): a menu item case to copy.
- `scripts/qa_cases.py`: `plan` and `check`; `--help`; `--json`; exit 0 pass, 1 problems, 2 bad
  input.
- `forjia play cases|validate|run`: the menu routes and the bot (`playthrough-bot`).
- `references/skill-sources.md`: where the numbers come from; only to check or update one.

## Related skills

- `settings-and-options`, `save-systems`: what the settings and continue flows must do.
- `playtesting`: the issue log format and human sessions.
