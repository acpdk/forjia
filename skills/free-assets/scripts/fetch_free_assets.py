#!/usr/bin/env python3
"""Search and download free, clearly licensed game assets with no browser and no account.

Usage:
  python fetch_free_assets.py search SOURCE|all QUERY [--type T] [--limit N]
                              [--style S] [--max-triangles N] [--min-res N]
  python fetch_free_assets.py get SOURCE ID --out DIR [--res 2k] [--format png]
                              [--ledger docs/assets.csv] [--dry-run]

Sources (all CC0 unless noted):
  polyhaven  textures, hdris, models   https://api.polyhaven.com  (no key)
  ambientcg  materials, hdris, models  https://ambientcg.com/api/v3/assets  (no key)
  freesound  sound effects, CC0 only   https://freesound.org/apiv2  (FREESOUND_API_KEY; the
             high-quality preview is downloaded, which needs no OAuth)
  registry   GLB models               Open Source 3D Assets JSON registry on GitHub (no key;
             licence per collection, only CC0 collections are offered)
  kaykit     low-poly GLB and glTF models, some rigged with clips; ids from the bundled index,
             files from the author's GitHub repositories (no key)
  mesh2motion  animation clips for its own skeletons (human, fox, horse, bird, dragon, kaiju,
             snake, spider, shark), one small GLB each (no key); put them on the game's character
             with retarget_clips.py (blender-rigging-anim)
  sketchfab  models of many authors, CC0 and CC-BY only, as glTF. Searching needs nothing;
             downloading needs SKETCHFAB_API_TOKEN (`forjia services connect sketchfab`)
  opengameart  music, sound effects, 2D art, 3D art and textures uploaded as CC0, from the
             zuujis-cc0 copies on GitHub (no key; --type is required to search)

`search all QUERY --type textures|hdris|models|animations|sound|music|sprites` asks every source
that has them. --style, --max-triangles and --min-res narrow it.

`get` checks that each file is what its name says, unpacks archives, keeps a copy in the cache of
this computer (~/.forjia/cache/assets), saves the files under --out/<source>-<id>/ and appends one
row per asset to the asset-production-plan ledger (source=external, licence, author, url), so the
release checks find every credit. Prints one JSON object. Exit codes: 0 ok, 1 nothing found or a
download failed, 2 bad input, 3 the source needs a key that is not set. Python 3.10+, standard
library.
"""

from __future__ import annotations

import argparse
import csv
import json
import sys
import traceback
from pathlib import Path

from free_files import fetch, same_files, unpack
from free_packs import kaykit_files, mesh2motion_files, registry_files
from free_search import KINDS, SEARCH, search
from free_sites import ambientcg_files, freesound_files, opengameart_files, polyhaven_files
from free_sketchfab import sketchfab_files
from free_web import Problem, http_get, safe_name

for stream in (sys.stdout, sys.stderr):
    if hasattr(stream, "reconfigure"):
        stream.reconfigure(encoding="utf-8")

LEDGER_FIELDS = ("id", "name", "type", "owner_tool", "state", "milestone", "budget", "source",
                 "licence", "author", "url", "ai_tool", "references", "notes")
LEDGER_TYPE = {"textures": "texture", "hdris": "texture", "models": "mesh", "material": "texture",
               "hdri": "texture", "3d-model": "mesh", "decal": "texture", "terrain": "texture",
               "plain-image": "texture", "sound": "sfx", "music": "music", "sprites": "sprite",
               "animations": "animation"}
FILES = {"polyhaven": polyhaven_files, "ambientcg": ambientcg_files,
         "freesound": freesound_files, "registry": registry_files,
         "kaykit": kaykit_files, "mesh2motion": mesh2motion_files,
         "opengameart": opengameart_files, "sketchfab": sketchfab_files}


def append_ledger(ledger: Path, source: str, asset_id: str, meta: dict, saved: list[str]) -> str:
    rows = []
    if ledger.is_file():
        with ledger.open(encoding="utf-8", newline="") as handle:
            rows = list(csv.DictReader(handle))
    row_id = f"FREE-{source}-{safe_name(asset_id)}"
    if any(r.get("id") == row_id for r in rows):
        return row_id
    ledger.parent.mkdir(parents=True, exist_ok=True)
    new = not ledger.is_file() or ledger.stat().st_size == 0
    with ledger.open("a", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=LEDGER_FIELDS)
        if new:
            writer.writeheader()
        writer.writerow({"id": row_id, "name": meta["name"],
                         "type": LEDGER_TYPE.get(meta["type"], "texture"),
                         "owner_tool": "free-assets", "state": "blockout", "milestone": "prototype",
                         "budget": "", "source": "external", "licence": meta["licence"],
                         "author": meta["author"], "url": meta["url"], "ai_tool": "",
                         "references": "", "notes": "; ".join(saved[:4])})
    return row_id


def get(args, opener) -> dict:
    fmt = args.format or ("" if args.source == "opengameart" else "png")
    meta, wanted = FILES[args.source](args.id, args.res, fmt, opener)
    if not wanted:
        raise Problem(f"{args.source} {args.id}: no file at {args.res} {fmt}; "
                      "try another --res or --format")
    folder = Path(args.out) / f"{args.source}-{safe_name(args.id)}"
    for _, relative, *_ in wanted:  # check every path before downloading anything
        inside(folder, relative)
    files, kept = [], 0
    for url, relative, *how in [] if args.dry_run else wanted:
        data, cached = fetch(url, relative, opener, **(how[0] if how else {}))
        kept += cached
        files += unpack(data, relative) if relative.endswith(".zip") else [(relative, data)]
    targets = [(inside(folder, relative), data) for relative, data in files]
    twins = same_files(Path(args.out), folder, files)
    for target, data in targets:
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(data)
    saved = ([str(folder / relative) for _, relative, *_ in wanted] if args.dry_run
             else [str(target) for target, _ in targets])
    row = None if args.dry_run else append_ledger(Path(args.ledger), args.source, args.id, meta,
                                                  saved)
    credit = meta["licence"] != "CC0-1.0"
    warnings = [f"{len(twins)} equal file(s) are already in the game, such as {twins[0]}: use one "
                "copy"] if twins else []
    if credit:
        warnings.append(f"{meta['licence']} asks to name the author in the game: "
                        f"\"{meta['name']}\" by {meta['author']}, {meta['url']}, {meta['licence']}")
    return {"ok": True, "summary": f"{'Would save' if args.dry_run else 'Saved'} {len(saved)} "
            f"file(s) of {meta['name']} ({meta['licence']}).",
            "data": {"files": saved, "licence": meta["licence"], "commercial": True,
                     "credit": credit, "author": meta["author"], "url": meta["url"],
                     "ledger_row": row, "from_cache": kept, "dry_run": args.dry_run},
            "warnings": warnings, "next": "forjia run asset-production-plan/check_asset_list.py "
                                          + args.ledger}


def inside(folder: Path, relative: str) -> Path:
    if folder.resolve() not in (folder / relative).resolve().parents:
        raise Problem(f"refusing a file outside {folder}: {relative}")
    return folder / relative


def parser() -> argparse.ArgumentParser:
    main = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    sub = main.add_subparsers(dest="command", required=True)
    find = sub.add_parser("search")
    find.add_argument("source", choices=["all", *sorted(SEARCH)])
    find.add_argument("query")
    find.add_argument("--type", dest="kind", help=f"with all: {', '.join(KINDS)}")
    find.add_argument("--limit", type=int, default=10)
    find.add_argument("--style", choices=("realistic", "low-poly"),
                      help="with all: leave out the sources of another style")
    find.add_argument("--max-triangles", type=int,
                      help="as the source counts them; `forjia asset check` counts the file")
    find.add_argument("--min-res", type=int, help="longest side of the textures, in pixels")
    fetch = sub.add_parser("get")
    fetch.add_argument("source", choices=sorted(FILES))
    fetch.add_argument("id")
    fetch.add_argument("--out", required=True)
    fetch.add_argument("--res", default="2k", help="polyhaven 1k/2k/4k, ambientcg 1K/2K/4K")
    fetch.add_argument("--format",
                       help="polyhaven png/jpg/exr/hdr, ambientcg png/jpg, freesound mp3/ogg "
                            "(default png); opengameart: keep only this file type")
    fetch.add_argument("--ledger", default="docs/assets.csv")
    fetch.add_argument("--dry-run", action="store_true")
    return main


def main(argv: list[str] | None = None, opener=http_get) -> int:
    args = parser().parse_args(argv)
    try:
        if args.command == "search":
            result = search(args.source, args.query, args.kind, max(1, args.limit), opener,
                            args.style, args.max_triangles, args.min_res)
        else:
            result = get(args, opener)
    except Problem as exc:
        print(json.dumps({"ok": False, "summary": str(exc), "data": {}, "warnings": [],
                          "next": None}, ensure_ascii=False))
        return exc.code
    except (OSError, ValueError, KeyError) as exc:
        print(json.dumps({"ok": False, "summary": f"{args.source}: {exc}", "data": {},
                          "warnings": [], "next": None}, ensure_ascii=False))
        return 1
    print(json.dumps(result, ensure_ascii=False))
    return 0 if result["ok"] else 1


if __name__ == "__main__":
    try:
        sys.exit(main())
    except (ArithmeticError, AttributeError, LookupError, RecursionError, TypeError,
            ValueError) as exc:  # a value of the wrong type, or a file that is not UTF-8
        frame = traceback.extract_tb(exc.__traceback__)[-1]
        where = f"line {frame.lineno} of {Path(frame.filename).name}"
        said = f"bad input: {type(exc).__name__}: {exc} ({where})"
        print(json.dumps({"ok": False, "summary": said}) if "--json" in sys.argv else said)
        sys.exit(2)
