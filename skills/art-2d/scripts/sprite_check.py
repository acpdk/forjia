#!/usr/bin/env python3
"""Check sprite frames or a sprite sheet before they go into the game.

Usage:
  python sprite_check.py FRAMES_DIR [--expect-count N] [--json]
  python sprite_check.py SHEET.png --frame 32x32 [--expect-count N] [--json]
  python sprite_check.py TILESET.png --frame 16x16 --tileset [--spacing 0] [--margin 0]

Frames: every PNG in the folder has the same size and real transparency (an alpha channel or a
tRNS chunk, not a painted checkerboard). Sheets and tilesets: the image divides exactly into
frames (with spacing and margin), and has transparency unless --opaque is given (tilesets of
full-tile ground can be opaque). Reads PNG headers only, so it is instant on large sets.
Exit codes: 0 pass, 1 problems, 2 bad input. Python 3.10+, standard library only.
"""

from __future__ import annotations

import argparse
import json
import re
import struct
import sys
import traceback
from pathlib import Path

# Windows consoles default to a legacy code page; the JSON and CSV output is UTF-8.
if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")

ALPHA_TYPES = {4, 6}  # grayscale+alpha, RGBA


def png_info(path: Path) -> dict | None:
    data = path.read_bytes()
    if data[:8] != b"\x89PNG\r\n\x1a\n":
        return None
    pos, info = 8, {"trns": False}
    while pos + 8 <= len(data):
        length, kind = struct.unpack(">I4s", data[pos:pos + 8])
        if kind == b"IHDR":
            w, h, depth, colour = struct.unpack(">IIBB", data[pos + 8:pos + 18])
            info.update(width=w, height=h, bit_depth=depth, colour_type=colour)
        elif kind == b"tRNS":
            info["trns"] = True
        elif kind in (b"IDAT", b"IEND"):
            break
        pos += 12 + length
    info["alpha"] = info.get("colour_type") in ALPHA_TYPES or info["trns"]
    return info


def frame_size(text: str) -> tuple[int, int]:
    match = re.fullmatch(r"(\d+)x(\d+)", text)
    if not match or 0 in (int(match[1]), int(match[2])):
        raise argparse.ArgumentTypeError("use WIDTHxHEIGHT, e.g. 32x32")
    return int(match[1]), int(match[2])


def check_frames(folder: Path, expect: int | None, opaque: bool) -> tuple[list, dict]:
    files = sorted(folder.glob("*.png"))
    infos = {f.name: png_info(f) for f in files}
    problems = [f"{n}: not a PNG" for n, i in infos.items() if i is None]
    valid = {n: i for n, i in infos.items() if i}
    sizes = {(i["width"], i["height"]) for i in valid.values()}
    if len(sizes) > 1:
        problems.append(f"frames have different sizes: {sorted(sizes)} (pivot will jump)")
    if not opaque:
        problems += [f"{n}: no transparency (alpha channel or tRNS)" for n, i in valid.items()
                     if not i["alpha"]]
    if expect is not None and len(files) != expect:
        problems.append(f"{len(files)} frames, expected {expect}")
    return problems, {"frames": len(files), "sizes": sorted(sizes)}


def check_sheet(path: Path, frame: tuple[int, int], spacing: int, margin: int,
                expect: int | None, opaque: bool) -> tuple[list, dict]:
    info = png_info(path)
    if info is None:
        return [f"{path.name}: not a PNG"], {}
    problems = []
    w, h = info["width"], info["height"]
    fw, fh = frame

    def count(total: int, size: int) -> tuple[int, int]:
        usable = total - 2 * margin + spacing
        return usable // (size + spacing), usable % (size + spacing)

    cols, rest_x = count(w, fw)
    rows, rest_y = count(h, fh)
    if rest_x or rest_y:
        problems.append(f"{w}x{h} does not divide into {fw}x{fh} frames with spacing {spacing} "
                        f"and margin {margin} ({rest_x} px and {rest_y} px left over)")
    if not opaque and not info["alpha"]:
        problems.append("no transparency (alpha channel or tRNS)")
    if expect is not None and cols * rows < expect:
        problems.append(f"room for {cols * rows} frames, expected {expect}")
    return problems, {"width": w, "height": h, "columns": cols, "rows": rows,
                      "frames": cols * rows, "alpha": info["alpha"]}


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__,
                                     formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("path", help="folder of frame PNGs, or one sheet/tileset PNG")
    parser.add_argument("--frame", type=frame_size, help="frame or tile size for a sheet")
    parser.add_argument("--tileset", action="store_true", help="the sheet is a tileset")
    parser.add_argument("--spacing", type=int, default=0, help="px between frames")
    parser.add_argument("--margin", type=int, default=0, help="px around the sheet edge")
    parser.add_argument("--expect-count", type=int)
    parser.add_argument("--opaque", action="store_true", help="transparency not required")
    parser.add_argument("--json", action="store_true")
    args = parser.parse_args(argv)
    path = Path(args.path)
    if path.is_dir():
        problems, data = check_frames(path, args.expect_count, args.opaque)
    elif path.is_file() and args.frame:
        problems, data = check_sheet(path, args.frame, args.spacing, args.margin,
                                     args.expect_count, args.opaque)
    else:
        print("Give a folder of frames, or a PNG sheet with --frame WxH.", file=sys.stderr)
        return 2
    result = {"ok": not problems, "path": str(path), "kind": "tileset" if args.tileset else
              ("sheet" if path.is_file() else "frames"), **data, "problems": problems}
    if args.json:
        print(json.dumps(result, indent=2))
    else:
        print("PASS" if not problems else "FAIL", json.dumps(data))
        for problem in problems:
            print(f"- {problem}")
    return 0 if not problems else 1


if __name__ == "__main__":
    try:
        sys.exit(main())
    except (ArithmeticError, AttributeError, LookupError, RecursionError, TypeError,
            ValueError) as exc:  # a value of the wrong type, or a file that is not UTF-8
        line = traceback.extract_tb(exc.__traceback__)[-1].lineno
        said = f"bad input: {type(exc).__name__}: {exc} (line {line} of the script)"
        print(json.dumps({"ok": False, "summary": said}) if "--json" in sys.argv else said)
        sys.exit(2)
