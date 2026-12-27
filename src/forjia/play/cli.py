"""CLI for the playthrough bot: validate, run, check and bridge."""

from __future__ import annotations

from forjia.cli_common import group, leaf
from forjia.envelope import checked


def _validate(a):
    import json
    from pathlib import Path

    from forjia.play.route import problems

    found = {}
    for raw in a.routes:
        try:
            found[raw] = problems(json.loads(Path(raw).read_text(encoding="utf-8")))
        except (OSError, ValueError) as exc:
            found[raw] = [f"cannot read: {exc}"]
    flat = [f"{name}: {p}" for name, items in found.items() for p in items]
    return checked(flat, f"{len(found)} routes are valid.", f"{len(flat)} route problems.",
                   {"routes": found})


def _run(a):
    if len(a.routes) > 1 or a.pending or a.seeds > 1:
        from forjia.play.batch import play_many

        return play_many(a.routes, a.engine, a.project, a.out, a.render, a.record, a.build,
                         a.dry_run, a.jobs, a.pending, a.seeds)
    from forjia.play.run import play

    return play(a.routes[0], a.engine, a.project, a.out, a.render, a.record, a.build, a.dry_run)


def _cases(a):
    from forjia.play.cases import write

    return write(a.plan, a.menus, a.input, a.profile or "pc", a.out, bool(a.profile), a.dry_run)


def _screens(a):
    from forjia.play.screens import capture

    return capture(a.platform, a.menus, a.input, a.screens, a.profile, a.out, a.engine, a.project,
                   a.build, a.jobs, a.dry_run)


def _check(a):
    from forjia.play.check import check

    return check(a.results, a.levels, a.first, a.full_game)


def _bridge(a):
    from forjia.play.install import install

    return install(a.engine, a.project, a.dry_run)


def _menu_files(parser) -> None:
    parser.add_argument("--menus", default="docs/menu-flow.json",
                        help="default: docs/menu-flow.json")
    parser.add_argument("--input", default="docs/qa/menu-input.json",
                        help="the game's controls and how play reaches its screens (feature-qa); "
                             "default: docs/qa/menu-input.json")


def register(sub) -> None:
    play = group(sub, "play", "A bot plays the game through its controls, in any engine.")
    parser = leaf(play, "validate", "Check play routes: only controls and state reads.",
                  _validate)
    parser.add_argument("routes", nargs="+", help="route JSON files")
    parser = leaf(play, "run", "Start the game with its bot bridge and play one or more routes.",
                  _run, dry_run=True)
    parser.add_argument("routes", nargs="+", help="route JSON files; several are played side by "
                        "side and every failure is reported at once")
    parser.add_argument("--engine", choices=["godot", "threejs", "web", "unity", "unreal"],
                        help="default: game.yaml engine.name")
    parser.add_argument("--project", help="engine project folder (default: from game.yaml)")
    parser.add_argument("--out", help="new folder for events, captures and result.json; "
                        "with several routes, the folder that gets one folder per route")
    parser.add_argument("--build", help="player build to run (Unity, Unreal), built web folder, "
                        "or another Godot binary")
    parser.add_argument("--render", action="store_true",
                        help="draw every frame. A browser game saves its captures without it; "
                             "the other engines need it for them. Without a graphics card it takes "
                             "many times longer")
    parser.add_argument("--record", action="store_true",
                        help="also record a video (Godot Movie Maker with --render, web) and the "
                             "sound the player hears (in the video; web: sound-1.webm)")
    parser.add_argument("--pending", action="store_true",
                        help="skip the routes whose newest run in --out passed")
    parser.add_argument("--jobs", type=int, help="runs at the same time (default: half the "
                        "processors, at most 4)")
    parser.add_argument("--seeds", type=int, default=1,
                        help="play each route that measures fun (random, single, greedy, rote, "
                        "fail-first) this many times, each with its own seed")
    parser = leaf(play, "cases", "Write the bot routes of the screens, buttons and cancels of the "
                  "test plan from the menu flow.", _cases, dry_run=True)
    parser.add_argument("plan", nargs="?", default="docs/qa/test-plan.json",
                        help="default: docs/qa/test-plan.json")
    _menu_files(parser)
    parser.add_argument("--profile", choices=["pc", "mobile"],
                        help="write this device in the routes and use its controls (default: the "
                             "pc controls and no device)")
    parser.add_argument("--out", help="another folder than the plan's, for a second profile")
    parser = leaf(play, "screens", "Capture every screen of the game at every resolution of "
                  "docs/platform.json.", _screens, dry_run=True)
    parser.add_argument("--platform", default="docs/platform.json",
                        help="default: docs/platform.json")
    _menu_files(parser)
    parser.add_argument("--screens", help="only these, joined by commas")
    parser.add_argument("--profile", choices=["pc", "mobile"], help="only this device")
    parser.add_argument("--out", help="default: .forjia/platform/captures")
    parser.add_argument("--engine", choices=["godot", "threejs", "web", "unity", "unreal"],
                        help="default: game.yaml engine.name")
    parser.add_argument("--project", help="engine project folder (default: from game.yaml)")
    parser.add_argument("--build", help="as in play run")
    parser.add_argument("--jobs", type=int, help="as in play run")
    parser = leaf(play, "check", "Is every level finishable from its start, without cheats?",
                  _check)
    parser.add_argument("results", nargs="+", help="result.json files or bot-run folders")
    parser.add_argument("--levels", help="docs/levels/progression.json (levels in play order)")
    parser.add_argument("--first", type=int, help="only the first N levels (a trial)")
    parser.add_argument("--full-game", action="store_true",
                        help="also require a passing run of the 'game' route (title to ending)")
    parser = leaf(play, "bridge", "Copy the bot bridge and a hooks template into the project.",
                  _bridge, dry_run=True)
    parser.add_argument("--engine", required=True, choices=["godot", "unity", "unreal", "web",
                                                            "threejs"])
    parser.add_argument("--project", help="project folder (default: nearest game.yaml)")
