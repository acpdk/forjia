"""What docs/platform.json must hold for each device of the brief."""

from __future__ import annotations

import math
import re

from platform_profile import (
    DEVICES,
    PHONE_TARGETS,
    InputError,
    number,
    part,
    res_list,
    resolution_problems,
    size_of,
    span,
)

AXES = ("input", "ui", "session", "performance", "levels", "mechanics")
BASE_DPI = 160  # Android density-independent pixel: 1 dp is 1 px at 160 dpi
MIN_TARGET_DP = 48  # Android accessibility help, touch target size (~9 mm; Apple's 44 pt fits)
MIN_SPACING_DP = 8  # same page: targets separated by 8 dp or more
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
PLACEHOLDER_RE = re.compile(r"<[a-z][^>]*>", re.IGNORECASE)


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
