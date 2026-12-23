"""`forjia map`: an index of the game project's scenes, scripts and assets.

Written to `.forjia/map.json` and refreshed incrementally (files whose size and modification
time did not change keep their entry), so a worker reads one file to find where things are
instead of walking the repository. Scripts list their classes, functions and signals; Godot
scenes list their root node and the scripts and scenes they use. `--find TEXT` answers "where
is X" from the map; --full returns the whole map in the envelope.
"""

from __future__ import annotations

import json
import os
import re
from pathlib import Path

from forjia.envelope import BadInput, Envelope, ok
from forjia.lean.estimate import json_tokens, saving, text_tokens
from forjia.locations import STATE_DIR_NAME, find_project

MAP_FILE = "map.json"
VERSION = 1
MAX_SYMBOLS = 40
MAX_FIND = 30
MAX_PARSE_BYTES = 2 * 1024 * 1024
SKIP_DIRS = {".git", ".hg", ".svn", STATE_DIR_NAME, ".godot", ".import", "node_modules",
             "Library", "Temp", "Logs", "obj", "Intermediate", "Saved", "DerivedDataCache",
             "Binaries", "build", "Build", "builds", "dist", ".venv", "venv", "__pycache__",
             ".vs", ".idea", ".vscode", "UserSettings"}
KINDS = {
    "scene": {".tscn", ".scn", ".unity", ".umap", ".prefab", ".level"},
    "script": {".gd", ".cs", ".cpp", ".cc", ".h", ".hpp", ".js", ".mjs", ".ts", ".py", ".lua",
               ".gdshader", ".shader", ".hlsl", ".glsl", ".wgsl"},
    "mesh": {".glb", ".gltf", ".fbx", ".obj", ".blend"},
    "texture": {".png", ".jpg", ".jpeg", ".webp", ".tga", ".exr", ".hdr", ".svg", ".ktx2"},
    "audio": {".wav", ".ogg", ".mp3", ".flac", ".mid"},
    "resource": {".tres", ".res", ".uasset", ".asset", ".mat", ".anim", ".controller"},
    "data": {".json", ".yaml", ".yml", ".csv", ".cfg", ".ini", ".toml", ".godot", ".uproject"},
    "doc": {".md", ".txt"},
}
BY_SUFFIX = {suffix: kind for kind, suffixes in KINDS.items() for suffix in suffixes}
SYMBOLS = {
    ".gd": [("class", r"^class_name\s+(\w+)"), ("extends", r"^extends\s+([\w.\"/:]+)"),
            ("func", r"^(?:static\s+)?func\s+(\w+)"), ("signal", r"^signal\s+(\w+)")],
    ".cs": [("class", r"\b(?:class|struct|interface|enum|record)\s+(\w+)"),
            ("func", r"^\s*(?:public|private|protected|internal)[\w\s<>\[\],]*?\s(\w+)\s*\(")],
    ".cpp": [("func", r"^[\w:<>*&\s]+?\b(\w+::\w+)\s*\([^;]*$")],
    ".h": [("class", r"^\s*(?:class|struct)\s+(?:\w+_API\s+)?(\w+)\b[^;]*$")],
    ".js": [("class", r"^\s*(?:export\s+)?(?:default\s+)?class\s+(\w+)"),
            ("func", r"^\s*(?:export\s+)?(?:async\s+)?function\s*\*?\s*(\w+)"),
            ("func", r"^\s*export\s+const\s+(\w+)\s*=")],
    ".py": [("class", r"^class\s+(\w+)"), ("func", r"^(?:async\s+)?def\s+(\w+)")],
    ".lua": [("func", r"^\s*(?:local\s+)?function\s+([\w.:]+)")],
}
SYMBOLS[".cc"] = SYMBOLS[".cpp"]
SYMBOLS[".hpp"] = SYMBOLS[".h"]
SYMBOLS[".mjs"] = SYMBOLS[".ts"] = SYMBOLS[".js"]
COMPILED = {s: [(k, re.compile(p, re.MULTILINE)) for k, p in rules] for s, rules in
            SYMBOLS.items()}
TSCN_NODE = re.compile(r'^\[node name="([^"]+)"(?: type="(\w+)")?', re.MULTILINE)
TSCN_EXT = re.compile(r'^\[ext_resource[^\]]*path="([^"]+)"', re.MULTILINE)


def symbols(path: Path) -> dict[str, list[str]]:
    rules = COMPILED.get(path.suffix.lower())
    if not rules or path.stat().st_size > MAX_PARSE_BYTES:
        return {}
    text = path.read_text(encoding="utf-8", errors="replace")
    found: dict[str, list[str]] = {}
    for kind, pattern in rules:
        for name in pattern.findall(text):
            names = found.setdefault(kind, [])
            if name not in names and len(names) < MAX_SYMBOLS:
                names.append(name)
    return found


def scene_info(path: Path) -> dict:
    if path.suffix.lower() != ".tscn" or path.stat().st_size > MAX_PARSE_BYTES:
        return {}
    text = path.read_text(encoding="utf-8", errors="replace")
    nodes = TSCN_NODE.findall(text)
    info: dict = {"nodes": len(nodes), "uses": sorted(set(TSCN_EXT.findall(text)))[:MAX_SYMBOLS]}
    if nodes:
        info["root"] = f"{nodes[0][0]}:{nodes[0][1] or 'instance'}"
    return info


def walk(root: Path):
    for folder, dirs, files in os.walk(root):
        dirs[:] = sorted(d for d in dirs if d not in SKIP_DIRS and not d.startswith("."))
        for name in sorted(files):
            path = Path(folder) / name
            if path.is_file():  # not a broken link, a pipe or a socket
                yield path


def entry(path: Path, root: Path, stat: os.stat_result) -> dict:
    kind = BY_SUFFIX.get(path.suffix.lower(), "other")
    item = {"path": path.relative_to(root).as_posix(), "kind": kind, "bytes": stat.st_size,
            "mtime": int(stat.st_mtime)}
    if kind == "script":
        item.update(symbols(path))
    elif kind == "scene":
        item.update(scene_info(path))
    return item


def build(root: Path, previous: dict) -> tuple[list[dict], int]:
    old = {e["path"]: e for e in previous.get("files", [])} \
        if previous.get("version") == VERSION else {}
    files, refreshed = [], 0
    for path in walk(root):
        stat = path.stat()
        rel = path.relative_to(root).as_posix()
        cached = old.get(rel)
        if cached and cached["bytes"] == stat.st_size and cached["mtime"] == int(stat.st_mtime):
            files.append(cached)
            continue
        files.append(entry(path, root, stat))
        refreshed += 1
    return files, refreshed


def summary(files: list[dict]) -> dict:
    kinds: dict[str, int] = {}
    folders: dict[str, int] = {}
    for item in files:
        kinds[item["kind"]] = kinds.get(item["kind"], 0) + 1
        top = item["path"].split("/", 1)[0] if "/" in item["path"] else "."
        folders[top] = folders.get(top, 0) + 1
    return {"files": len(files), "by_kind": kinds,
            "folders": dict(sorted(folders.items(), key=lambda kv: -kv[1])[:20])}


def find(files: list[dict], text: str) -> list[dict]:
    needle = text.lower()
    hits = []
    for item in files:
        names = [n for k in ("class", "func", "signal", "extends") for n in item.get(k, [])]
        matched = [n for n in names if needle in n.lower()]
        if matched or needle in item["path"].lower():
            hits.append({"path": item["path"], "kind": item["kind"], "matches": matched[:10]})
    return hits


def project_map(path: str | None = None, full: bool = False, find_text: str | None = None,
                dry_run: bool = False) -> Envelope:
    start = Path(path) if path else None
    if start is not None and not start.is_dir():
        raise BadInput(f"Folder not found: {start}.")
    root = find_project(start) or (start or Path.cwd())
    out = root / STATE_DIR_NAME / MAP_FILE
    previous = {}
    if out.is_file():
        try:
            previous = json.loads(out.read_text(encoding="utf-8"))
        except ValueError:
            previous = {}
    files, refreshed = build(root.resolve(), previous)
    document = {"version": VERSION, "root": str(root), **summary(files), "files": files}
    if not dry_run:
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(json.dumps(document, indent=1), encoding="utf-8")
    raw = text_tokens(sum(f["bytes"] for f in files if f["kind"] in ("script", "scene")))
    data = {"map": str(out), "refreshed": refreshed, **summary(files)}
    if find_text:
        hits = find(files, find_text)
        data["found"] = hits[:MAX_FIND]
        data["hidden_found"] = max(0, len(hits) - MAX_FIND)
    if full:
        data["entries"] = files
    data["tokens"] = saving(raw, json_tokens(data))
    if dry_run:
        data["dry_run"] = True
    what = f"{len(data['found'])} matches for '{find_text}'; " if find_text else ""
    return ok(f"{what}Mapped {len(files)} files ({refreshed} new or changed) into {out.name}.",
              data, next=None if find_text else "forjia map --find NAME")
