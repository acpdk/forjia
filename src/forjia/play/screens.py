"""`forjia play screens`: a capture of every screen of the game at every resolution it is made for.

docs/platform.json lists the screens and the resolutions, and the menu flow says how to reach each
screen (forjia.play.menus), so nobody has to write a capture script per game. One route per
picture: the bot walks the menus as a player does, waits until the screen has settled and saves
`<device>-<W>x<H>-<screen>.png`, the names that `check_platform.py captures` reads. Beside it goes
what the bridge measured of that screen, the dump that `check_platform.py ui` reads.
"""

from __future__ import annotations

import json
import re
import shutil
import tempfile
import time
from pathlib import Path

from forjia.assets.png import read_header
from forjia.engines.godot.runtime import blank_check
from forjia.envelope import BadInput, Envelope, checked, ok
from forjia.locations import STATE_DIR_NAME, find_project
from forjia.play import menu_design, menus, ui_dumps
from forjia.play import route as routes
from forjia.play.batch import play_many
from forjia.play.run import BROWSER, engine_and_project

PLATFORM = "docs/platform.json"
SETTLE_S = 0.5  # for a screen's opening animation to end (common practice)
HUD = "hud"     # platform.json may name the overlay; the flow names the screen under it


def _wanted(plan: dict, only: list[str] | None, device: str | None) -> tuple[list[str], list]:
    screens, profiles = plan.get("screens"), plan.get("profiles")
    if not isinstance(screens, list) or not screens or \
            not all(isinstance(s, str) and routes.NAME_RE.match(s) for s in screens):
        raise BadInput("platform.json has no valid 'screens' list.",
                       next="check_platform.py plan docs/platform.json (platform-profile)")
    if not isinstance(profiles, list) or not all(
            isinstance(p, dict) and p.get("device") in menu_design.DEVICES
            and isinstance(p.get("resolutions"), list)
            and all(re.fullmatch(routes.RESOLUTION_RE, str(r)) for r in p["resolutions"])
            for p in profiles):
        raise BadInput("platform.json: every profile needs a device and its resolutions.",
                       next="check_platform.py plan docs/platform.json (platform-profile)")
    if unknown := sorted(set(only or []) - set(screens)):
        raise BadInput(f"--screens: {', '.join(unknown)} not in platform.json.",
                       {"screens": screens})
    sizes = [(p["device"], r) for p in profiles for r in p["resolutions"]
             if device in (None, p["device"])]
    if not sizes:
        raise BadInput(f"platform.json has no '{device}' profile with resolutions.")
    return only or screens, sizes


def _trail(maker: menus.Routes, flow: menu_design.Flow, spec: dict, screen: str) -> menus.Trail:
    """How to get to a screen of platform.json: one of the menu flow, or one of `captures`."""
    own = (spec.get("captures") or {}).get(screen)
    if own is None:
        if screen not in flow.screens and screen == HUD:
            screen = next((s for s in flow.screens if flow.kind(s) == "gameplay"), screen)
        if screen not in flow.screens:
            raise menu_design.ByHand(f"{screen} is not in the menu flow: add it to 'captures' in "
                                     "menu-input.json")
        if flow.kind(screen) in menu_design.AUTO_KINDS:
            return menus.Trail(spec["start"], {}, screen, steps=[
                {"wait": {"ui.screen": screen}, "timeout_s": menus.OPEN_S * 2}])
        return maker.reach(screen)
    steps = maker.steps_of(own, f"captures.{screen}")
    if own.get("start"):
        return menus.Trail(own["start"], {}, steps=steps, events=True,
                           timeout=menus.ROUTE_S * 2)
    trail = maker.reach(own.get("on") or flow.rest(flow.boot))
    trail.steps += steps
    trail.events = trail.events or bool(steps)
    return trail


def _route(maker: menus.Routes, trail: menus.Trail, screen: str, settles: bool) -> dict:
    trail = trail.copy()
    if settles:
        trail.steps.append({"sequence": [[[], SETTLE_S]]})
    trail.steps.append({"capture": screen})
    if not any("wait" in step for step in trail.steps):
        raise menu_design.ByHand(f"captures.{screen}: end its steps with a 'wait' for what is "
                                 "on screen")
    route = maker.route(f"screen.{screen}", trail)
    if not route["controls"]:  # the first screen needs no press, and a route names a control
        route["controls"] = {"back": maker.controls["back"]}
    return route


def capture(platform: str = PLATFORM, menu_flow: str = menu_design.MENUS,
            spec_path: str = menu_design.INPUT,
            only: str | None = None, device: str | None = None, out: str | None = None,
            engine: str | None = None, project: str | None = None, build: str | None = None,
            jobs: int | None = None, dry_run: bool = False) -> Envelope:
    plan = menu_design.read(platform, "Platform plan", "Write it with platform-profile")
    screens, sizes = _wanted(plan, [s.strip() for s in only.split(",")] if only else None, device)
    flow, spec = menu_design.load(menu_flow, spec_path)
    name, _ = engine_and_project(engine, project)
    state = (find_project() or Path.cwd()) / STATE_DIR_NAME / "platform"
    folder = Path(out) if out else state / "captures"
    dumps = folder / "ui" if out else state / "ui"
    todo, missing = {}, {}
    for kind in dict.fromkeys(d for d, _ in sizes):
        maker = menus.Routes(flow, spec, kind)
        if maker.touch and name not in BROWSER:
            raise BadInput(f"The bot has no finger in {name}: give 'controls.mobile' in "
                           f"{spec_path} the actions that move through the menus.")
        for screen in screens:
            try:
                settles = flow.kind(screen) not in menu_design.AUTO_KINDS \
                    if screen in flow.screens else True
                route = _route(maker, _trail(maker, flow, spec, screen), screen, settles)
            except menu_design.ByHand as why:
                missing[f"{kind} {screen}"] = str(why)
                continue
            for size in (r for d, r in sizes if d == kind):
                todo[f"{kind}-{size}-{screen}"] = {
                    **route, "resolution": size, **({"profile": kind} if name in BROWSER else {})}
    if invalid := [f"{k}: {p[0]}" for k, r in todo.items() if (p := routes.problems(r))]:
        raise BadInput(f"A step of {spec_path} is wrong.", {"problems": invalid})
    if dry_run:
        return ok(f"Would take {len(todo)} captures of {len(screens)} screens.",
                  {"captures": sorted(todo), "missing": missing, "out": str(folder),
                   "ui": str(dumps), "dry_run": True})
    problems = [f"{who}: {why}" for who, why in missing.items()]
    profiles = {p["device"]: p for p in plan["profiles"]}
    taken, unmeasured = _take(todo, state / "runs", folder, engine, project, build, jobs, problems,
                              name not in BROWSER, dumps, profiles) if todo else ([], [])
    warnings = [f"No UI dump of {', '.join(unmeasured)}: nothing on those screens could be "
                "measured, so the game writes them (platform-profile, UI dump format)."] \
        if unmeasured else []
    return checked(problems, f"Took {len(taken)} captures of {len(screens)} screens.",
                   f"{len(taken)} of {len(screens) * len(sizes)} captures taken; "
                   f"{len(problems)} problems.",
                   {"captures": taken, "missing": missing, "out": str(folder), "ui": str(dumps),
                    "unmeasured": unmeasured}, warnings,
                   next=f"check_platform.py captures {folder} --plan {platform} and "
                        f"check_platform.py ui {dumps} --plan {platform}, then look at them")


def _take(todo: dict, runs: Path, folder: Path, engine: str | None, project: str | None,
          build: str | None, jobs: int | None, problems: list[str], render: bool,
          dumps: Path, profiles: dict) -> tuple[list[str], list[str]]:
    """Play the routes and move each picture and its dump to their places. Old ones of a screen
    that could not be reached now are removed, or they would pass for new ones."""
    paths = []
    runs.mkdir(parents=True, exist_ok=True)
    # the name alone would be the same for two calls in one second
    work = Path(tempfile.mkdtemp(prefix=time.strftime("%Y%m%d-%H%M%S-"), dir=runs))
    (work / "routes").mkdir()
    folder.mkdir(parents=True, exist_ok=True)
    for name, route in todo.items():
        path = work / "routes" / f"{name}.json"
        path.write_text(json.dumps(route, indent=1), encoding="utf-8")
        paths.append(str(path))
    played = play_many(paths, engine, project, str(work / "runs"), render, build=build, jobs=jobs)
    problems += played.data.get("problems") or []
    taken, unmeasured = [], []
    for name, route in todo.items():
        shot = work / "runs" / name / "captures" / f"{route['level'].removeprefix('screen.')}.png"
        target = folder / f"{name}.png"
        target.unlink(missing_ok=True)
        dump = dumps / f"{name}.json"
        if not shot.is_file():
            if ui_dumps.ours(dump):
                dump.unlink()
            continue
        shutil.copyfile(shot, target)
        taken.append(str(target))
        device, size, screen = name.split("-", 2)
        if not ui_dumps.save(shot.with_suffix(".ui.json"), dump, screen, profiles[device], size):
            unmeasured.append(name)
        header = read_header(target)
        size = f"{header['width']}x{header['height']}"
        if size != route["resolution"]:
            problems.append(f"{name}: the picture is {size}")
        if blank_check(target)[0]:
            problems.append(f"{name}: the picture is one flat colour")
    return taken, unmeasured
