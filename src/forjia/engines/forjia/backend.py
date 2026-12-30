"""ForjIA Engine backend: a Rust project whose scenes, controls and sounds are JSON.

The game is a program that checks and plays itself without a window and answers with JSON
(https://github.com/acpdk/forjia-engine). The operations write its files, compile it with Cargo
and ask that program, so what it says is what the player gets.
"""

from __future__ import annotations

import shutil
import tempfile
from pathlib import Path

from forjia.engines.base import EngineBackend, log_issues
from forjia.engines.forjia import code, packaging, scenes
from forjia.engines.forjia.files import (
    RUST_NAME_RE,
    checked_name,
    existing_scene,
    path_inside,
    read_json,
    read_manifest,
    restoring,
    scene_format,
    scene_path,
    write_json,
)
from forjia.engines.forjia.game import Answer, ask, cargo, compile_game, require_short_path
from forjia.engines.forjia.playing import Playing
from forjia.engines.forjia.project import (
    crate_name,
    engine_source,
    fetch,
    guide,
    write_project,
)
from forjia.env.known_tools import CARGO_HINT
from forjia.env.tools import require
from forjia.envelope import BadInput, Envelope, checked, ok
from forjia.proc import run

ASSET_FOLDERS = {".glb": "scenes/models", ".png": "scenes/art", ".ttf": "scenes/fonts",
                 ".otf": "scenes/fonts", ".flac": "sounds", ".wav": "sounds", ".ogg": "sounds",
                 ".mp3": "sounds"}
CONVERTED = (".wav", ".ogg", ".mp3")
PROBE = "forjia_probe"  # names a thing that is only there while the engine checks a file


class ForjiaBackend(Playing, EngineBackend):
    name = "forjia"
    tool = "cargo"
    install_hint = CARGO_HINT

    # ------------------------------------------------------------------ project

    def op_project_create(self, p: dict) -> Envelope:
        target = Path(p.get("path") or self.project or p.get("name") or "game").resolve()
        source, name = engine_source(p.get("version")), p.get("name") or target.name
        kind = p.get("template") or "3d"
        if kind not in ("2d", "3d"):
            raise BadInput("--template must be 2d or 3d.")
        if (target / "Cargo.toml").exists():
            raise BadInput(f"{target} already has a Cargo.toml; use project.info.")
        if p.get("dry_run"):
            return ok(f"Would create a ForjIA Engine project ({source}) in {target} and compile "
                      "it.", {"project": str(target), "name": crate_name(name)})
        cargo("create a ForjIA Engine project")
        require_short_path(target)
        engine = fetch(source)
        main = target / "scenes" / "main.json"
        is_new = not main.exists()
        kept = write_project(target, name, source, engine)
        if kind == "2d" and is_new:
            write_json(main, scenes.new_scene("2d", scene_format(target)))
        self.project = target
        compiled = compile_game(target)
        problems = compiled.problems or self._check(compiled.program, main).problems()
        return checked(problems, f"Created a ForjIA Engine project in {target}.",
                       "The new project does not work; its files are written.",
                       {"project": str(target), "engine": str(source), "log": compiled.log,
                        "scene": "scenes/main.json"},
                       [f"kept your existing {file}" for file in kept],
                       next="forjia engine capture")

    def op_project_info(self, p: dict) -> Envelope:
        project = self.require_project()
        manifest = read_manifest(project)
        engine = manifest["dependencies"]["forja-cli"]
        engine = engine if isinstance(engine, dict) else {"version": engine}
        bindings = self._bindings(project)
        found = sorted(f.stem for f in (project / "scenes").glob("*.json"))
        modules, steps = code.scripts_in(self._scripts_file(project))
        data = {"engine": "forjia", "project": str(project),
                "name": (manifest.get("package") or {}).get("name"),
                "version": engine.get("rev") or engine.get("path") or engine.get("version"),
                "scenes": found, "scripts": steps,
                "helpers": sorted(set(modules) - set(steps)),
                "actions": sorted(bindings.get("actions") or {}),
                "axes": sorted(bindings.get("axes") or {}),
                "sounds": (project / "sounds.json").is_file(), "guide": guide(engine)}
        return ok(f"ForjIA Engine project with {len(found)} scenes and {len(modules)} scripts.",
                  data)

    # ------------------------------------------------------------------ content

    def op_asset_import(self, p: dict) -> Envelope:
        project = self._game()
        source = Path(p.get("file") or "")
        if not source.is_file():
            raise BadInput(f"--file not found: {source}")
        suffix = source.suffix.lower()
        if suffix not in ASSET_FOLDERS:
            raise BadInput(f"ForjIA Engine takes {', '.join(sorted(ASSET_FOLDERS))}. Export models "
                           "as .glb (forjia export ASSET.blend --engine forjia) and pictures as "
                           ".png.")
        home = ASSET_FOLDERS[suffix].split("/")[0]
        folder = path_inside(project, p.get("dest") or ASSET_FOLDERS[suffix])
        if not folder.is_relative_to(project.resolve() / home):
            raise BadInput(f"--dest must be inside {home}/, where the engine looks for it.")
        is_converted = suffix in CONVERTED
        target = folder / (f"{source.stem}.flac" if is_converted else source.name)
        rel = target.relative_to(project.resolve()).as_posix()
        if p.get("dry_run"):
            return ok(f"Would {'convert' if is_converted else 'copy'} {source.name} to {rel}.",
                      {"asset": rel})
        program = self._program(project)
        folder.mkdir(parents=True, exist_ok=True)
        with restoring(target) as undo:
            if is_converted:
                problems = _convert_sound(source, target)
            else:
                problems = []
                if source.resolve() != target:
                    shutil.copyfile(source, target)
            found, details, unsure = ([], {}, []) if problems else self._look_at(program, target)
            problems += found
            undo.kept = not problems
        return checked(problems, f"Imported {rel}.", f"{source.name} was not imported.",
                       {"asset": rel, **details}, unsure,
                       next=f"forjia engine scene.add --asset {rel}"
                       if not problems and suffix in (".glb", ".png") else None)

    def _look_at(self, program: Path, asset: Path) -> tuple[list[str], dict, list[str]]:
        """What the engine says of one file, loaded with a scene of the game: its mistakes, what
        it holds, and a warning when the mistakes of the scene hid it."""
        project = self.require_project()
        suffix, folder = asset.suffix.lower(), project.resolve()
        if suffix == ".flac":
            listed = {"format": 1, "events": {PROBE: {
                "files": [asset.relative_to(folder).as_posix()]}}}
            with _temporary(folder, listed) as sounds:
                answer = self._check(program, self._any_scene(project), "--sounds", sounds.name)
            return self._seen(answer, f"events.{PROBE}", asset)
        file = asset.relative_to(folder / "scenes").as_posix()
        # The rules of this game may ask for things in a scene, so it starts from one it has.
        scene = read_json(self._any_scene(project))
        if suffix == ".glb":
            scene.setdefault("models", {})[PROBE] = file
            group = "models"
        elif suffix == ".png":
            pixels = _png_size(asset)
            scene.setdefault("sheets", {})[PROBE] = {
                "image": file, "cell": list(pixels), "animations": {"still": {"cells": [0]}}}
            group = "sheets"
        else:
            scene.setdefault("fonts", {})[PROBE] = file
            group = "fonts"
        with _temporary(folder / "scenes", scene) as path:
            answer = self._check(program, path)
        return self._seen(answer, f"{group}.{PROBE}", asset)

    @staticmethod
    def _seen(answer: Answer, place: str, asset: Path) -> tuple[list[str], dict, list[str]]:
        problems = _about(answer, place)
        details = (answer.data.get("models") or {}).get(PROBE)
        unsure = [] if answer.ok or problems else [
            f"the engine did not check {asset.name}: the scene it uses for that has mistakes",
            *answer.problems()]
        return problems, {"model": details} if details else {}, unsure

    def op_scene_create(self, p: dict) -> Envelope:
        project = self._game()
        path = scene_path(project, p.get("name"))
        kind, rel = p.get("kind") or "3d", f"scenes/{path.name}"
        if path.exists():
            raise BadInput(f"{rel} already exists.")
        if kind not in ("3d", "2d", "ui"):
            raise BadInput("--kind must be 3d, 2d or ui.")
        if p.get("dry_run"):
            return ok(f"Would write {rel}.")
        program = self._program(project)
        write_json(path, scenes.new_scene(kind, scene_format(project)))
        return ok(f"Created {rel}.", {"scene": rel, "name": path.stem},
                  _still_needed(self._check(program, path)))

    def op_scene_add(self, p: dict) -> Envelope:
        project = self._game()
        path = existing_scene(project, p.get("scene"))
        asset, kind = p.get("asset"), p.get("primitive")
        if bool(asset) == bool(kind):
            raise BadInput("Pass exactly one of --asset or --primitive.")
        if p.get("parent"):
            raise BadInput("Things have no parent in this engine: give --position in the level, "
                           "and move them together in a script.")
        if kind and kind not in scenes.PRIMITIVES:
            raise BadInput(f"--primitive must be one of {', '.join(scenes.PRIMITIVES)}; for "
                           "another shape import a .glb.")
        scene, position = read_json(path), scenes.place(p.get("position"))
        if kind == "camera":
            return self._place_camera(project, path, scene, position, p)
        name = checked_name(p.get("name") or (Path(asset).stem if asset else kind), "--name")
        if any(entity.get("id") == name for entity in scene.setdefault("entities", [])):
            raise BadInput(f"{path.name} already has {name}; pass another --name.")
        if asset:
            entity = self._asset_entity(project, scene, name, asset, position)
        else:
            entity = scenes.primitive(kind, name, position)
        if p.get("dry_run"):
            return ok(f"Would add {name} to scenes/{path.name}.", {"entity": entity})
        program = self._program(project)
        scene["entities"].append(entity)
        return self._write_scene(program, path, scene, f"entities[{len(scene['entities']) - 1}]",
                                 f"Added {name} to scenes/{path.name}.", {"entity": entity})

    def _asset_entity(self, project: Path, scene: dict, name: str, asset: str,
                      position: list[float]) -> dict:
        file = path_inside(project, asset)
        folder = project.resolve() / "scenes"
        if not file.is_file() or not file.is_relative_to(folder):
            raise BadInput(f"{asset} is not a file of scenes/; run asset.import first.")
        relative, suffix = file.relative_to(folder).as_posix(), file.suffix.lower()
        if suffix == ".png":
            return scenes.add_picture(scene, name, relative, position, _png_size(file))
        if suffix != ".glb":
            raise BadInput("--asset takes a .glb model or a .png picture.")
        problems, details, unsure = self._look_at(self._program(project), file)
        if problems or unsure:
            raise BadInput(f"{asset} cannot be added yet.", {"problems": problems or unsure})
        size = [round(max(side, 0.01), 4) for side in details["model"]["size"]]
        return scenes.add_model(scene, name, relative, position, size)

    def _place_camera(self, project: Path, path: Path, scene: dict, position: list[float],
                      p: dict) -> Envelope:
        """A scene has one camera, so adding it moves the one that is there."""
        camera = {**(scene.get("camera") or {}), "position": position}
        if p.get("dry_run"):
            return ok(f"Would move the camera of scenes/{path.name}.", {"camera": camera})
        scene["camera"] = camera
        return self._write_scene(self._program(project), path, scene, "camera",
                                 f"Moved the camera of scenes/{path.name}; its target is still "
                                 f"{camera.get('target')}.", {"camera": camera})

    def _write_scene(self, program: Path, path: Path, scene: dict, place: str, done: str,
                     data: dict) -> Envelope:
        """Writes the scene unless the engine finds a mistake in `place`, what was changed."""
        with restoring(path) as undo:
            write_json(path, scene)
            answer = self._check(program, path)
            problems = _about(answer, place)
            undo.kept = not problems
        return checked(problems, done, f"scenes/{path.name} was not changed.",
                       {"scene": f"scenes/{path.name}", **data},
                       [] if problems else _still_needed(answer))

    def op_script_add(self, p: dict) -> Envelope:
        project = self._game()
        text = p.get("code") or (Path(p["code_file"]).read_text(encoding="utf-8")
                                 if p.get("code_file") else None)
        if not text:
            raise BadInput("Pass --code or --code-file.")
        if (p.get("language") or "rust").lower() not in ("rust", "rs"):
            raise BadInput("Scripts of this engine are written in Rust.")
        raw = (p.get("path") or p.get("name") or "").replace("\\", "/")
        name = raw.removeprefix("src/scripts/").removesuffix(".rs").replace("-", "_")
        if not RUST_NAME_RE.match(name):
            raise BadInput(f"--name {name!r}: use lowercase letters, digits and _; scripts are "
                           "files of src/scripts/.")
        target, listing = project / "src" / "scripts" / f"{name}.rs", project / "src" / "scripts.rs"
        if p.get("dry_run"):
            return ok(f"Would write src/scripts/{name}.rs and compile the game.")
        cargo("compile a script")
        target.parent.mkdir(parents=True, exist_ok=True)
        with restoring(target, listing) as undo:
            target.write_text(text, encoding="utf-8")
            listing.write_text(code.with_script(self._scripts_file(project), name, text),
                               encoding="utf-8")
            compiled = compile_game(project, "clippy")
            undo.kept = not compiled.problems
        runs = bool(code.STEP_RE.search(text))
        warnings = compiled.warnings
        if p.get("scene"):
            warnings = [*warnings, "scripts run in every scene: choose what they move by its id "
                                   "or its tags"]
        return checked(compiled.problems, f"src/scripts/{name}.rs compiles and "
                       + ("runs in each tick." if runs else "helps the other scripts."),
                       f"src/scripts/{name}.rs does not compile; nothing was changed.",
                       {"script": f"src/scripts/{name}.rs", "compiles": not compiled.problems,
                        "runs_each_tick": runs, "log": compiled.log}, warnings)

    def op_input_map(self, p: dict) -> Envelope:
        project = self._game()
        wanted = p.get("actions")
        if not isinstance(wanted, dict) or not wanted:
            raise BadInput('--actions must be JSON like {"jump": ["space", "joy:a"], '
                           '"steer": {"axis": ["gamepad:leftx"]}}.')
        path, source = project / "bindings.json", project / "src" / "controls.rs"
        merged = code.merge_controls({"format": 1, **self._bindings(project)}, wanted)
        rust = code.controls_source(merged)
        data = {"actions": merged["actions"], "axes": merged["axes"]}
        if p.get("dry_run"):
            return ok("Would write bindings.json and src/controls.rs.", data)
        cargo("compile the controls")
        with restoring(path, source) as undo:
            write_json(path, merged)
            source.write_text(rust, encoding="utf-8")
            compiled = compile_game(project)
            problems = compiled.problems
            if not problems:
                answer = self._check(compiled.program, self._any_scene(project), "--bindings",
                                     path.name)
                problems = _about(answer, "actions", "axes", "touch")
            undo.kept = not problems
        return checked(problems, f"{len(merged['actions'])} actions and {len(merged['axes'])} axes "
                       "in bindings.json; read them with input.is_held(Action::Name) and "
                       "input.axis(Axis::Name).", "The controls were not changed.",
                       {**data, "log": compiled.log})

    # ------------------------------------------------------------------ results

    def op_logs(self, p: dict) -> Envelope:
        from forjia.engines.godot.runtime import _since

        project = self.require_project()
        since = _since(p.get("since"))
        files = [f for f in (project / ".forjia" / "logs").glob("forjia-*.log")
                 if f.stat().st_mtime >= since]
        if not files:
            return ok("No ForjIA Engine logs found for that period.", {"files": []},
                      next="forjia engine run --seconds 5")
        latest = max(files, key=lambda f: f.stat().st_mtime)
        issues = log_issues(latest.read_text(encoding="utf-8", errors="replace"))
        return ok(f"{len(issues['errors'])} errors and {len(issues['warnings'])} warnings in "
                  f"{latest.name}.", {"log": str(latest), **issues})

    def op_build(self, p: dict) -> Envelope:
        return packaging.build(self._game(), p, self._check)

    # ------------------------------------------------------------------ helpers

    def _game(self) -> Path:
        project = self.require_project()
        read_manifest(project)
        return project

    def _check(self, program: Path, scene: Path, *more: str) -> Answer:
        project = self.require_project()
        return ask(project, program, ["check", f"scenes/{scene.name}", *more])

    def _any_scene(self, project: Path) -> Path:
        found = sorted((project / "scenes").glob("*.json"),
                       key=lambda path: (path.stem != "main", path.stem))
        if not found:
            raise BadInput("The game has no scene; run scene.create first.")
        return found[0]

    @staticmethod
    def _bindings(project: Path) -> dict:
        path = project / "bindings.json"
        return read_json(path) if path.is_file() else {}

    @staticmethod
    def _scripts_file(project: Path) -> str:
        path = project / "src" / "scripts.rs"
        if not path.is_file():
            raise BadInput(f"{project} has no src/scripts.rs: it was not made by forjia engine "
                           "project.create, so edit its code directly.")
        return path.read_text(encoding="utf-8")


class _temporary:
    """A JSON file with a new name in the folder, removed at the end."""

    def __init__(self, folder: Path, data: dict):
        self.folder, self.data = folder, data

    def __enter__(self) -> Path:
        with tempfile.NamedTemporaryFile(dir=self.folder, prefix=".forjia-", suffix=".json",
                                         delete=False) as file:
            self.path = Path(file.name)
        write_json(self.path, self.data)
        return self.path

    def __exit__(self, *_: object) -> None:
        self.path.unlink(missing_ok=True)


def _said(diagnostic: dict) -> str:
    return f"{diagnostic.get('path')}: {diagnostic.get('message')}. {diagnostic.get('fix')}"


def _about(answer: Answer, *places: str) -> list[str]:
    """The mistakes in some places. An answer without places is about the whole file."""
    if not answer.ok and not answer.diagnostics:
        return answer.problems()
    inside = tuple(f"{place}{sign}" for place in places for sign in ".[")
    return [_said(d) for d in answer.diagnostics
            if d.get("path") in places or str(d.get("path")).startswith(inside)]


def _still_needed(answer: Answer) -> list[str]:
    """What the scene lacks for this game, such as its player; it is written anyway."""
    return [*(f"the scene is not ready: {problem}" for problem in answer.problems()),
            *answer.warnings]


def _png_size(path: Path) -> tuple[int, int]:
    head = path.read_bytes()[:24]
    if len(head) < 24 or not head.startswith(b"\x89PNG\r\n\x1a\n"):
        raise BadInput(f"{path.name} is not a PNG file.")
    return int.from_bytes(head[16:20]), int.from_bytes(head[20:24])


def _convert_sound(source: Path, target: Path) -> list[str]:
    """The engine plays FLAC at 48 kHz, mono or stereo, and nothing else."""
    ffmpeg = require("ffmpeg", f"convert {source.name} to FLAC at 48 kHz")
    result = run([ffmpeg, "-v", "error", "-y", "-i", str(source), "-vn", "-ar", "48000",
                  str(target)], timeout=600)
    return [] if result.ok else [result.stderr.strip()[-400:] or "ffmpeg failed"]
