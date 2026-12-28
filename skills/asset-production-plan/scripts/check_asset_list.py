#!/usr/bin/env python3
"""Validate the asset list (docs/assets.csv): fields, states, licences and milestone targets.

Checks every row: unique id; valid type, state, source and milestone; external assets have a
licence that gives permission and a URL; a licence that is not a known open one has its proof in
licences/<id>.* beside the list; attribution licences (CC-BY, CC-BY-SA, OFL) have an author;
AI-generated assets name the tool; non-commercial licences fail with --commercial.
Options: --milestone M fails when assets due by M are not verified; --files ROOT checks that
integrated and verified assets exist under ROOT; --notices FILE checks that every author who
needs attribution is credited in that file; --every-file ROOT (repeatable) fails on an image,
sound, model, font or video under ROOT that no row covers. A row covers a file whose name is the
row's name, alone or followed by _ - . or a space (all four count as the same); the files of
a folder with the row's name; and the files or folders (ending in /) written in the row's notes.

Exit codes: 0 valid, 1 problems found, 2 bad input.
"""

from __future__ import annotations

import argparse
import csv
import json
import re
import sys
import traceback
from pathlib import Path

# Windows consoles default to a legacy code page; the JSON and CSV output is UTF-8.
if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")

REQUIRED = ("id", "name", "type", "owner_tool", "state", "milestone", "source", "licence",
            "author", "url", "ai_tool")
TYPES = {"mesh", "skeletal-mesh", "texture", "material", "animation", "sprite", "tileset", "ui",
         "vfx", "font", "sfx", "music", "ambience", "voice", "level", "cinematic", "other"}
STATES = ("brief", "blockout", "final", "integrated", "verified")
CUT = "cut"
SOURCES = {"original", "external", "ai-generated"}
MILESTONES = ("concept", "prototype", "vertical-slice", "alpha", "beta", "release")
ATTRIBUTION = ("CC-BY-", "OFL-")
NON_COMMERCIAL = ("-NC",)
OPEN_LICENCE = re.compile(
    r"CC0-1\.0|CC-BY(-NC)?(-SA|-ND)?-[1-4]\.\d|OFL-1\.[01]|MIT(-0)?|Apache-2\.0|"
    r"BSD-[23]-Clause|0BSD|ISC|Zlib|Unlicense")
# What people write when nobody gave permission: free to download is not a licence.
NO_PERMISSION = {"unknown", "none", "no", "n/a", "na", "?", "tbd", "free", "free to use",
                 "royalty free", "fair use", "copyrighted", "all rights reserved", "original",
                 "personal use", "internet", "web", "google", "google images", "youtube",
                 "pinterest", "fan art", "ripped"}
IN_PROJECT = ("blockout", "final", "integrated", "verified")
MEDIA = {".png", ".jpg", ".jpeg", ".webp", ".gif", ".bmp", ".tga", ".tif", ".tiff", ".psd", ".svg",
         ".hdr", ".exr", ".dds", ".ktx", ".ktx2", ".wav", ".ogg", ".mp3", ".flac", ".opus", ".m4a",
         ".aif", ".aiff", ".mid", ".sf2", ".glb", ".gltf", ".fbx", ".obj", ".blend", ".usdz",
         ".bvh", ".vox", ".ttf", ".otf", ".woff", ".woff2", ".mp4", ".webm", ".ogv", ".mov"}


def load_rows(path: Path) -> list[dict]:
    with path.open(newline="", encoding="utf-8") as handle:
        reader = csv.DictReader(handle)
        missing = [c for c in REQUIRED if c not in (reader.fieldnames or [])]
        if missing:
            raise ValueError(f"missing columns: {', '.join(missing)}")
        return [{k: (v or "").strip() for k, v in row.items() if k} for row in reader]


def permission_problems(row: dict, label: str, proofs: Path) -> list[str]:
    """An external asset needs a licence that says yes, and proof when it is not an open one."""
    licence = row["licence"]
    if not licence:
        return [f"{label}: external asset needs a licence"]
    if re.sub(r"[\s_-]+", " ", licence.lower()).strip(" .") in NO_PERMISSION:
        return [f"{label}: '{licence}' gives no permission; replace the asset, or get a licence "
                "from its owner"]
    if OPEN_LICENCE.fullmatch(licence) or row["state"] not in IN_PROJECT:
        return []
    wanted = row["id"].lower()
    if proofs.is_dir() and any(p.is_file() and p.stat().st_size and p.stem.lower() == wanted
                               for p in proofs.iterdir()):
        return []
    return [f"{label}: licence '{licence}' is not a known open licence (SPDX id); save its text, "
            f"receipt or contract as {proofs.as_posix()}/{row['id']}.*, or replace the asset"]


def check_licence(row: dict, label: str, commercial: bool,
                  proofs: Path) -> tuple[list[str], list[str]]:
    problems, warnings = [], []
    licence, source = row["licence"], row["source"]
    if source == "external":
        problems += permission_problems(row, label, proofs)
        if not row["url"]:
            problems.append(f"{label}: external asset needs the URL where it was obtained")
    if source == "ai-generated":
        if not row["ai_tool"]:
            problems.append(f"{label}: AI-generated asset needs ai_tool (tool and model)")
        warnings.append(f"{label}: AI-generated; check the tool's terms and store disclosure rules")
    if licence.startswith(ATTRIBUTION) and not row["author"]:
        problems.append(f"{label}: {licence} requires attribution; fill author")
    if commercial and any(tag in licence for tag in NON_COMMERCIAL):
        problems.append(f"{label}: {licence} forbids commercial use")
    if "-ND" in licence:
        warnings.append(f"{label}: {licence} forbids modified versions")
    return problems, warnings


def check_row(row: dict, seen: set, commercial: bool, proofs: Path) -> tuple[list[str], list[str]]:
    label = row["id"] or row["name"] or "row"
    problems = []
    if not row["id"] or row["id"] in seen:
        problems.append(f"{label}: id missing or duplicated")
    seen.add(row["id"])
    for column, allowed in (("type", TYPES), ("state", set(STATES) | {CUT}),
                            ("source", SOURCES), ("milestone", set(MILESTONES))):
        if row[column] not in allowed:
            problems.append(f"{label}: {column} '{row[column]}' not in {sorted(allowed)}")
    if not row["name"]:
        problems.append(f"{label}: name missing")
    more, warnings = check_licence(row, label, commercial, proofs)
    return problems + more, warnings


def due_problems(rows: list[dict], milestone: str) -> list[str]:
    limit = MILESTONES.index(milestone)
    return [f"{r['id']}: due by {r['milestone']} but state is {r['state']}" for r in rows
            if r["milestone"] in MILESTONES and MILESTONES.index(r["milestone"]) <= limit
            and r["state"] not in ("verified", CUT)]


def file_problems(rows: list[dict], root: Path) -> list[str]:
    if not root.is_dir():
        raise ValueError(f"{root} is not a folder")
    stems = {p.stem.lower() for p in root.rglob("*") if p.is_file()}
    return [f"{r['id']}: {r['state']} but no file named {r['name']} under {root}" for r in rows
            if r["state"] in ("integrated", "verified") and r["name"].lower() not in stems]


def covers(row: dict, relative: Path) -> bool:
    name, stem, *folders = (re.sub(r"[\s_.-]+", "_", text.lower())
                            for text in (row["name"], relative.stem, *relative.parts[:-1]))
    if name and (stem == name or stem.startswith(name + "_") or name in folders):
        return True
    path = "/" + relative.as_posix().lower()
    for note in re.split(r"[;,\n]", row.get("notes", "").lower().replace("\\", "/")):
        note = note.strip()
        if note.endswith("/") and "/" + note.strip("/") + "/" in path:
            return True
        if note and note.rsplit("/", 1)[-1] == relative.name.lower():
            return True
    return False


def unlisted_problems(rows: list[dict], root: Path) -> list[str]:
    if not root.is_dir():
        raise ValueError(f"{root} is not a folder")
    live = [r for r in rows if r["state"] != CUT]
    files = (p.relative_to(root) for p in sorted(root.rglob("*"))
             if p.is_file() and p.suffix.lower() in MEDIA)
    return [f"{(root / f).as_posix()}: no row says where it comes from; add its row with source "
            "and licence, or remove the file" for f in files
            if not any(part.startswith(".") for part in f.parts)
            and not any(covers(r, f) for r in live)]


def notice_problems(rows: list[dict], notices: Path) -> list[str]:
    text = notices.read_text(encoding="utf-8").lower()
    return [f"{r['id']}: author '{r['author']}' not credited in {notices.name}" for r in rows
            if r["licence"].startswith(ATTRIBUTION) and r["state"] != CUT
            and r["author"] and r["author"].lower() not in text]


def parse_args(argv):
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("assets", help="asset list CSV, usually docs/assets.csv")
    parser.add_argument("--milestone", choices=MILESTONES, help="fail on assets due by it")
    parser.add_argument("--files", help="engine or export folder holding integrated assets")
    parser.add_argument("--notices", help="credits / third-party notices file to check")
    parser.add_argument("--every-file", action="append", default=[], metavar="ROOT",
                        help="fail on media files under ROOT that no row covers; repeatable")
    parser.add_argument("--commercial", action="store_true", help="the game will be sold")
    parser.add_argument("--json", action="store_true", help="print JSON")
    return parser.parse_args(argv)


def main(argv: list[str] | None = None) -> int:
    args = parse_args(argv)
    try:
        rows = load_rows(Path(args.assets))
        problems, warnings, seen = [], [], set()
        proofs = Path(args.assets).parent / "licences"
        for row in rows:
            found, warned = check_row(row, seen, args.commercial, proofs)
            problems, warnings = problems + found, warnings + warned
        if args.milestone:
            problems += due_problems(rows, args.milestone)
        if args.files:
            problems += file_problems(rows, Path(args.files))
        for root in args.every_file:
            problems += unlisted_problems(rows, Path(root))
        if args.notices:
            problems += notice_problems(rows, Path(args.notices))
    except (OSError, ValueError, csv.Error) as error:
        print(f"error: {error}", file=sys.stderr)
        return 2
    states = {s: sum(1 for r in rows if r["state"] == s) for s in (*STATES, CUT)}
    if args.json:
        print(json.dumps({"ok": not problems, "assets": len(rows), "by_state": states,
                          "problems": problems, "warnings": warnings}, indent=2))
    else:
        for line in problems:
            print(f"problem: {line}")
        for line in warnings:
            print(f"warning: {line}")
        print(f"{len(rows)} asset(s): " + ", ".join(f"{v} {k}" for k, v in states.items()))
    return 1 if problems else 0


if __name__ == "__main__":
    try:
        sys.exit(main())
    except (ArithmeticError, AttributeError, LookupError, RecursionError, TypeError,
            ValueError) as exc:  # a value of the wrong type, or a file that is not UTF-8
        line = traceback.extract_tb(exc.__traceback__)[-1].lineno
        said = f"bad input: {type(exc).__name__}: {exc} (line {line} of the script)"
        print(json.dumps({"ok": False, "summary": said}) if "--json" in sys.argv else said)
        sys.exit(2)
