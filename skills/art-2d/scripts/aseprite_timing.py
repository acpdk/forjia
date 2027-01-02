#!/usr/bin/env python3
"""Keep the artist's timing: read the frame times and tags of an Aseprite file or of its export.

Usage:
  python aseprite_timing.py ART.aseprite --sheet SHEET.png --out SHEET.json [--columns N]
  python aseprite_timing.py EXPORT.json --out SHEET.json

ART.aseprite (or .ase) gives the times, tags and canvas size; its layers are not drawn, so the
pixels come from SHEET.png, exported with every frame at full size, left to right and row by row
(--columns when the last columns are empty). EXPORT.json is what Aseprite writes beside a sheet,
with its tags; trimmed frames keep their place on the canvas.

Writes the JSON that sprite_kit.py writes: 'frames' (rectangles) and 'clips', one per tag, or one
with every frame when there are no tags. Ping-pong, reverse and a number of repeats are written out
in 'frames'. Frames may last different times: a frame is shown for its number in 'holds' divided by
'fps', which is exact; 'ms' has the same in milliseconds.
Prints one JSON object. Exit codes: 0 written, 2 bad input. Python 3.10+, standard library only.

File format: https://github.com/aseprite/aseprite/blob/main/docs/ase-file-specs.md
"""

from __future__ import annotations

import argparse
import json
import math
import struct
import sys
import traceback
from pathlib import Path

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")

WAYS = ("forward", "reverse", "pingpong", "pingpong_reverse")
TAGS = 0x2018
MOST_FRAMES = 10_000  # frames of one clip once its repeats are written out


class InputError(ValueError):
    pass


def read_ase(data: bytes) -> dict:
    """Canvas size, milliseconds of each frame, and the tags."""
    try:
        _, magic, count, width, height, _, _, speed = struct.unpack_from("<IHHHHHIH", data)
        if magic != 0xA5E0:
            raise InputError("not an Aseprite file")
        at, times, tags = 128, [], []
        for _ in range(count):
            size, magic, old, ms, new = struct.unpack_from("<IHHH2xI", data, at)
            if magic != 0xF1FA or size < 16 or at + size > len(data):
                raise InputError("damaged Aseprite file: a frame is cut or out of place")
            times.append(ms or speed)
            chunk = at + 16
            for _ in range(new or old):
                length, kind = struct.unpack_from("<IH", data, chunk)
                if length < 6 or chunk + length > at + size:
                    raise InputError("damaged Aseprite file: a chunk is cut")
                if kind == TAGS:
                    tags += read_tags(data[chunk + 6:chunk + length])
                chunk += length
            at += size
    except (struct.error, IndexError, UnicodeDecodeError) as exc:
        raise InputError(f"damaged Aseprite file: {exc}") from exc
    return {"size": (width, height), "ms": times, "tags": tags}


def read_tags(data: bytes) -> list[dict]:
    count, at, out = struct.unpack_from("<H", data)[0], 10, []
    for _ in range(count):
        first, last, way, repeat, length = struct.unpack_from("<HHBH10xH", data, at)
        name = data[at + 19:at + 19 + length]
        if len(name) != length:
            raise InputError("damaged Aseprite file: a tag is cut")
        out.append({"name": name.decode("utf-8"), "from": first, "to": last,
                    "direction": WAYS[way], "repeat": repeat})
        at += 19 + length
    return out


def read_export(info, stem: str) -> dict:
    """Frames, times and tags of the JSON that Aseprite exports, as a list or by name."""
    if not isinstance(info, dict) or not isinstance(info.get("frames"), dict | list):
        raise InputError("not the JSON of an Aseprite export: it has no 'frames'")
    listed = info["frames"]
    entries = list(listed.values()) if isinstance(listed, dict) else listed
    meta = info.get("meta", {})
    if not entries or any("duration" not in e or "frame" not in e for e in entries):
        raise InputError("the export has no frame times; export it from Aseprite with its JSON")
    if any(e.get("rotated") for e in entries):
        raise InputError("the export has rotated frames; export it again without rotation")
    frames = {}
    for i, entry in enumerate(entries):
        frames[f"{stem}_{i}"] = {"frame": entry["frame"]} | (
            {k: entry[k] for k in ("spriteSourceSize", "sourceSize")}
            if entry.get("trimmed") else {})
    tags = [{"name": t["name"], "from": t["from"], "to": t["to"],
             "direction": t.get("direction", "forward"), "repeat": int(t.get("repeat", 0))}
            for t in meta.get("frameTags", [])]
    return {"frames": frames, "ms": [e["duration"] for e in entries], "tags": tags,
            "image": meta.get("image"), "sheet": meta.get("size")}


def png_size(path: Path) -> tuple[int, int]:
    with path.open("rb") as file:
        head = file.read(24)
    if head[:8] != b"\x89PNG\r\n\x1a\n" or len(head) < 24:
        raise InputError(f"{path} is not a PNG")
    return struct.unpack(">II", head[16:])


def grid(stem: str, count: int, size: tuple, sheet: tuple, columns: int | None) -> dict:
    (w, h), (wide, high) = size, sheet
    if not w or not h or wide % w or high % h:
        raise InputError(f"the sheet of {wide}x{high} does not divide into frames of {w}x{h}: "
                         "export it untrimmed, at its real size and with no space between frames")
    across = columns or wide // w
    if not 1 <= across <= wide // w or across * (high // h) < count:
        raise InputError(f"the sheet has no room for {count} frames in {across} columns")
    return {f"{stem}_{i}": {"frame": {"x": i % across * w, "y": i // across * h, "w": w, "h": h}}
            for i in range(count)}


def order(tag: dict, count: int) -> tuple[list[int], bool]:
    """(frame numbers as they play, loop). Aseprite counts each way of a ping-pong as a repeat."""
    first, last, way, repeat = tag["from"], tag["to"], tag["direction"], tag["repeat"]
    if way not in WAYS or not 0 <= first <= last < count or repeat < 0:
        raise InputError(f"the tag {tag['name']!r} has frames or a direction that do not exist")
    once = list(range(first, last + 1))
    if way in ("reverse", "pingpong_reverse"):
        once.reverse()
    if max(1, repeat) * len(once) > MOST_FRAMES:
        raise InputError(f"the tag {tag['name']!r} repeats too many times")
    if way in ("forward", "reverse"):
        return once * max(1, repeat), repeat == 0
    if repeat == 0:
        return once + once[-2:0:-1], True  # the ends are shown once in each round
    out = list(once)
    for turn in range(1, repeat):
        out += (once[::-1] if turn % 2 else once)[1:]
    return out, False


def clips_of(stem: str, ms: list[int], tags: list[dict]) -> dict:
    if any(type(t) is not int or t < 1 for t in ms):
        raise InputError("a frame has no time")
    whole = {"name": stem, "from": 0, "to": len(ms) - 1, "direction": "forward", "repeat": 0}
    clips = {}
    for tag in tags or [whole]:
        if tag["name"] in clips:
            raise InputError(f"two tags are called {tag['name']!r}: rename one in Aseprite")
        numbers, loop = order(tag, len(ms))
        times = [ms[n] for n in numbers]
        step = math.gcd(*times)
        clips[tag["name"]] = {"frames": [f"{stem}_{n}" for n in numbers], "fps": 1000 / step,
                              "loop": loop, "holds": [t // step for t in times], "ms": times}
    return clips


def build(args) -> dict:
    source, out = Path(args.source), Path(args.out)
    stem = out.stem
    if out.resolve() == source.resolve():
        raise InputError("--out is the file to read; give another name")
    data = source.read_bytes()
    if source.suffix.lower() in (".ase", ".aseprite"):
        if not args.sheet:
            raise InputError("an Aseprite file needs --sheet: the PNG exported from it")
        art, sheet = read_ase(data), Path(args.sheet)
        size = png_size(sheet)
        frames, image = grid(stem, len(art["ms"]), art["size"], size, args.columns), sheet
        meta = {"size": {"w": size[0], "h": size[1]}}
    else:
        art = read_export(json.loads(data.decode("utf-8")), stem)
        frames, named = art["frames"], args.sheet or art["image"]
        if not named:
            raise InputError("the export does not name its picture: give --sheet")
        image = Path(args.sheet) if args.sheet else source.parent / Path(named).name
        meta = {"size": art["sheet"]} if art["sheet"] else {}
    if image.resolve().parent != out.resolve().parent:
        raise InputError("write --out in the folder of the sheet, so that the JSON finds it")
    info = {"frames": frames, "clips": clips_of(stem, art["ms"], art["tags"]),
            "meta": {"image": image.name, "scale": 1, **meta}}
    if not args.dry_run:
        out.write_text(json.dumps(info, indent=2), encoding="utf-8")
    return {"files": [str(out)], "frames": len(frames), "clips": info["clips"],
            "dry_run": args.dry_run}


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__,
                                     formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("source", help=".aseprite, .ase, or the JSON of an export")
    parser.add_argument("--sheet", help="the PNG exported from the file")
    parser.add_argument("--columns", type=int, help="frames in a row of the sheet")
    parser.add_argument("--out", required=True, help="JSON to write, beside the sheet")
    parser.add_argument("--dry-run", action="store_true")
    args = parser.parse_args(argv)
    try:
        data = build(args)
    except (InputError, OSError) as exc:
        print(json.dumps({"ok": False, "summary": str(exc), "data": {}, "warnings": [],
                          "next": None}))
        return 2
    print(json.dumps({"ok": True, "summary": f"{'Would write' if args.dry_run else 'Wrote'} "
                      f"{args.out}: {len(data['clips'])} clip(s), {data['frames']} frames.",
                      "data": data, "warnings": [], "next": "sprite_motion.py on the JSON"}))
    return 0


if __name__ == "__main__":
    try:
        sys.exit(main())
    except (ArithmeticError, AttributeError, LookupError, RecursionError, TypeError,
            ValueError) as exc:  # a value of the wrong type, or a file that is not UTF-8
        line = traceback.extract_tb(exc.__traceback__)[-1].lineno
        said = f"bad input: {type(exc).__name__}: {exc} (line {line} of the script)"
        print(json.dumps({"ok": False, "summary": said}))
        sys.exit(2)
