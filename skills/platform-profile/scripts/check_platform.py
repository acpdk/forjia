#!/usr/bin/env python3
"""Check that the game is really built for each device it ships on: PC and mobile are not alike.

The brief (.forjia/brief.json) or game.yaml names the devices, their screens and orientation:

  "platform": {"profiles": [
     {"device": "pc", "orientation": "landscape", "resolutions": ["1920x1080"]},
     {"device": "mobile", "orientation": "portrait", "resolutions": ["1080x2400", "1536x2048"]}]}

The platform plan (docs/platform.json, written in the design phase) turns each profile into
rules a worker and a bot can test: input per action, UI sizes, session, performance, levels,
and how the mechanics change. Format and defaults: references/profiles.md.

Subcommands (each prints one JSON object with --json):
  brief FILE                       the "platform" object of a brief or of game.yaml (JSON) is
                                   valid and agrees with its targets (game.yaml's answers file,
                                   .forjia/answers.json, holds it under "game")
  plan PLAN --brief FILE           every profile of the brief is planned on every axis, each
                                   device's rules hold (touch on mobile, keyboard and mouse on
                                   PC, sizes, session, budgets), and a mobile profile is never
                                   the PC one with touch added; a game for phone browsers also
                                   names its 'browser_page', the size left between the bars
                                   (--built: the game is being built, so the rules a design
                                   made with an older ForjIA never met are listed in 'later'
                                   and only warn; the delivery stage checks without it)
  ui DUMP... --plan PLAN           UI layout dumps from the engine: every planned screen at every
                                   resolution of its device, touch targets and text big enough,
                                   nothing outside the screen or the phone's safe area
                                   (--screens a,b judges and asks for only those screens, so a
                                   task proves the ones it owns while others are not built)
  captures DIR --plan PLAN         DIR holds <device>-<W>x<H>-<screen>.png for every resolution
                                   of every profile for every planned screen, each PNG at its
                                   stated size (also takes --screens)

Exit codes: 0 pass, 1 problems found, 2 bad input. Python 3.10+, standard library only.
"""

from __future__ import annotations

import argparse
import json
import math
import re
import struct
import sys
import traceback
from pathlib import Path

for stream in (sys.stdout, sys.stderr):
    if hasattr(stream, "reconfigure"):
        stream.reconfigure(encoding="utf-8")

DEVICES = ("pc", "mobile")
ORIENTATIONS = ("landscape", "portrait")
PC_TARGETS = {"windows", "linux", "macos", "web", "steamdeck"}
PHONE_TARGETS = {"android", "ios"}
MOBILE_TARGETS = PHONE_TARGETS | {"web"}  # a phone browser game is a mobile profile on web
RES_RE = re.compile(r"^([1-9]\d{2,4})x([1-9]\d{2,4})$")
CAPTURE_RE = re.compile(r"^(pc|mobile)-(\d+x\d+)-([a-z0-9][a-z0-9_-]*)\.png$")
AXES = ("input", "ui", "session", "performance", "levels", "mechanics")
BASE_DPI = 160  # Android density-independent pixel: 1 dp is 1 px at 160 dpi
MIN_TARGET_DP = 48  # Android accessibility help, touch target size (~9 mm; Apple's 44 pt fits)
MIN_SPACING_DP = 8  # same page: targets separated by 8 dp or more
MIN_CELL_DP = 28  # a cell of a grid of adjacent cells: Apple's least size of a control, 28 pt
MAX_REFERENCE_DP = 360  # width of the narrow phones still common (skill-sources.md)
PHONE_SHAPE = 1.6  # long side over short side of a phone; a tablet is squarer
# Most of a phone's height that its browser leaves the page, over what Playwright's device list
# gives for current phones (skill-sources.md): 0.77 to 0.79 portrait, 0.87 landscape on iPhones.
PAGE_HEIGHT_MAX = {"portrait": 0.85, "landscape": 0.88}
PC_TEXT_PX_1080 = 18  # Xbox Accessibility Guideline 101: PC text, 18 px at 1080p
MOBILE_TEXT_PX_PER_100_DPI = 18  # XAG 101, mobile: 18 px at 100 dpi, scaled linearly
# A phone's `dpi` is the density its system rounds to, which sizes controls in dp; its real pixels
# per inch, `ppi`, are what a reader sees. Common phones stay above this share (common practice).
MIN_PPI_OF_DPI = 0.8
MAX_TOUCHES = 2  # one per thumb; common practice
MOBILE_SESSION_MAX_MIN = 10  # a phone game is played in short breaks; common practice
MOBILE_HEADROOM_PCT = 20  # engine-optimization, mobile-and-handheld: 20-30 % of the frame free
SOAK_MINUTES = 10  # performance-budgets soak rule: thermal throttling shows after minutes
MOBILE_FPS = (30, 60)  # caps that divide a 60 Hz display; engine-optimization reference
ASPECT_SPREAD = 1.15  # tall phones (~20:9) to 16:9 phones and 4:3 tablets; common practice
PC_ONLY_WORDS = ("click", "mouse", "keyboard", "wasd", "key ", "gamepad", "trigger")
MECHANIC_WORDS = ("aim", "timing", "window", "level", "room", "session", "save", "timer",
                  "speed", "difficulty", "simultaneous", "assist")
MIN_DUMP_DPI = 160  # the dp baseline; phones and tablets sold today are denser; common practice
MAX_BYTES = 5_000_000
PLACEHOLDER_RE = re.compile(r"<[a-z][^>]*>", re.IGNORECASE)


class InputError(Exception):
    pass


def read_json(path: Path, what: str):
    if not path.is_file():
        raise InputError(f"{what} not found: {path}")
    if path.stat().st_size > MAX_BYTES:
        raise InputError(f"{path.name}: larger than 5 MB; not a {what}")
    try:
        return json.loads(path.read_text(encoding="utf-8-sig"))
    except (json.JSONDecodeError, UnicodeDecodeError, RecursionError) as exc:
        raise InputError(f"cannot read {path} as JSON: {exc}") from exc


def size_of(text) -> tuple[int, int] | None:
    match = RES_RE.fullmatch(text) if isinstance(text, str) else None
    return (int(match[1]), int(match[2])) if match else None


def number(value) -> bool:
    return (isinstance(value, (int, float)) and not isinstance(value, bool)
            and math.isfinite(value))


def res_list(prof: dict) -> list[str]:
    """A profile's resolutions as strings; anything else is reported by resolution_problems."""
    value = prof.get("resolutions")
    return [r for r in value if isinstance(r, str)] if isinstance(value, list) else []


def part(prof: dict, key: str) -> dict:
    """A section of a profile, or an empty one when it is missing or not an object."""
    value = prof.get(key)
    return value if isinstance(value, dict) else {}


def span(value) -> tuple[float, float] | None:
    """A [min, max] range of positive numbers, as sessions and levels give their minutes."""
    if (isinstance(value, list) and len(value) == 2 and all(number(v) for v in value)
            and 0 < value[0] <= value[1]):
        return float(value[0]), float(value[1])
    return None


# ---------------------------------------------------------------- brief


def platform_of(doc) -> dict:
    """The platform object of a brief, or of game.yaml read as JSON (under 'game')."""
    if not isinstance(doc, dict):
        raise InputError("the brief must be a JSON object")
    if "platform" in doc:
        return doc["platform"]
    if isinstance(doc.get("game"), dict) and "platform" in doc["game"]:
        return doc["game"]["platform"]
    return {}


def targets_of(doc) -> list:
    if isinstance(doc.get("targets"), list):
        return doc["targets"]
    game = doc.get("game")
    return game.get("targets", []) if isinstance(game, dict) else []


def profile_problems(platform, targets: list | None = None) -> list[str]:
    """Problems with a brief's platform object; shared with orchestrate.py check-brief."""
    if not isinstance(platform, dict) or not isinstance(platform.get("profiles"), list) \
            or not platform["profiles"]:
        return ["'platform.profiles' must list at least one device profile (gamedev-start asks "
                "it; the default is PC at 1920x1080, landscape)"]
    found, seen = [], set()
    for index, prof in enumerate(platform["profiles"]):
        where = f"platform.profiles[{index}]"
        if not isinstance(prof, dict):
            found.append(f"{where} must be an object")
            continue
        device = prof.get("device")
        if device not in DEVICES:
            found.append(f"{where}.device must be pc or mobile; got {device!r}")
            continue
        if device in seen:
            found.append(f"{where}: {device} appears twice; one profile per device")
        seen.add(device)
        orientation = prof.get("orientation", "landscape" if device == "pc" else None)
        if orientation not in ORIENTATIONS:
            found.append(f"{where}.orientation must be landscape or portrait"
                         + (" (a phone game chooses one)" if device == "mobile" else ""))
        found += resolution_problems(where, prof.get("resolutions"), orientation)
    if targets is not None:
        names = {t for t in targets if isinstance(t, str)}
        if "mobile" in seen and not names & MOBILE_TARGETS:
            found.append("a mobile profile needs android, ios or web in 'targets'")
        if names & PHONE_TARGETS and "mobile" not in seen:
            found.append("'targets' has android or ios but there is no mobile profile: a phone "
                         "game is designed for touch, not ported")
        if "pc" in seen and not names & PC_TARGETS:
            found.append("a pc profile needs windows, linux, macos, web or steamdeck in "
                         "'targets'")
    return found


def resolution_problems(where: str, resolutions, orientation) -> list[str]:
    if not isinstance(resolutions, list) or not resolutions:
        return [f"{where}.resolutions must list at least one WIDTHxHEIGHT; the first is the "
                "base the UI is laid out at"]
    found = []
    for res in resolutions:
        size = size_of(res)
        if size is None:
            found.append(f"{where}: resolution {res!r} must be WIDTHxHEIGHT, as 1920x1080")
        elif orientation == "landscape" and size[0] < size[1]:
            found.append(f"{where}: {res} is portrait in a landscape profile")
        elif orientation == "portrait" and size[0] > size[1]:
            found.append(f"{where}: {res} is landscape in a portrait profile")
    if len(set(map(str, resolutions))) != len(resolutions):
        found.append(f"{where}: a resolution is listed twice")
    return found


# ---------------------------------------------------------------- plan


def planned_devices(platform) -> list:
    profiles = platform.get("profiles") if isinstance(platform, dict) else None
    return profiles if isinstance(profiles, list) else []


def placeholders(value) -> list[str]:
    if isinstance(value, dict | list):
        rows = value.items() if isinstance(value, dict) else enumerate(value)
        return [p for key, item in rows if key != "_comment" for p in placeholders(item)]
    return [value] if isinstance(value, str) and PLACEHOLDER_RE.search(value) else []


def page_problems(prof: dict, orientation: str) -> list[str]:
    """A browser shows its own bars, so the page is as wide as the phone and shorter."""
    page = prof.get("browser_page")
    size = size_of(page)
    phones = [s for r in res_list(prof) if r != page and (s := size_of(r))
              and max(s) / min(s) >= PHONE_SHAPE]
    if not phones:
        return []
    phone = min(phones, key=lambda s: max(s) / min(s))
    share = PAGE_HEIGHT_MAX.get(orientation, PAGE_HEIGHT_MAX["portrait"])
    if size and page in res_list(prof) and size[0] in {p[0] for p in phones} \
            and size[1] / size[0] <= share * phone[1] / phone[0]:
        return []
    return [f"browser_page must name the resolution of the page between the browser's own bars, "
            f"also listed in resolutions: as wide as a listed phone and at most {share:.0%} of the "
            f"height of the squarest one ({phone[0]}x{int(share * phone[1])} for "
            f"{phone[0]}x{phone[1]}); got {page!r}"]


def reference_problems(prof: dict) -> list[str]:
    """A test phone wider than the common ones, or with impossible pixels per inch."""
    reference, found = part(prof, "reference_screen"), []
    dpi = reference.get("dpi")
    size = size_of(reference.get("resolution")) or size_of((res_list(prof) or [None])[0])
    if number(dpi) and dpi >= 100 and size:
        width_dp = min(size) * BASE_DPI / dpi
        if width_dp > MAX_REFERENCE_DP:
            found.append(f"reference_screen is {width_dp:.0f} dp wide, and controls sized on it "
                         f"are too small on the common {MAX_REFERENCE_DP} dp phones: at "
                         f"{min(size)} px wide give at least "
                         f"{math.ceil(min(size) * BASE_DPI / MAX_REFERENCE_DP)} dpi")
    if "ppi" in reference and not physical_ppi(reference):
        found.append("reference_screen.ppi must be the test phone's real pixels per inch, at least "
                     f"{MIN_PPI_OF_DPI:.0%} of its dpi")
    return found


def later_problems(plan: dict, wanted: dict, targets) -> tuple[list[str], list[str]]:
    """The rules newer than some designs: `--built` turns them into warnings. A new rule for the
    plan goes here, or the flow locks the code of every game that is already being built."""
    found, warnings = [f"template placeholder left: {p[:60]}" for p in placeholders(plan)], []
    for prof in plan["profiles"]:
        if not isinstance(prof, dict) or prof.get("device") != "mobile" or "mobile" not in wanted:
            continue
        found += [f"mobile: {p}" for p in reference_problems(prof)]
        if "web" in targets:
            page = [f"mobile: {p}" for p in
                    page_problems(prof, wanted["mobile"].get("orientation", "landscape"))]
            # With an app target too, only the person knows if phones also open the web build.
            if PHONE_TARGETS & {t for t in targets if isinstance(t, str)}:
                warnings += [f"{p} (only if phones open the web build)" for p in page]
            else:
                found += page
    return found, warnings


def wanted_devices(platform) -> dict:
    """The brief's profiles by device."""
    return {p["device"]: p for p in planned_devices(platform) if isinstance(p, dict)
            and p.get("device") in DEVICES}


def plan_problems(plan, platform) -> tuple[list[str], list[str]]:
    if not isinstance(plan, dict) or not isinstance(plan.get("profiles"), list):
        raise InputError("the platform plan must be an object with a 'profiles' list")
    found, warnings = [], []
    if not isinstance(plan.get("screens"), list) or not plan["screens"] or \
            not all(isinstance(x, str) and x.strip() for x in plan["screens"]):
        found.append("'screens' must list every screen of the game (title, hud, pause...); "
                     "ui dumps and captures must show each at every resolution")
    planned = {p["device"]: p for p in plan["profiles"] if isinstance(p, dict)
               and p.get("device") in DEVICES}
    for p in plan["profiles"]:
        if not isinstance(p, dict) or p.get("device") not in DEVICES:
            found.append(f"profile {str(p)[:40]}: device must be pc or mobile")
    wanted = wanted_devices(platform)
    for device in wanted.keys() - planned.keys():
        found.append(f"{device}: in the brief but not planned")
    for device in planned.keys() - wanted.keys():
        found.append(f"{device!s}: planned but not in the brief")
    for device, prof in planned.items():
        if device not in wanted:
            continue
        where = device
        brief = wanted[device]
        orientation = brief.get("orientation", "landscape")
        if prof.get("orientation", orientation) != orientation:
            found.append(f"{where}: orientation differs from the brief's {orientation}")
        found += resolution_problems(where, prof.get("resolutions"), orientation)
        missing = [r for r in res_list(brief) if r not in res_list(prof)]
        if missing:
            found.append(f"{where}: brief resolutions not planned: {', '.join(missing)}")
        for axis in AXES:
            if axis not in prof:
                found.append(f"{where}: no '{axis}' section; every device decides it")
        rules = mobile_rules if device == "mobile" else pc_rules
        more, warn = rules(prof)
        found += [f"{where}: {p}" for p in more]
        warnings += [f"{where}: {w}" for w in warn]
    found += sameness_problems(planned)
    return found, warnings


def actions_of(prof: dict) -> list[dict]:
    actions = part(prof, "input").get("actions")
    return [a for a in actions if isinstance(a, dict)] if isinstance(actions, list) else []


def schemes_of(prof: dict) -> list:
    schemes = part(prof, "input").get("schemes", [])
    return [s for s in schemes if isinstance(s, str)] if isinstance(schemes, list) else []


def or_default(value, default: float) -> float:
    return value if number(value) and value > 0 else default


def common_rules(prof: dict, scheme: str) -> list[str]:
    found = []
    schemes = schemes_of(prof)
    if scheme not in schemes:
        found.append(f"input.schemes must include {scheme}")
    actions = actions_of(prof)
    if not actions:
        found.append("input.actions must list every game action with its binding per scheme")
    for act in actions:
        name = act.get("action", "?")
        for each in schemes:
            if not (isinstance(act.get(each), str) and act[each].strip()):
                found.append(f"action {name!r} has no {each} binding")
    session = span(part(prof, "session").get("minutes"))
    levels = span(part(prof, "levels").get("minutes"))
    if session is None:
        found.append("session.minutes must be [min, max] minutes of one sitting")
    if levels is None:
        found.append("levels.minutes must be [min, max] minutes to finish one level")
    if session and levels and levels[1] > session[1]:
        found.append(f"a level can last {levels[1]:g} min, longer than a {session[1]:g} min "
                     "session: shorten levels or add checkpoints")
    if not isinstance(prof.get("mechanics"), list):
        found.append("mechanics must list how the rules change on this device (may be empty "
                     "only on pc)")
    perf = part(prof, "performance")
    if not number(perf.get("fps")):
        found.append("performance.fps must be the frame rate held at the base resolution")
    return found


def pc_rules(prof: dict) -> tuple[list[str], list[str]]:
    found, warnings = common_rules(prof, "keyboard_mouse"), []
    schemes = schemes_of(prof)
    if "gamepad" not in schemes:
        warnings.append("no gamepad scheme: many PC players use one (Steam Input)")
    base = size_of((res_list(prof) or [None])[0])
    text_px = part(prof, "ui").get("min_text_px")
    need = PC_TEXT_PX_1080 * (base[1] / 1080 if base else 1)
    if not number(text_px) or text_px < need:
        found.append(f"ui.min_text_px must be at least {need:g} at the base resolution "
                     "(XAG 101: 18 px at 1080p)")
    fps = part(prof, "performance").get("fps")
    if number(fps) and fps < 60:
        warnings.append(f"performance.fps {fps:g}: PC players expect 60 at the base resolution")
    return found, warnings


def physical_ppi(reference: dict) -> float | None:
    ppi, dpi = reference.get("ppi"), reference.get("dpi")
    return ppi if number(ppi) and number(dpi) and ppi >= dpi * MIN_PPI_OF_DPI else None


def mobile_rules(prof: dict) -> tuple[list[str], list[str]]:
    found, warnings = common_rules(prof, "touch"), []
    for act in actions_of(prof):
        touches = act.get("touches", 1)
        if not number(touches) or touches > MAX_TOUCHES:
            found.append(f"action {act.get('action', '?')!r} needs {touches} fingers at once; "
                         f"at most {MAX_TOUCHES} (one per thumb)")
        binding = f" {act.get('touch', '')} ".lower()
        if "hover" in binding:
            found.append(f"action {act.get('action', '?')!r} uses hover: a finger cannot hover")
        pc_words = [w.strip() for w in PC_ONLY_WORDS if w in binding]
        if pc_words:
            found.append(f"action {act.get('action', '?')!r}: touch binding names "
                         f"{', '.join(pc_words)}; describe the gesture or on-screen control")
    ui = part(prof, "ui")
    reference = part(prof, "reference_screen")
    dpi = reference.get("dpi")
    if not number(dpi) or dpi < 100:
        found.append("reference_screen.dpi must give the test phone's density (for example 480)")
        dpi = None
    if not number(ui.get("min_target_dp")) or ui["min_target_dp"] < MIN_TARGET_DP:
        found.append(f"ui.min_target_dp must be at least {MIN_TARGET_DP} (about 9 mm)")
    if not number(ui.get("min_spacing_dp")) or ui["min_spacing_dp"] < MIN_SPACING_DP:
        found.append(f"ui.min_spacing_dp must be at least {MIN_SPACING_DP}")
    if ppi := physical_ppi(reference) or dpi:
        need = MOBILE_TEXT_PX_PER_100_DPI * ppi / 100
        if not number(ui.get("min_text_px")) or ui["min_text_px"] < need:
            found.append(f"ui.min_text_px must be at least {need:g} at {ppi:g} pixels per inch "
                         "(XAG 101: 18 px at 100 dpi, scaled)")
    if ui.get("hover", False):
        found.append("ui.hover must be false: no tooltip or menu may need a pointer to hover")
    if prof.get("safe_area") is not True:
        found.append("safe_area must be true: notches, rounded corners and the home bar")
    ratios = [max(s) / min(s) for r in res_list(prof) if r != prof.get("browser_page")
              and (s := size_of(r))]
    if not ratios or max(ratios) / min(ratios) < ASPECT_SPREAD:
        found.append("resolutions must cover screen shapes at least 15 % apart (a tall phone "
                     "and a tablet or 16:9 phone), not two phones of almost the same shape")
    session = part(prof, "session")
    minutes = span(session.get("minutes"))
    if minutes and minutes[1] > MOBILE_SESSION_MAX_MIN:
        found.append(f"session.minutes up to {minutes[1]:g}: a phone session ends within "
                     f"{MOBILE_SESSION_MAX_MIN} min, so the game must be fun in that time")
    if session.get("interruptible") is not True:
        found.append("session.interruptible must be true: pause and save when the app leaves "
                     "the screen (a call, a lock), resume where the player was")
    perf = part(prof, "performance")
    if number(perf.get("fps")) and perf["fps"] not in MOBILE_FPS:
        found.append(f"performance.fps must be 30 or 60 (a cap the phone holds), not "
                     f"{perf['fps']:g}")
    if not number(perf.get("headroom_pct")) or perf["headroom_pct"] < MOBILE_HEADROOM_PCT:
        found.append(f"performance.headroom_pct must be at least {MOBILE_HEADROOM_PCT}: "
                     "phones slow down when hot")
    if not number(perf.get("soak_minutes")) or perf["soak_minutes"] < SOAK_MINUTES:
        found.append(f"performance.soak_minutes must be at least {SOAK_MINUTES}")
    for key in ("memory_mb", "download_mb"):
        if not number(perf.get(key)) or perf[key] <= 0:
            found.append(f"performance.{key} must be a budget in MB")
    mechanics = prof.get("mechanics")
    if isinstance(mechanics, list) and not mechanics:
        found.append("mechanics is empty: say how the rules change for touch and short "
                     "sessions (aim help, fewer simultaneous actions, shorter levels...)")
    actions = {str(a.get("action", "")).lower() for a in actions_of(prof)} - {""}
    for item in mechanics if isinstance(mechanics, list) else []:
        text = str(item).lower()
        if not any(w in text for w in MECHANIC_WORDS) and not any(a in text for a in actions):
            found.append(f"mechanic {str(item)[:40]!r} names no action and no rule (aim, "
                         "timing, level, room, session, save...): say what changes")
    return found, warnings


def sameness_problems(planned: dict) -> list[str]:
    """With PC and mobile both planned, the phone version must not be the PC one reskinned."""
    if not {"pc", "mobile"} <= planned.keys():
        return []
    pc, mobile = planned["pc"], planned["mobile"]
    found = []
    for axis in ("session", "levels", "ui", "performance"):
        if axis in pc and pc.get(axis) == mobile.get(axis):
            found.append(f"pc and mobile have the same {axis}: a phone game is not the PC game "
                         "on a small screen")
    names = {a.get("action") for a in actions_of(pc)}, {a.get("action") for a in actions_of(mobile)}
    if names[0] and names[1] and names[0] != names[1] and not mobile.get("mechanics"):
        found.append("pc and mobile have different actions but mobile.mechanics does not say why")
    return found


# ---------------------------------------------------------------- ui dumps


def plan_profiles(plan) -> tuple[dict, set[str]]:
    """The plan's profiles by device and its screen inventory."""
    if not isinstance(plan, dict) or not isinstance(plan.get("profiles"), list):
        raise InputError("the platform plan must be an object with a 'profiles' list")
    screens = plan.get("screens")
    if not isinstance(screens, list) or not screens:
        raise InputError("the platform plan has no 'screens' list; run the plan check first")
    return ({p["device"]: p for p in plan["profiles"] if isinstance(p, dict)
             and p.get("device") in DEVICES}, {str(x) for x in screens})


def owned_screens(asked: str | None, planned: set[str]) -> set[str]:
    """The screens --screens names; every planned one without it."""
    if asked is None:
        return planned
    names = {name.strip() for name in asked.split(",") if name.strip()}
    if not names or names - planned:
        raise InputError(f"--screens must name screens of the plan ({', '.join(sorted(planned))}); "
                         f"got {asked!r}")
    return names


def rect_of(element) -> tuple[float, float, float, float] | None:
    rect = element.get("rect") if isinstance(element, dict) else None
    if isinstance(rect, list) and len(rect) == 4 and all(number(v) for v in rect) \
            and rect[2] > 0 and rect[3] > 0:
        return tuple(float(v) for v in rect)
    return None


def gap(a, b) -> float:
    """Shortest distance between two rectangles; 0 or less means they touch or overlap."""
    dx = max(b[0] - (a[0] + a[2]), a[0] - (b[0] + b[2]), 0)
    dy = max(b[1] - (a[1] + a[3]), a[1] - (b[1] + b[3]), 0)
    if dx == 0 and dy == 0:
        overlap_x = min(a[0] + a[2], b[0] + b[2]) - max(a[0], b[0])
        overlap_y = min(a[1] + a[3], b[1] + b[3]) - max(a[1], b[1])
        return -min(overlap_x, overlap_y)
    return math.hypot(dx, dy)


def cell_of(element: dict, rect) -> tuple[float, float] | None:
    """Width and height of one cell of a `grid`: adjacent cells the player presses."""
    columns, rows = element.get("columns"), element.get("rows")
    if not all(isinstance(n, int) and not isinstance(n, bool) and n > 0 for n in (columns, rows)):
        return None
    return rect[2] / columns, rect[3] / rows


def dump_problems(dump, profiles: dict, name: str) -> list[str]:
    if not isinstance(dump, dict):
        return [f"{name}: a UI dump must be a JSON object"]
    device, screen = dump.get("device"), dump.get("screen")
    where = f"{name} ({device} {screen} {dump.get('resolution')})"
    if not isinstance(device, str) or device not in profiles:
        return [f"{where}: device is not in the platform plan"]
    prof, size = profiles[device], size_of(dump.get("resolution"))
    if size is None or dump["resolution"] not in res_list(prof):
        return [f"{where}: resolution must be one of {device}'s planned resolutions"]
    ui = part(prof, "ui")
    found = []
    width, height = size
    left = top = right = bottom = 0.0
    if device == "mobile":
        ref = part(prof, "reference_screen")
        dpi = dump.get("dpi", ref.get("dpi"))
        if not number(dpi) or dpi <= 0:
            return [f"{where}: needs 'dpi' (or reference_screen.dpi in the plan)"]
        ref_size = size_of(ref.get("resolution"))
        if ref_size and ref_size[0] == width and number(ref.get("dpi")) \
                and dpi != ref["dpi"]:
            return [f"{where}: dpi {dpi:g} differs from the plan's reference phone "
                    f"({ref['dpi']:g}); sizes are judged at the real density"]
        if dpi < MIN_DUMP_DPI:
            return [f"{where}: dpi {dpi:g} is below {MIN_DUMP_DPI}; a low dpi shrinks "
                    "every required size"]
        inset = dump.get("safe_area")
        if not (isinstance(inset, list) and len(inset) == 4 and all(number(v) for v in inset)):
            found.append(f"{where}: needs safe_area [left, top, right, bottom] insets in px")
        else:
            left, top, right, bottom = map(float, inset)
        target_px = or_default(ui.get("min_target_dp"), MIN_TARGET_DP) * dpi / BASE_DPI
        cell_px = MIN_CELL_DP * dpi / BASE_DPI
        spacing_px = or_default(ui.get("min_spacing_dp"), MIN_SPACING_DP) * dpi / BASE_DPI
        ref_dpi = ref["dpi"] if number(ref.get("dpi")) else dpi
        ref_ppi = physical_ppi(ref) or ref_dpi
        text_px = or_default(ui.get("min_text_px"), MOBILE_TEXT_PX_PER_100_DPI * ref_ppi / 100) \
            * dpi / ref_dpi
    else:
        base = size_of((res_list(prof) or ["1920x1080"])[0]) or (1920, 1080)
        text_px = or_default(ui.get("min_text_px"), PC_TEXT_PX_1080) * height / base[1]
        target_px = spacing_px = cell_px = None
    elements = dump.get("elements")
    if not isinstance(elements, list) or not elements:
        return [*found, f"{where}: 'elements' must list the screen's visible elements"]
    buttons = []
    for element in elements:
        rect = rect_of(element)
        label = element.get("id", "?") if isinstance(element, dict) else "?"
        if rect is None:
            found.append(f"{where}: {label}: rect must be [x, y, width, height] in px")
            continue
        x, y, w, h = rect
        if x < left or y < top or x + w > width - right or y + h > height - bottom:
            found.append(f"{where}: {label} lies outside the "
                         + ("safe area" if device == "mobile" else "screen"))
        kind = element.get("kind")
        if kind == "button":
            buttons.append((label, rect))
            if target_px and min(w, h) < target_px - 0.5:
                found.append(f"{where}: {label} is {min(w, h):g} px; touch targets need "
                             f"{target_px:g} px")
        elif kind == "grid":
            buttons.append((label, rect))
            cell = cell_of(element, rect)
            if cell is None:
                found.append(f"{where}: {label}: a grid needs 'columns' and 'rows', whole numbers")
            elif cell_px and min(cell) < cell_px - 0.5:
                found.append(f"{where}: {label} has cells of {min(cell):g} px; a cell needs "
                             f"{cell_px:g} px ({MIN_CELL_DP} dp)")
        size_px = element.get("text_px")
        if number(size_px) and size_px < text_px - 0.5:
            found.append(f"{where}: {label} text is {size_px:g} px; at least {text_px:g} px here")
    if spacing_px:
        for i, (first, a) in enumerate(buttons):
            for second, b in buttons[i + 1:]:
                if gap(a, b) < spacing_px - 0.5:
                    found.append(f"{where}: {first} and {second} are closer than "
                                 f"{spacing_px:g} px; a thumb hits both")
    return found


def coverage_problems(seen: dict[tuple[str, str], set[str]], profiles: dict,
                      what: str, screens: set[str]) -> list[str]:
    """Every screen of the plan is shown at every resolution of every device."""
    found = []
    for device, prof in profiles.items():
        for res in res_list(prof):
            missing = screens - seen.get((device, res), set())
            if missing:
                found.append(f"{device} {res}: no {what} of {', '.join(sorted(missing))}")
    return found


def ui_problems(paths: list[Path], profiles: dict, screens: set[str],
                partial: bool = False) -> tuple[list[str], int]:
    files = [f for p in paths for f in (sorted(p.glob("*.json")) if p.is_dir() else [p])]
    if not files:
        raise InputError("no UI dump (.json) found")
    found, seen = [], {}
    for file in files:
        dump = read_json(file, "UI dump")
        if partial and isinstance(dump, dict) and dump.get("screen") not in screens:
            continue
        found += dump_problems(dump, profiles, file.name)
        if isinstance(dump, dict) and dump.get("screen"):
            seen.setdefault((str(dump.get("device")), str(dump.get("resolution"))),
                            set()).add(str(dump["screen"]))
    return found + coverage_problems(seen, profiles, "UI dump", screens), len(files)


# ---------------------------------------------------------------- captures


def png_size(path: Path) -> tuple[int, int] | None:
    with path.open("rb") as stream:
        head = stream.read(24)
    if len(head) < 24 or head[:8] != b"\x89PNG\r\n\x1a\n" or head[12:16] != b"IHDR":
        return None
    return struct.unpack(">II", head[16:24])


def capture_problems(folder: Path, profiles: dict, screens: set[str],
                     partial: bool = False) -> tuple[list[str], int]:
    if not folder.is_dir():
        raise InputError(f"capture folder not found: {folder}")
    found, seen, count = [], {}, 0
    for file in sorted(f for f in folder.glob("*.png") if f.is_file()):
        match = CAPTURE_RE.match(file.name)
        if not match:
            found.append(f"{file.name}: name it <device>-<W>x<H>-<screen>.png")
            continue
        device, res, screen = match.groups()
        if partial and screen not in screens:
            continue
        count += 1
        size = png_size(file)
        if size is None:
            found.append(f"{file.name}: not a PNG")
        elif size != size_of(res):
            found.append(f"{file.name}: image is {size[0]}x{size[1]}, not {res}")
        if device in profiles and res not in res_list(profiles[device]):
            found.append(f"{file.name}: {res} is not a planned {device} resolution")
        seen.setdefault((device, res), set()).add(screen)
    return found + coverage_problems(seen, profiles, "capture", screens), count


# ---------------------------------------------------------------- cli


def emit(args, ok: bool, summary: str, data: dict, warnings: list[str] | None = None) -> int:
    if args.json:
        print(json.dumps({"ok": ok, "summary": summary, "data": data,
                          "warnings": warnings or [], "next": None}, ensure_ascii=False))
    else:
        print(("PASS " if ok else "FAIL ") + summary)
        for problem in data.get("problems", []):
            print(f"  - {problem}")
        for warning in warnings or []:
            print(f"  warning: {warning}")
    return 0 if ok else 1


def run(args) -> int:
    warnings: list[str] = []
    later: list[str] = []
    if args.command == "brief":
        doc = read_json(Path(args.file), "brief")
        if not isinstance(doc, dict):
            raise InputError("the brief must be a JSON object")
        problems = profile_problems(platform_of(doc), targets_of(doc))
        what = "platform"
    elif args.command == "plan":
        plan = read_json(Path(args.plan), "platform plan")
        doc = read_json(Path(args.brief), "brief")
        if not isinstance(doc, dict):
            raise InputError("the brief must be a JSON object")
        platform = platform_of(doc)
        problems = profile_problems(platform, targets_of(doc))
        more, warnings = plan_problems(plan, platform)
        later, warn = later_problems(plan, wanted_devices(platform), targets_of(doc))
        problems += more + ([] if args.built else later)
        warnings += warn + (later if args.built else [])
        what = f"{len(planned_devices(platform))} profile(s)"
    elif args.command == "ui":
        profiles, planned = plan_profiles(read_json(Path(args.plan), "platform plan"))
        screens = owned_screens(args.screens, planned)
        problems, count = ui_problems([Path(p) for p in args.dumps], profiles, screens,
                                      args.screens is not None)
        what = f"{count} UI dump(s), {len(screens)} of {len(planned)} screens"
    else:
        profiles, planned = plan_profiles(read_json(Path(args.plan), "platform plan"))
        screens = owned_screens(args.screens, planned)
        problems, count = capture_problems(Path(args.folder), profiles, screens,
                                           args.screens is not None)
        what = f"{count} capture(s), {len(screens)} of {len(planned)} screens"
    summary = f"{what}: " + ("pass" if not problems else f"{len(problems)} problem(s)")
    return emit(args, not problems, summary, {"problems": problems,
                **({"later": later} if later and args.built else {})}, warnings)


def parser() -> argparse.ArgumentParser:
    root = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    sub = root.add_subparsers(dest="command", required=True)
    brief = sub.add_parser("brief", help="check the platform object of a brief")
    brief.add_argument("file")
    plan = sub.add_parser("plan", help="check docs/platform.json against the brief")
    plan.add_argument("plan")
    plan.add_argument("--brief", required=True,
                      help=".forjia/brief.json, or .forjia/answers.json in a guided game")
    plan.add_argument("--built", action="store_true",
                      help="the game is already being built: newer rules only warn, in 'later'")
    ui = sub.add_parser("ui", help="check UI layout dumps (files or folders of .json)")
    ui.add_argument("dumps", nargs="+")
    ui.add_argument("--plan", required=True)
    captures = sub.add_parser("captures", help="check a folder of captures per resolution")
    captures.add_argument("folder")
    captures.add_argument("--plan", required=True)
    for cmd in (ui, captures):
        cmd.add_argument("--screens", metavar="A,B", help="judge and ask for only these screens of "
                         "the plan: the ones a task owns (default: all)")
    for cmd in (brief, plan, ui, captures):
        cmd.add_argument("--json", action="store_true")
    return root


def main(argv: list[str] | None = None) -> int:
    args = parser().parse_args(argv)
    try:
        return run(args)
    except (InputError, TypeError, AttributeError, KeyError, ValueError, OSError) as exc:
        if args.json:
            print(json.dumps({"ok": False, "summary": f"bad input: {exc}", "data": {},
                              "warnings": [], "next": None}))
        else:
            print(f"bad input: {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    try:
        sys.exit(main())
    except (ArithmeticError, AttributeError, LookupError, RecursionError, TypeError,
            ValueError) as exc:  # a value of the wrong type, or a file that is not UTF-8
        line = traceback.extract_tb(exc.__traceback__)[-1].lineno
        said = f"bad input: {type(exc).__name__}: {exc} (line {line} of the script)"
        print(json.dumps({"ok": False, "summary": said}) if "--json" in sys.argv else said)
        sys.exit(2)
