"""The screens of the built game against the plan: UI layout dumps and captures."""

from __future__ import annotations

import math
import re
import struct
from pathlib import Path

from platform_plan import (
    BASE_DPI,
    MIN_SPACING_DP,
    MIN_TARGET_DP,
    MOBILE_TEXT_PX_PER_100_DPI,
    PC_TEXT_PX_1080,
    or_default,
    physical_ppi,
)
from platform_profile import DEVICES, InputError, number, part, read_json, res_list, size_of

CAPTURE_RE = re.compile(r"^(pc|mobile)-(\d+x\d+)-([a-z0-9][a-z0-9_-]*)\.png$")
MIN_CELL_DP = 28  # a cell of a grid of adjacent cells: Apple's least size of a control, 28 pt
MIN_DUMP_DPI = 160  # the dp baseline; phones and tablets sold today are denser; common practice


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
