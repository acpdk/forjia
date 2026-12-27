"""The UI dumps of `forjia play screens`: what `check_platform.py ui` reads, measured by the
bridge that took the capture (web_ui.mjs, ui_dump.gd).

A bridge sees the elements of a page or the nodes of a scene, never what a game paints by itself.
Such a screen gets no dump here and the game writes it; a dump the game wrote is never replaced.
"""

from __future__ import annotations

import json
from pathlib import Path

from forjia.play.screen import mobile_scale

DP_DPI = 160  # Android: one dp is one pixel at 160 dpi, and a CSS pixel is a dp
MAKER = "forjia play screens"


def _dpi(profile: dict, resolution: str) -> int:
    """The density the resolution stands for: the reference phone's at its width."""
    reference = profile.get("reference_screen") or {}
    dpi, size = reference.get("dpi"), str(reference.get("resolution"))
    if isinstance(dpi, int | float) and size.split("x")[0] == resolution.split("x")[0]:
        return dpi
    width, height = map(int, resolution.split("x"))
    return round(mobile_scale(width, height, profile["resolutions"]) * DP_DPI)


def ours(path: Path) -> bool:
    try:
        return json.loads(path.read_text(encoding="utf-8")).get("made_by") == MAKER
    except (OSError, ValueError, AttributeError):
        return False


def save(measured: Path, target: Path, screen: str, profile: dict, resolution: str) -> bool:
    """Write the dump of one capture. False when nothing of the screen could be measured."""
    if target.exists() and not ours(target):
        return True  # the game's own
    target.unlink(missing_ok=True)
    if not measured.is_file():
        return False
    dump = {"screen": screen, "device": profile["device"], "resolution": resolution,
            "made_by": MAKER}
    if profile["device"] == "mobile":
        # a window has no notch: the game's own insets are only seen on a phone
        dump |= {"dpi": _dpi(profile, resolution), "safe_area": [0, 0, 0, 0]}
    dump["elements"] = json.loads(measured.read_text(encoding="utf-8"))
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(json.dumps(dump, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    return True
