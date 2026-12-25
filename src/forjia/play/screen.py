"""The screen a browser game is played on: a device profile of game.yaml, as a browser opens it.

A PC profile is a window of its first resolution. A mobile profile is a phone or a tablet: touch,
and the size in CSS pixels that its pixels give. A route may name another profile or resolution.
"""

from __future__ import annotations

import re
from pathlib import Path

from forjia.envelope import BadInput
from forjia.locations import find_project
from forjia.play.route import RESOLUTION_RE
from forjia.project.game_file import load_game

# Used when game.yaml declares no resolution.
DEFAULT_RESOLUTION = {"pc": "1280x720", "mobile": "1080x2400"}
LANDSCAPE_PHONE = "2400x1080"
PHONE_SHAPE = 1.6      # a phone's long side over its short side; a tablet is squarer
PHONE_CSS_WIDTH = 360  # CSS pixels on a phone's short side (common practice)
TABLET_SCALE = 2       # device pixels per CSS pixel of a tablet (common practice)


def _profiles(root: Path) -> list[dict]:
    home = find_project(root) or find_project()
    game = load_game(str(home)).get("game") if home else None
    platform = game.get("platform") if isinstance(game, dict) else None
    if platform is None:
        return []
    profiles = platform.get("profiles") if isinstance(platform, dict) else None
    if not isinstance(profiles, list) or not all(
            isinstance(p, dict) and p.get("device") in DEFAULT_RESOLUTION
            and isinstance(p.get("resolutions"), list) for p in profiles):
        raise BadInput("game.yaml: game.platform.profiles is not valid.",
                       next="forjia project validate")
    return profiles


def _mobile_scale(width: int, height: int, declared: list) -> float:
    """Device pixels per CSS pixel. The bars of a phone browser take height, never width, so a
    size as wide as a phone the profile declares is that phone's page, whatever its shape."""
    sizes = [sorted(int(side) for side in res.split("x")) for res in declared
             if re.fullmatch(RESOLUTION_RE, str(res))]
    phones = [size for size in sizes if size[1] / size[0] >= PHONE_SHAPE]
    for short, long in [*phones, sorted((width, height))]:
        if long / short >= PHONE_SHAPE and width == (long if width > height else short):
            return short / PHONE_CSS_WIDTH
    return TABLET_SCALE


def _profile(route: dict, profiles: list[dict]) -> dict:
    wanted = route.get("profile")
    if not profiles:
        return {"device": wanted or "pc", "resolutions": []}
    for profile in profiles:
        if wanted in (None, profile["device"]):
            return profile
    raise BadInput(f"The route asks for the '{wanted}' profile and game.yaml declares only "
                   f"{', '.join(p['device'] for p in profiles)} (game.platform.profiles).")


def screen_of(route: dict, root: Path) -> dict:
    """{"profile", "resolution", "viewport": [w, h] in CSS pixels, "scale", "touch"}."""
    profile = _profile(route, _profiles(root))
    device = profile["device"]
    default = LANDSCAPE_PHONE if device == "mobile" and \
        profile.get("orientation") == "landscape" else DEFAULT_RESOLUTION[device]
    resolution = route.get("resolution") or next(iter(profile["resolutions"]), default)
    if not re.fullmatch(RESOLUTION_RE, str(resolution)):
        raise BadInput(f"game.yaml: '{resolution}' is not a resolution like 1080x2400.",
                       next="forjia project validate")
    width, height = (int(side) for side in resolution.split("x"))
    scale: float = 1
    if device == "mobile":
        scale = _mobile_scale(width, height, profile["resolutions"])
    return {"profile": device, "resolution": resolution,
            "viewport": [round(width / scale), round(height / scale)],
            "scale": round(scale, 4), "touch": device == "mobile"}
