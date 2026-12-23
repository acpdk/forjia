#!/usr/bin/env python3
"""Check Tiled maps (.tmx) before export: tile sizes, tilesets, layers, collision, size.

Usage:
  python tmx_check.py MAP.tmx [MAP2.tmx ...] [--require-layers ground,collision]
                      [--max-tiles 65536] [--json]

Checks: every tileset's tile size matches the map's (or is a multiple, for large objects);
external .tsx files and tileset images exist; every tile id in tile layers belongs to a tileset;
required layer names exist (default: a layer or object group whose name contains "collision",
or tiles with collision shapes in a tileset); maps larger than --max-tiles cells are flagged so
they get split into rooms or chunks. Tile data in csv or base64 (uncompressed, zlib, gzip);
zstd data is reported as not checked. Exit codes: 0 pass, 1 problems, 2 bad input.
Python 3.10+, standard library only.
"""

from __future__ import annotations

import argparse
import base64
import gzip
import json
import struct
import sys
import traceback
import xml.etree.ElementTree as ET
import zlib
from pathlib import Path

# Windows consoles default to a legacy code page; the JSON and CSV output is UTF-8.
if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")

FLIP_MASK = 0x0FFFFFFF  # clear flip H/V/D flags and the hexagonal 120-degree rotation flag
DEFAULT_MAX_TILES = 256 * 256


def tile_ids(layer: ET.Element) -> list[int] | None:
    data = layer.find("data")
    if data is None:
        return []
    chunks = data.findall("chunk") or [data]
    ids: list[int] = []
    for chunk in chunks:
        text = (chunk.text or "").strip()
        encoding, compression = data.get("encoding"), data.get("compression")
        if encoding == "csv":
            ids += [int(v) for v in text.replace("\n", "").split(",") if v.strip()]
        elif encoding == "base64":
            raw = base64.b64decode(text)
            if compression == "zlib":
                raw = zlib.decompress(raw)
            elif compression == "gzip":
                raw = gzip.decompress(raw)
            elif compression:
                return None
            ids += list(struct.unpack(f"<{len(raw) // 4}I", raw))
        else:
            ids += [int(t.get("gid", 0)) for t in chunk.findall("tile")]
    return [i & FLIP_MASK for i in ids]


def load_tileset(element: ET.Element, base: Path) -> tuple[ET.Element | None, Path, list[str]]:
    source = element.get("source")
    if not source:
        return element, base, []
    path = (base / source).resolve()
    if not path.is_file():
        return None, base, [f"tileset file missing: {source}"]
    return ET.parse(path).getroot(), path.parent, []


def check_map(path: Path, required: list[str], max_tiles: int) -> dict:
    root = ET.parse(path).getroot()
    base = path.parent
    tw, th = int(root.get("tilewidth")), int(root.get("tileheight"))
    width, height = int(root.get("width")), int(root.get("height"))
    problems, warnings, ranges, has_tile_collision = [], [], [], False
    for element in root.findall("tileset"):
        tileset, tileset_dir, errors = load_tileset(element, base)
        problems += errors
        if tileset is None:
            continue
        first = int(element.get("firstgid"))
        count = int(tileset.get("tilecount", 0))
        ranges.append((first, first + count - 1, tileset.get("name", "?")))
        stw, sth = int(tileset.get("tilewidth", tw)), int(tileset.get("tileheight", th))
        if (stw, sth) != (tw, th) and (stw % tw or sth % th):
            problems.append(f"tileset '{tileset.get('name')}' tiles are {stw}x{sth}, map is "
                            f"{tw}x{th}")
        for image in tileset.iter("image"):
            if not (tileset_dir / image.get("source", "")).is_file():
                problems.append(f"tileset image missing: {image.get('source')}")
        has_tile_collision |= any(t.find("objectgroup") is not None
                                  for t in tileset.findall("tile"))
    layer_names = [e.get("name", "") for e in root.iter() if e.tag in ("layer", "objectgroup")]
    used = 0
    for layer in root.iter("layer"):
        ids = tile_ids(layer)
        if ids is None:
            warnings.append(f"layer '{layer.get('name')}': compression not readable here "
                            "(use zlib, gzip or csv)")
            continue
        nonzero = [i for i in ids if i]
        used += len(nonzero)
        unknown = sorted({i for i in nonzero if not any(a <= i <= b for a, b, _ in ranges)})
        if unknown:
            problems.append(f"layer '{layer.get('name')}': tile ids {unknown[:5]} belong to no "
                            "tileset")
        if not nonzero:
            warnings.append(f"layer '{layer.get('name')}' is empty")
    wanted = required or ["collision"]
    for name in wanted:
        present = any(name.lower() in n.lower() for n in layer_names)
        if not present and not (name == "collision" and has_tile_collision and not required):
            problems.append(f"no layer named like '{name}'")
    if root.get("infinite") != "1" and width * height > max_tiles:
        warnings.append(f"{width}x{height} = {width * height} cells; split into rooms or "
                        f"chunks above {max_tiles}")
    return {"map": str(path), "orientation": root.get("orientation"), "tile": [tw, th],
            "size": [width, height], "infinite": root.get("infinite") == "1",
            "tilesets": [r[2] for r in ranges], "layers": layer_names, "tiles_used": used,
            "tile_collision_shapes": has_tile_collision, "problems": problems,
            "warnings": warnings}


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__,
                                     formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("maps", nargs="+")
    parser.add_argument("--require-layers", default="",
                        help="comma-separated layer names that must exist (substring match)")
    parser.add_argument("--max-tiles", type=int, default=DEFAULT_MAX_TILES)
    parser.add_argument("--json", action="store_true")
    args = parser.parse_args(argv)
    paths = [Path(m) for m in args.maps]
    if any(p.suffix.lower() != ".tmx" or not p.is_file() for p in paths):
        print("Give existing .tmx files.", file=sys.stderr)
        return 2
    required = [n.strip() for n in args.require_layers.split(",") if n.strip()]
    try:
        reports = [check_map(p, required, args.max_tiles) for p in paths]
    except (ET.ParseError, TypeError, ValueError) as exc:
        print(f"Could not read the map: {exc}", file=sys.stderr)
        return 2
    ok = not any(r["problems"] for r in reports)
    if args.json:
        print(json.dumps({"ok": ok, "maps": reports}, indent=2))
    else:
        for r in reports:
            print(("PASS " if not r["problems"] else "FAIL ") + r["map"])
            for line in r["problems"] + [f"(warning) {w}" for w in r["warnings"]]:
                print(f"- {line}")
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
