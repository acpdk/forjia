"""`forjia play run`: start the game with its bot bridge and let the bot play one route.

Godot needs nothing in the project but the hook node (the bridge is a `-s` script). The web
bridge drives a built folder or a local URL in headless Chromium through the project's own
Playwright, on a clock that runs as fast as the machine unless the route measures sound. Unity
and Unreal take a player build with the bridge source installed
(`forjia play bridge`). A game of ForjIA Engine has the bridge in its own program. The engine's
output goes to a log; its distinct errors are counted, and a run with errors does not pass.
"""

from __future__ import annotations

import json
import subprocess
import time
from pathlib import Path

from forjia.access import policy
from forjia.engines.godot.common import GD_DIR
from forjia.engines.godot.runtime import _display_prefix
from forjia.env.browser import downloaded_chromium
from forjia.env.tools import require_bun
from forjia.envelope import BadInput, Envelope, checked, ok
from forjia.lean.logdigest import digest_lines, severity
from forjia.locations import STATE_DIR_NAME, find_project
from forjia.play import ENGINES
from forjia.play import route as routes
from forjia.play.brain import Bot
from forjia.play.check import PROVING
from forjia.play.screen import screen_of
from forjia.play.session import BridgeError, Session
from forjia.project.game_file import load_game_or_empty

HERE = Path(__file__).resolve().parent
BROWSER = ("threejs", "web")
EXIT_GRACE_S = 30


DRY_RUN_ADDRESS = "127.0.0.1:<port>:<token>"

def godot_command(project: Path, route: dict, address: str, render: bool, record: Path | None,
                  build: str | None) -> list[str]:
    from forjia.engines.godot.backend import GodotBackend

    binary = build or GodotBackend(project).require_binary("let the bot play")
    args = [binary, "--path", str(project), "--fixed-fps", str(route["fps"])]
    prefix: list[str] = []
    if render:
        prefix = _display_prefix(route.get("resolution", "1920x1080"))
        args += ["--rendering-driver", "opengl3", "--audio-driver", "Dummy"]
        if "resolution" in route:
            args += ["--windowed", "--resolution", route["resolution"]]
        if record:
            args += ["--write-movie", str(record.with_suffix(".avi"))]
    else:
        args.append("--headless")
    return [*prefix, *args, "-s", str(GD_DIR / "bot_bridge.gd"), "--", route["start"], address]


def web_command(project: Path, route: dict, address: str, render: bool, record: Path | None,
                build: str | None) -> list[str]:
    bun = require_bun("let the bot play a web game",
                      ", then `bun add -d playwright` in the project")
    args = [bun, str(HERE / "bridges" / "web_bridge.mjs"), "--project", str(project),
            "--start", route["start"], "--address", address, "--fps", str(route["fps"]),
            "--pace", "real" if route.get("sound") or record else "fast",
            "--draw", "yes" if render or record else "no",
            "--screen", json.dumps(screen_of(route, project))]
    dist = build or (str(project / "dist") if (project / "dist").is_dir() else None)
    if not dist and not route["start"].startswith(("http://", "https://")):
        raise BadInput(f"The route starts at '{route['start']}', a page of the built game, and "
                       "there is no dist/ folder. Run `forjia engine build` first, or pass --build "
                       "with the folder of another build.")
    if dist:
        args += ["--dist", dist]
    if record:
        args += ["--video", str(record.parent)]
    if other := downloaded_chromium():
        args += ["--chromium", other]
    return args


def unity_command(project: Path, route: dict, address: str, render: bool, record: Path | None,
                  build: str | None) -> list[str]:
    if not build:
        raise BadInput("Unity: pass --build with the player executable built with the bridge "
                       "(forjia play bridge --engine unity).")
    args = [build, "-forjiaBot", address, "-forjiaStart", route["start"], "-logFile", "-"]
    if "resolution" in route:
        width, height = route["resolution"].split("x")
        args += ["-screen-width", width, "-screen-height", height, "-screen-fullscreen", "0"]
    return args + ([] if render else ["-batchmode", "-nographics"])


def unreal_command(project: Path, route: dict, address: str, render: bool, record: Path | None,
                   build: str | None) -> list[str]:
    if not build:
        raise BadInput("Unreal: pass --build with the packaged game executable, or the "
                       "UnrealEditor executable to play the project with -game; either built "
                       "with the bridge (forjia play bridge --engine unreal).")
    args = [build]
    if Path(build).stem.startswith("UnrealEditor"):
        uprojects = sorted(project.glob("*.uproject"))
        if not uprojects:
            raise BadInput(f"No .uproject in {project}; pass --project.")
        args += [str(uprojects[0]), "-game"]
    args += [route["start"], f"-ForjiaBot={address}", "-unattended", "-stdout",
             "-FullStdOutLogOutput", "-UseFixedTimeStep", f"-FPS={route['fps']}"]
    if "resolution" in route:
        width, height = route["resolution"].split("x")
        args += [f"-ResX={width}", f"-ResY={height}", "-windowed"]
    return args + ([] if render else ["-nullrhi"])


def forjia_command(project: Path, route: dict, address: str, render: bool, record: Path | None,
                   build: str | None) -> list[str]:
    """The game's own `bot` command. It draws only the captures, so `render` changes nothing."""
    from forjia.engines.forjia.files import existing_scene
    from forjia.engines.forjia.game import built_game

    program = build
    if not program:
        program = "<the compiled game>" if address == DRY_RUN_ADDRESS else str(built_game(project))
    args = [program, "bot", f"scenes/{existing_scene(project, route['start']).name}",
            "--address", address, "--fps", str(route["fps"])]
    if (project / "sounds.json").is_file():
        args += ["--sounds", "sounds.json"]
    if "resolution" in route:
        width, height = route["resolution"].split("x")
        args += ["--width", width, "--height", height]
    if record:
        args += ["--save-inputs", str(record.with_suffix(".json").resolve())]
    return args


COMMANDS = {"godot": godot_command, "threejs": web_command, "web": web_command,
            "unity": unity_command, "unreal": unreal_command,
            "forjia": forjia_command}


def engine_and_project(engine: str | None, project: str | None) -> tuple[str, Path]:
    game = load_game_or_empty()
    name = engine or (game.get("engine") or {}).get("name")
    if name not in COMMANDS:
        raise BadInput(f"The bot plays {', '.join(ENGINES)}; got '{name}'. Pass --engine.",
                       {"engines": list(ENGINES)})
    root = Path(project).resolve() if project else (find_project() or Path.cwd())
    sub = (game.get("engine") or {}).get("path")
    if not project and sub:
        root = (root / sub).resolve()
    return name, root


def _out_dir(out: str | None, route: dict) -> Path:
    if out:
        folder = Path(out)
    else:
        base = (find_project() or Path.cwd()) / STATE_DIR_NAME / "bot-runs"
        folder = base / f"{route['level']}-{route['policy']}-{time.strftime('%Y%m%d-%H%M%S')}"
    if folder.exists() and any(folder.iterdir()):
        raise BadInput(f"{folder} already holds a run; give a new --out folder.")
    return folder


def _missing_controls(route: dict, hello: dict) -> list[str]:
    known = hello.get("actions")
    if not isinstance(known, list) or not known:
        return []
    return sorted(n for n in routes.control_names(route["controls"])
                  if n not in known and not n.startswith(("/", routes.TOUCH, routes.PHONE)))


def _screen(name: str, root: Path, route: dict) -> dict | None:
    """The screen of a browser game. The other engines open a window of the route's `resolution`;
    their bridges have no touch and no device profile yet."""
    names = routes.control_names(route["controls"])
    if name in BROWSER:
        screen = screen_of(route, root)
        if routes.BACK in names and not screen["touch"]:
            raise BadInput(f"Only a mobile profile has {routes.BACK}; this route plays on "
                           f"'{screen['profile']}'.")
        return screen
    asked = ["'profile'"] if "profile" in route else []
    asked += [f"control '{c}'" for c in sorted(names)
              if c.startswith((routes.TOUCH, routes.PHONE))]
    if asked:
        raise BadInput(f"Only browser games take {', '.join(asked)} in a route; this game runs "
                       f"in {name}.")
    return None


def play(route_path: str, engine: str | None = None, project: str | None = None,
         out: str | None = None, render: bool = False, record: bool = False,
         build: str | None = None, dry_run: bool = False) -> Envelope:
    return play_route(routes.load(route_path), engine, project, out, render, record, build,
                      dry_run)


def play_route(route: dict, engine: str | None = None, project: str | None = None,
               out: str | None = None, render: bool = False, record: bool = False,
               build: str | None = None, dry_run: bool = False) -> Envelope:
    name, root = engine_and_project(engine, project)
    screen = _screen(name, root, route)
    folder = _out_dir(out, route)
    recording = (folder / "replay") if record else None
    if dry_run:
        # No session: a dry run opens no socket and starts nothing.
        shown = COMMANDS[name](root, route, DRY_RUN_ADDRESS, render, recording, build)
        return ok(f"Would start {name} and play {route['level']} ({route['policy']}).",
                  {"command": shown, "out": str(folder), "dry_run": True})
    policy.require("run", root)
    result, real_waits = _launch(name, root, route, folder, render, recording, build)
    if real_waits and not result.get("passed") and route["policy"] in PROVING:
        # The page waits for something only real time brings: the fast clock may be the fault.
        result, _ = _launch(name, root, {**route, "sound": True}, folder, render, recording,
                            build)
        why = "the page waits for a CSS animation or a media file"
        result["replayed"] = f"in real time: {why}"
        result.setdefault("clock", {})["why"] = why
    if screen:
        result["screen"] = screen
    return _finish(result, folder, folder / "engine.log", route.get("expected_errors", []))


def _launch(name: str, root: Path, route: dict, folder: Path, render: bool,
            recording: Path | None, build: str | None) -> tuple[dict, bool]:
    """Play the route once. Also says whether the page waits for something in real time."""
    session = Session()
    try:
        command = COMMANDS[name](root, route, session.address(), render, recording, build)
        folder.mkdir(parents=True, exist_ok=True)
        (folder / "route.json").write_text(json.dumps(route, indent=1), encoding="utf-8")
        with (folder / "engine.log").open("w", encoding="utf-8", errors="replace") as log_file:
            process = subprocess.Popen(command, cwd=root, stdin=subprocess.DEVNULL,
                                       stdout=log_file, stderr=subprocess.STDOUT)
            try:
                result = _play(session, process, route, folder)
            finally:
                session.close()
                try:
                    process.wait(timeout=EXIT_GRACE_S)
                except subprocess.TimeoutExpired:
                    process.kill()
                    process.wait()
    finally:
        session.close(quit_game=False)
    if session.hello:
        result["clock"] = _clock(session, route, result.get("seconds"))
    if recording and (sounds := sorted(folder.glob("sound-*.webm"))):
        result["sound_files"] = [str(p) for p in sounds]
    if recording and (inputs := recording.with_suffix(".json")).is_file():
        result["input_log"] = str(inputs)
    return result, session.real_waits


def _clock(session: Session, route: dict, played_s: float | None) -> dict:
    """Which clock the game ran on and why: real time only when something asks for it."""
    pace = "lockstep" if session.hello.get("lockstep", True) else session.hello.get("pace")
    if pace != "real":
        return {"pace": pace, "why": "every tick has its exact length"}
    clock = {"pace": pace, "why": "the run is recorded as video"}
    if route["sound"]:
        clock["why"] = "the route measures the sound"
        if route["level"] == routes.GAME_LEVEL:
            clock["why"] += ", the default of a route whose level is 'game'"
    if played_s:
        clock["real_s_per_game_s"] = round(session.wall_s / played_s, 2)
    return clock


def _real_time_hint(result: dict) -> str:
    """Why a hold or a drag may have missed: in real time a slow machine makes each tick longer
    than the route says."""
    clock = result.get("clock") or {}
    if clock.get("pace") != "real" or result.get("outcome") not in ("stuck", "timeout"):
        return ""
    hint = (f"; it played in real time ({clock['why']}) and each planned second took "
            f"{clock.get('real_s_per_game_s', 1)} s, so a timed hold or drag is not exact")
    return hint if "replayed" in result else \
        hint + ': "sound": false in the route plays it on an exact clock, and another route can ' \
               "measure the sound"


def _play(session: Session, process, route: dict, folder: Path) -> dict:
    try:
        hello = session.accept(process)
    except BridgeError as exc:
        return {"level": route["level"], "outcome": "error", "passed": False,
                "reason": exc.summary, "policy": route["policy"], "cheats": False}
    missing = _missing_controls(route, hello)
    if missing:
        return {"level": route["level"], "outcome": "error", "passed": False,
                "policy": route["policy"], "cheats": False,
                "reason": f"the game has no input action named {', '.join(missing)}"}
    bot = Bot(session, route, folder)
    try:
        return bot.run()
    except BridgeError as exc:
        return {**bot.result(_error(exc.summary), folder / "events.jsonl")}


def _error(reason: str):
    from forjia.play.player import Outcome

    return Outcome("error", reason)


def _without(lines, expected: list[str], came: set[str]):
    """The log with the errors a test case expects left blank; `came` gets the ones it had."""
    for line in lines:
        hit = [text for text in expected if text in line and severity(line) == "error"]
        came.update(hit)
        yield "\n" if hit else line


RESULT_FORMAT = 1  # other programs read result.json (docs/EDITOR-CONTRACT.md)


def _finish(result: dict, folder: Path, log_path: Path, expected: list[str]) -> Envelope:
    groups: dict = {}
    came: set[str] = set()
    with log_path.open(encoding="utf-8", errors="replace") as handle:
        digest_lines(_without(handle, expected, came), log_path.name, groups)
    errors = [g for g in groups.values() if g["severity"] == "error"]
    result["log"] = str(log_path)
    if hint := _real_time_hint(result):
        result["reason"] += hint
    result["log_errors"] = [f"{g['count']}x {g['sample']}" for g in errors[:5]]
    if errors and result.get("passed"):
        result["passed"] = False
        result["reason"] += f"; the engine logged {len(errors)} distinct errors"
    if expected:
        result["expected_errors"] = sorted(came)
        never = [text for text in expected if text not in came]
        if never and result.get("passed"):
            result["passed"] = False
            result["reason"] += "; the failure this case is about never happened: its log has no " \
                                f"'{never[0]}'"
    result = {"format": RESULT_FORMAT, **result}
    (folder / "result.json").write_text(json.dumps(result, indent=1), encoding="utf-8")
    problems = [] if result.get("passed") else [_explain(result)]
    clock = result.get("clock") or {}
    slow = f" Played in real time: {clock['why']}." if clock.get("pace") == "real" else ""
    return checked(problems, f"The bot finished {result['level']} in {result.get('seconds')} s "
                   f"without cheats or errors.{slow}", _explain(result),
                   {**result, "result": str(folder / "result.json")},
                   next=None if result.get("passed") else
                   "Open data.captures (the _failure capture) and data.events at the end.")


def _explain(result: dict) -> str:
    step = result.get("failed_step")
    where = f" at step {step['index']} ({step['op']} {json.dumps(step['arg'])})" if step else ""
    return f"{result['level']}: {result['outcome']}{where}: {result['reason']}."
