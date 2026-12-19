"""Run the engine contract against real editors and write a report: `uv run python
scripts/real_engines.py --engines unity,unreal,godot --out real-run`.

For the person's own computer, not CI: CI has no Unity or Unreal licence or GPU (D2, D31).
Each engine runs in a new project under --out through `forjia engine OP --access cli`, in
this order: create, info, import a PNG and a glTF, the bot bridge where it compiles (Unity;
Unreal with --unreal-project), scene and script steps, run, test, build and logs. Every step's
envelope is kept. An operation that only has manual steps for that engine is recorded as
`manual`, not as a failure. A step whose engine was not found is `skipped`, and a skipped
step fails the run: name only the engines that are installed.

Writes OUT/report.json and OUT/report.md. Exit codes: 0 every CLI step passed, 1 a step
failed or was skipped, 2 bad input. docs/REAL-ENGINE-TESTS.md explains the setup and what to
send back.
"""

from __future__ import annotations

import argparse
import base64
import json
import struct
import subprocess
import sys
import time
import zlib
from pathlib import Path

ENGINES = ("godot", "unity", "unreal")
STEP_TIMEOUT_S = 3 * 60 * 60  # an Unreal shipping build can take hours on a first run
SCRIPTS = {
    "godot": ("res://scripts/lantern.gd", "extends Node3D\n\nfunc _ready() -> void:\n"
              "\tprint(\"lantern ready\")\n"),
    "unity": ("Lantern", "using UnityEngine;\n\npublic class Lantern : MonoBehaviour\n{\n"
              "    void Start() { Debug.Log(\"lantern ready\"); }\n}\n"),
}


def png(path: Path, size: int = 64) -> Path:
    """A grey RGB PNG, standard library only."""
    def chunk(kind: bytes, data: bytes) -> bytes:
        return (struct.pack(">I", len(data)) + kind + data
                + struct.pack(">I", zlib.crc32(kind + data) & 0xFFFFFFFF))
    rows = b"".join(b"\x00" + b"\x80\x80\x80" * size for _ in range(size))
    path.write_bytes(b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", struct.pack(">IIBBBBB", size, size,
                     8, 2, 0, 0, 0)) + chunk(b"IDAT", zlib.compress(rows)) + chunk(b"IEND", b""))
    return path


def gltf(path: Path) -> Path:
    """One triangle as a glTF 2.0 file with an embedded buffer."""
    points = struct.pack("<9f", 0, 0, 0, 1, 0, 0, 0, 1, 0)
    uri = "data:application/octet-stream;base64," + base64.b64encode(points).decode("ascii")
    path.write_text(json.dumps({
        "asset": {"version": "2.0"}, "scene": 0, "scenes": [{"nodes": [0]}],
        "nodes": [{"mesh": 0, "name": "Lantern"}],
        "meshes": [{"primitives": [{"attributes": {"POSITION": 0}}]}],
        "accessors": [{"bufferView": 0, "componentType": 5126, "count": 3, "type": "VEC3",
                       "min": [0, 0, 0], "max": [1, 1, 0]}],
        "bufferViews": [{"buffer": 0, "byteLength": len(points)}],
        "buffers": [{"byteLength": len(points), "uri": uri}]}), encoding="utf-8")
    return path


def steps(engine: str, project: Path, assets: Path, unreal_project: Path | None) -> list:
    """(label, forjia arguments) in order; project paths are passed to every engine step."""
    if engine == "unreal" and unreal_project:
        project = unreal_project
    create = [] if engine == "unreal" and unreal_project else [
        ("project.create", ["engine", "project.create", "--path", project, "--name",
                            "LanternKeeper", "--template", "3d"])]
    common = [("project.info", ["engine", "project.info"]),
              ("asset.import png", ["engine", "asset.import", "--file", assets / "lantern.png"]),
              ("asset.import gltf",
               ["engine", "asset.import", "--file", assets / "lantern.gltf"])]
    if engine == "godot":
        path, code = SCRIPTS["godot"]
        rest = [("scene.create", ["engine", "scene.create", "--name", "main", "--kind", "3d"]),
                ("scene.add", ["engine", "scene.add", "--scene", "res://scenes/main.tscn",
                               "--primitive", "box", "--name", "Crate"]),
                ("script.add", ["engine", "script.add", "--path", path, "--code", code]),
                ("input.map", ["engine", "input.map", "--actions", '{"jump": ["space"]}']),
                ("run", ["engine", "run", "--seconds", "5"]),
                ("capture", ["engine", "capture"])]
    elif engine == "unity":
        name, code = SCRIPTS["unity"]
        rest = [("play bridge", ["play", "bridge", "--engine", "unity", "--project", project]),
                ("script.add (compiles the bridge too)",
                 ["engine", "script.add", "--name", name, "--code", code]),
                ("test EditMode", ["engine", "test"]),
                ("build", ["engine", "build"])]
    else:
        bridge = [("play bridge", ["play", "bridge", "--engine", "unreal", "--project",
                                   project])] if unreal_project else []
        rest = [*bridge, ("run", ["engine", "run", "--seconds", "20"]),
                ("test", ["engine", "test"]),
                ("build development", ["engine", "build", "--configuration", "development"])]
    rest.append(("logs", ["engine", "logs"]))
    return [(label, args, project) for label, args in create + common + rest]


def run_step(engine: str, label: str, args: list, project: Path) -> dict:
    command = [sys.executable, "-m", "forjia", *map(str, args)]
    if args[0] == "engine":
        command += ["--engine", engine, "--access", "cli"]
        if args[1] != "project.create":
            command += ["--project", str(project)]
    start = time.monotonic()
    try:
        done = subprocess.run(command, capture_output=True, text=True, encoding="utf-8",
                              errors="replace", timeout=STEP_TIMEOUT_S)
        code, out = done.returncode, done.stdout
    except subprocess.TimeoutExpired:
        code, out = 1, json.dumps({"ok": False, "summary": "timed out", "data": {}})
    try:
        envelope = json.loads(out)
    except json.JSONDecodeError:
        envelope = {"ok": False, "summary": "no JSON envelope", "data": {"stdout": out[-2000:]}}
    access = (envelope.get("data") or {}).get("access")
    status = "pass" if code == 0 else "manual" if access in ("manual", "computer-use") else (
        "skipped" if code == 3 else "fail")
    return {"engine": engine, "step": label, "status": status, "exit": code,
            "seconds": round(time.monotonic() - start, 1), "summary": envelope.get("summary"),
            "envelope": envelope}


def markdown(results: list[dict]) -> str:
    lines = ["# Real-engine run", "", "| Engine | Step | Status | Seconds | Summary |",
             "|---|---|---|---|---|"]
    lines += [f"| {r['engine']} | {r['step']} | {r['status']} | {r['seconds']} | "
              f"{str(r['summary'] or '').replace('|', '/')[:160]} |" for r in results]
    return "\n".join(lines) + "\n"


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--engines", required=True,
                        help=f"comma list of the installed engines to test: {', '.join(ENGINES)}")
    parser.add_argument("--out", required=True, help="new folder for projects and the report")
    parser.add_argument("--unreal-project", help="an existing C++ Unreal project folder: "
                        "also compiles the bot bridge into it (D31)")
    args = parser.parse_args(argv)
    engines = [e.strip() for e in args.engines.split(",") if e.strip()]
    out = Path(args.out).resolve()
    if any(e not in ENGINES for e in engines) or (out.exists() and any(out.iterdir())):
        print(f"error: engines must be among {', '.join(ENGINES)} and --out must be a new or "
              "empty folder", file=sys.stderr)
        return 2
    assets = out / "assets"
    assets.mkdir(parents=True)
    png(assets / "lantern.png")
    gltf(assets / "lantern.gltf")
    unreal = Path(args.unreal_project).resolve() if args.unreal_project else None
    results: list[dict] = []
    for engine in engines:
        for label, step_args, project in steps(engine, out / engine, assets, unreal):
            result = run_step(engine, label, step_args, project)
            results.append(result)
            print(f"{engine}: {label}: {result['status']} ({result['summary']})", flush=True)
            if result["status"] == "skipped" and label in ("project.create", "project.info"):
                break  # the engine is not installed: nothing else can run
    (out / "report.json").write_text(json.dumps(results, indent=1), encoding="utf-8")
    (out / "report.md").write_text(markdown(results), encoding="utf-8")
    print(f"Report: {out / 'report.md'}")
    return 1 if any(r["status"] in ("fail", "skipped") for r in results) else 0


if __name__ == "__main__":
    sys.exit(main())
