#!/usr/bin/env python3
"""Check a store listing (text and images) against each store's published limits.

Reads a listing file (template: assets/listing.json) with one block per store under "stores".
Image paths are relative to the listing file. Supported stores and what is checked:

- play: title <= 30, short_description <= 80, full_description <= 4000 characters; icon
  512x512 PNG with alpha, <= 1024 KB; feature_graphic 1024x500 without alpha; 2 to 8
  screenshots per device type, each side 320-3840 px (tablet groups 1080-7680 px), long side
  <= 2.3x short side, <= 8 MB, no alpha; fewer than 3 screenshots in 16:9 or 9:16 at
  1920x1080 or larger is a warning (games need 3 to be recommended).
- apple: name 2-30, subtitle <= 30, promotional_text <= 170, description and whats_new <= 4000
  characters, keywords present, <= 100 bytes, each keyword longer than two characters;
  screenshots 1 to 10 per device group at one of the accepted pixel sizes, no alpha; the
  iphone group is required, ipad when supports_ipad is true, mac when supports_mac is true.
- steam: header_capsule 920x430, small_capsule 462x174, main_capsule 1232x706,
  vertical_capsule 748x896, optional page_background 1438x810; at least 5 screenshots at
  1920x1080 or larger in 16:9.

Every store: a missing privacy_policy_url is a warning; a title in capitals, an emoji, or
words such as "#1", "best" or "free" in a title are warnings (Google Play listing rules).
Epic, GOG and consoles are not checked here: their portals show the current sizes.

Exit codes: 0 pass, 1 problems found, 2 bad input. Python 3.10+, standard library only.
"""

from __future__ import annotations

import argparse
import json
import re
import struct
import sys
import traceback
from pathlib import Path

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")

STORES = ("play", "apple", "steam")
EMOJI_RE = re.compile("[\U0001F000-\U0001FAFF\u2600-\u27BF]")
CLAIM_RE = re.compile(r"(#\s*1\b|\bbest\b|\bfree\b|\bno ads\b|\btop\b)", re.IGNORECASE)

PLAY_TEXT = {"title": 30, "short_description": 80, "full_description": 4000}
APPLE_TEXT = {"name": 30, "subtitle": 30, "promotional_text": 170, "description": 4000,
              "whats_new": 4000}
APPLE_SIZES = {
    "iphone": [(1179, 2556), (1206, 2622)],
    "iphone_large": [(1260, 2736), (1290, 2796), (1320, 2868)],
    "iphone_65": [(1284, 2778), (1242, 2688)],
    "ipad": [(2064, 2752), (2048, 2732)],
    "mac": [(1280, 800), (1440, 900), (2560, 1600), (2880, 1800)],
}
STEAM_IMAGES = {"header_capsule": (920, 430), "small_capsule": (462, 174),
                "main_capsule": (1232, 706), "vertical_capsule": (748, 896)}
STEAM_OPTIONAL = {"page_background": (1438, 810)}


class InputError(Exception):
    pass


def image_info(path: Path) -> dict:
    """Width, height, format and whether the image can hold transparency."""
    try:
        data = path.read_bytes()
    except OSError as exc:
        raise FileNotFoundError(str(path)) from exc
    try:
        return _parse_image(data)
    except (struct.error, IndexError):
        return {"format": "unknown", "width": 0, "height": 0, "alpha": False, "bytes": len(data)}


def _png_has_trns(data: bytes) -> bool:
    """Walk the chunks before the image data and look for a tRNS chunk."""
    i = 8
    while i + 8 <= len(data):
        length = struct.unpack(">I", data[i:i + 4])[0]
        kind = data[i + 4:i + 8]
        if kind == b"tRNS":
            return True
        if kind in (b"IDAT", b"IEND"):
            return False
        i += 12 + length
    return False


def _parse_image(data: bytes) -> dict:
    if data[:8] == b"\x89PNG\r\n\x1a\n":
        width, height = struct.unpack(">II", data[16:24])
        color_type = data[25]
        alpha = color_type in (4, 6) or _png_has_trns(data)
        return {"format": "png", "width": width, "height": height, "alpha": alpha,
                "bytes": len(data)}
    if data[:2] == b"\xff\xd8":
        i = 2
        while i + 9 < len(data):
            if data[i] != 0xFF:
                i += 1
                continue
            marker = data[i + 1]
            if marker == 0xFF:
                i += 1
                continue
            if marker in (0xD8, 0x01) or 0xD0 <= marker <= 0xD7:
                i += 2
                continue
            length = struct.unpack(">H", data[i + 2:i + 4])[0]
            if 0xC0 <= marker <= 0xCF and marker not in (0xC4, 0xC8, 0xCC):
                height, width = struct.unpack(">HH", data[i + 5:i + 9])
                return {"format": "jpeg", "width": width, "height": height, "alpha": False,
                        "bytes": len(data)}
            i += 2 + length
    return {"format": "unknown", "width": 0, "height": 0, "alpha": False, "bytes": len(data)}


class Checker:
    def __init__(self, base: Path):
        self.base = base
        self.problems: list[str] = []
        self.warnings: list[str] = []

    def image(self, label: str, rel: str) -> dict | None:
        try:
            info = image_info(self.base / rel)
        except FileNotFoundError:
            self.problems.append(f"{label}: file not found: {rel}")
            return None
        if info["format"] == "unknown":
            self.problems.append(f"{label}: {rel} is not a PNG or JPEG")
            return None
        return info

    def text(self, store: str, fields: dict, limits: dict) -> None:
        for key, limit in limits.items():
            value = fields.get(key)
            if value is None:
                continue
            if len(value) > limit:
                self.problems.append(f"{store}.{key}: {len(value)} characters (max {limit})")

    def title(self, store: str, key: str, value: str | None) -> None:
        if not value:
            self.problems.append(f"{store}.{key}: missing")
            return
        if EMOJI_RE.search(value):
            self.warnings.append(f"{store}.{key}: contains an emoji")
        if len(value) > 3 and value.isupper():
            self.warnings.append(f"{store}.{key}: written in capitals")
        if CLAIM_RE.search(value):
            self.warnings.append(f"{store}.{key}: ranking, price or promotion word in the title")


def check_play(c: Checker, block: dict) -> dict:
    text = block.get("text", {})
    c.title("play", "title", text.get("title"))
    c.text("play", text, PLAY_TEXT)
    for key in ("short_description", "full_description"):
        if not text.get(key):
            c.problems.append(f"play.{key}: missing")
    images = block.get("images", {})
    icon = images.get("icon")
    if not icon:
        c.problems.append("play.icon: missing")
    elif info := c.image("play.icon", icon):
        if (info["width"], info["height"]) != (512, 512) or info["format"] != "png":
            c.problems.append(f"play.icon: must be a 512x512 PNG, got {info['format']} "
                              f"{info['width']}x{info['height']}")
        if not info["alpha"]:
            c.problems.append("play.icon: must be a 32-bit PNG with alpha")
        if info["bytes"] > 1024 * 1024:
            c.problems.append(f"play.icon: {info['bytes'] // 1024} KB (max 1024 KB)")
    feature = images.get("feature_graphic")
    if not feature:
        c.problems.append("play.feature_graphic: missing")
    elif info := c.image("play.feature_graphic", feature):
        if (info["width"], info["height"]) != (1024, 500):
            c.problems.append(f"play.feature_graphic: must be 1024x500, got "
                              f"{info['width']}x{info['height']}")
        if info["alpha"]:
            c.problems.append("play.feature_graphic: must not have alpha")
    groups = {k: v for k, v in images.items() if k.endswith("screenshots")}
    total = sum(len(v) for v in groups.values())
    if total < 2:
        c.problems.append(f"play.screenshots: {total} in total (at least 2 to publish)")
    big = 0
    for group, paths in groups.items():
        if len(paths) > 8:
            c.problems.append(f"play.{group}: {len(paths)} images (max 8 per device type)")
        for rel in paths:
            info = c.image(f"play.{group}", rel)
            if not info:
                continue
            w, h = info["width"], info["height"]
            low, high = (1080, 7680) if group.startswith("tablet") else (320, 3840)
            if not (low <= w <= high and low <= h <= high):
                c.problems.append(f"play.{group}: {rel} is {w}x{h} (each side {low}-{high} px)")
            if max(w, h) > 2.3 * min(w, h):
                c.problems.append(f"play.{group}: {rel} long side is more than 2.3 times the "
                                  "short side")
            if info["bytes"] > 8 * 1024 * 1024:
                c.problems.append(f"play.{group}: {rel} is over 8 MB")
            if info["alpha"]:
                c.problems.append(f"play.{group}: {rel} has alpha")
            if max(w, h) * 9 == min(w, h) * 16 and min(w, h) >= 1080:
                big += 1
        if group.startswith("tablet") and 0 < len(paths) < 4:
            c.warnings.append(f"play.{group}: {len(paths)} images (large screens need at "
                              "least 4)")
    if big < 3:
        c.warnings.append(f"play.screenshots: {big} in 16:9 or 9:16 at 1920x1080 or more "
                          "(games need 3 to be eligible for recommendations)")
    return {"screenshots": total}


def check_apple(c: Checker, block: dict) -> dict:
    text = block.get("text", {})
    name = text.get("name")
    c.title("apple", "name", name)
    if name is not None and len(name) < 2:
        c.problems.append("apple.name: at least 2 characters")
    c.text("apple", text, APPLE_TEXT)
    if not text.get("description"):
        c.problems.append("apple.description: missing")
    keywords = text.get("keywords") or ""
    if not keywords:
        c.problems.append("apple.keywords: missing")
    if len(keywords.encode("utf-8")) > 100:
        c.problems.append(f"apple.keywords: {len(keywords.encode('utf-8'))} bytes (max 100)")
    short = [k.strip() for k in keywords.split(",") if k.strip() and len(k.strip()) <= 2]
    if short:
        c.problems.append(f"apple.keywords: too short (must be over two characters): "
                          f"{', '.join(short)}")
    shots = block.get("images", {})
    required = {"iphone"} | ({"ipad"} if block.get("supports_ipad") else set()) \
        | ({"mac"} if block.get("supports_mac") else set())
    if block.get("supports_iphone") is False:
        required.discard("iphone")
    counted = 0
    for group in sorted(set(shots) | required):
        paths = shots.get(group, [])
        if group not in APPLE_SIZES:
            c.problems.append(f"apple.{group}: unknown device group "
                              f"(use {', '.join(APPLE_SIZES)})")
            continue
        if group in required and not paths:
            c.problems.append(f"apple.{group}: at least 1 screenshot required")
        if len(paths) > 10:
            c.problems.append(f"apple.{group}: {len(paths)} images (max 10)")
        sizes = APPLE_SIZES[group] + [(h, w) for w, h in APPLE_SIZES[group]]
        for rel in paths:
            info = c.image(f"apple.{group}", rel)
            if not info:
                continue
            counted += 1
            if (info["width"], info["height"]) not in sizes:
                accepted = ", ".join(f"{w}x{h}" for w, h in APPLE_SIZES[group])
                c.problems.append(f"apple.{group}: {rel} is {info['width']}x{info['height']} "
                                  f"(accepted: {accepted}, portrait or landscape)")
            if info["alpha"]:
                c.problems.append(f"apple.{group}: {rel} has alpha or transparency")
    return {"screenshots": counted}


def check_steam(c: Checker, block: dict) -> dict:
    text = block.get("text", {})
    c.title("steam", "title", text.get("title"))
    images = block.get("images", {})
    for key, size in {**STEAM_IMAGES, **STEAM_OPTIONAL}.items():
        rel = images.get(key)
        if not rel:
            if key in STEAM_IMAGES:
                c.problems.append(f"steam.{key}: missing")
            continue
        info = c.image(f"steam.{key}", rel)
        if info and (info["width"], info["height"]) != size:
            c.problems.append(f"steam.{key}: must be {size[0]}x{size[1]}, got "
                              f"{info['width']}x{info['height']}")
    shots = images.get("screenshots", [])
    if len(shots) < 5:
        c.problems.append(f"steam.screenshots: {len(shots)} (at least 5)")
    for rel in shots:
        info = c.image("steam.screenshots", rel)
        if not info:
            continue
        w, h = info["width"], info["height"]
        if w < 1920 or h < 1080 or w * 9 != h * 16:
            c.problems.append(f"steam.screenshots: {rel} is {w}x{h} (16:9, at least 1920x1080)")
    return {"screenshots": len(shots)}


CHECKS = {"play": check_play, "apple": check_apple, "steam": check_steam}


def check(listing: dict, base: Path, only: list[str]) -> tuple[list, list, dict]:
    stores = listing.get("stores")
    if not isinstance(stores, dict) or not stores:
        raise InputError('the listing has no "stores" object')
    c = Checker(base)
    data: dict = {"stores": {}, "skipped": []}
    for store, block in stores.items():
        if only and store not in only:
            continue
        if store not in CHECKS:
            data["skipped"].append(store)
            c.warnings.append(f"{store}: not checked by this script; use the store's portal")
            continue
        if not isinstance(block, dict):
            raise InputError(f"{store}: the store block must be an object")
        for section in ("text", "images"):
            if not isinstance(block.get(section, {}), dict):
                raise InputError(f"{store}.{section}: must be an object")
        for key, value in block.get("text", {}).items():
            if value is not None and not isinstance(value, str):
                raise InputError(f"{store}.{key}: must be text")
        for key, value in block.get("images", {}).items():
            if key.endswith("screenshots") or store == "apple":
                if not isinstance(value, list) or not all(isinstance(v, str) for v in value):
                    raise InputError(f"{store}.{key}: must be a list of file paths")
            elif not isinstance(value, str):
                raise InputError(f"{store}.{key}: must be a file path")
        if not block.get("privacy_policy_url"):
            c.warnings.append(f"{store}.privacy_policy_url: missing (Google Play and the App "
                              "Store ask every app for one: privacy-policy)")
        data["stores"][store] = CHECKS[store](c, block)
    for store in only:
        if store not in stores:
            c.problems.append(f"{store}: no block in the listing")
    return c.problems, c.warnings, data


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("listing", help="listing JSON (template: assets/listing.json)")
    parser.add_argument("--store", action="append", choices=STORES, default=[],
                        help="check only this store; repeatable")
    parser.add_argument("--json", action="store_true", help="print one JSON object")
    args = parser.parse_args(argv)
    path = Path(args.listing)
    try:
        try:
            listing = json.loads(path.read_text(encoding="utf-8"))
        except (OSError, ValueError) as exc:
            raise InputError(f"cannot read {path}: {exc}") from exc
        problems, warnings, data = check(listing, path.parent, args.store)
    except InputError as exc:
        print(json.dumps({"ok": False, "summary": str(exc), "data": {}, "warnings": []})
              if args.json else f"error: {exc}")
        return 2
    ok = not problems
    names = ", ".join(data["stores"]) or "none"
    summary = (f"Listing passes for: {names}." if ok
               else f"{len(problems)} listing problem(s).")
    data["problems"] = problems
    if args.json:
        print(json.dumps({"ok": ok, "summary": summary, "data": data, "warnings": warnings,
                          "next": None}, indent=2, ensure_ascii=False))
    else:
        print(summary)
        for line in problems:
            print(f"  problem: {line}")
        for line in warnings:
            print(f"  warning: {line}")
    return 0 if ok else 1


if __name__ == "__main__":
    try:
        sys.exit(main())
    except (ArithmeticError, AttributeError, LookupError, RecursionError, TypeError,
            ValueError) as exc:  # a value of the wrong type, or a file that is not UTF-8
        line = traceback.extract_tb(exc.__traceback__)[-1].lineno
        said = f"bad input: {type(exc).__name__}: {exc} (line {line} of the script)"
        print(json.dumps({"ok": False, "summary": said}) if "--json" in sys.argv else said)
        sys.exit(2)
