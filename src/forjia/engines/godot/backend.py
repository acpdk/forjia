"""Godot 4 backend: the contract through Godot's command line and its text file formats."""

from __future__ import annotations

import re
import shutil
from pathlib import Path

from forjia.engines.base import EngineBackend
from forjia.engines.godot import cfg, inputs, scenes
from forjia.engines.godot.common import (
    GD_DIR,
    PROJECT_FILE,
    from_res,
    import_project,
    parse_result,
    run_godot,
    to_res,
)
from forjia.engines.godot.runtime import GodotRuntime
from forjia.envelope import BadInput, Envelope, checked, ok
from forjia.setup.repo_files import compose, templates

DEFAULT_VERSION = "4.8"
CHECK_TIMEOUT_S = 120
ASSET_FOLDERS = {".glb": "models", ".gltf": "models", ".fbx": "models", ".blend": "models",
                 ".obj": "models", ".png": "textures", ".jpg": "textures", ".svg": "textures",
                 ".wav": "audio", ".ogg": "audio", ".mp3": "audio"}
VERSION_RE = re.compile(r"(\d+\.\d+)")


class GodotBackend(GodotRuntime, EngineBackend):
    name = "godot"
    tool = "godot"
    install_hint = "https://godotengine.org/download (or `forjia setup plan` for a package command)"

    def _config(self) -> tuple[Path, cfg.ConfigText]:
        project = self.require_project()
        path = project / PROJECT_FILE
        if not path.is_file():
            raise BadInput(f"{project} has no {PROJECT_FILE}.")
        return project, cfg.load(path)

    def op_project_create(self, p: dict) -> Envelope:
        target = Path(p.get("path") or self.project or p.get("name") or "game")
        if (target / PROJECT_FILE).exists():
            raise BadInput(f"{target} already holds a Godot project.")
        kind = p.get("template") or "3d"
        match = VERSION_RE.search(str(p.get("version") or ""))
        version = match.group(1) if match else DEFAULT_VERSION
        name = p.get("name") or target.name
        if p.get("dry_run"):
            return ok(f"Would create Godot {version} project '{name}' in {target}.")
        target.mkdir(parents=True, exist_ok=True)
        config = cfg.ConfigText(preamble=["config_version=5"])
        config.set("application", "config/name", cfg.quote(name))
        config.set("application", "run/main_scene", cfg.quote("res://main.tscn"))
        config.set("application", "config/features", f'PackedStringArray("{version}")')
        cfg.save(target / PROJECT_FILE, config)
        kept = []
        for file, text in (("main.tscn", scenes.new_scene("Main", kind)),
                           (".gitignore", compose(templates("gitignore", "godot")))):
            if (target / file).exists():
                kept.append(file)
            else:
                (target / file).write_text(text, encoding="utf-8")
        self.project = target
        verify = self._verify_opens(target)
        return checked(verify["errors"], f"Created Godot project '{name}' in {target}.",
                       "Project created but Godot reported errors when opening it.",
                       {"project": str(target), "main_scene": "res://main.tscn", **verify},
                       [f"Kept the existing {f}; it was not overwritten." for f in kept],
                       next="forjia engine run --seconds 2")

    def _verify_opens(self, project: Path) -> dict:
        from forjia.env.tools import locate

        binary = locate("godot")
        if not binary:
            return {"errors": [], "verified": False}
        _, issues, log = import_project(binary, project)
        return {"errors": issues["errors"], "verified": True, "log": log}

    def op_project_info(self, p: dict) -> Envelope:
        project, config = self._config()
        features = config.get("application", "config/features") or ""
        version = VERSION_RE.search(features)
        scenes_found = sorted(to_res(project, s) for s in project.rglob("*.tscn")
                              if ".godot" not in s.parts and ".forjia" not in s.parts)
        data = {
            "engine": "godot", "project": str(project),
            "name": cfg.unquote(config.get("application", "config/name")),
            "version": version.group(1) if version else None,
            "main_scene": cfg.unquote(config.get("application", "run/main_scene")),
            "scenes": scenes_found,
            "autoloads": [k for k, _ in config.section("autoload") or []],
            "input_actions": [k for k, _ in config.section("input") or []],
            "renderer": cfg.unquote(config.get("rendering", "renderer/rendering_method")),
            "csharp": any(project.glob("*.csproj")),
        }
        return ok(f"Godot project '{data['name']}' with {len(scenes_found)} scenes.", data)

    def op_asset_import(self, p: dict) -> Envelope:
        project = self.require_project()
        source = Path(p.get("file") or "")
        if not source.is_file():
            raise BadInput(f"--file not found: {source}")
        folder = ASSET_FOLDERS.get(source.suffix.lower(), "assets")
        dest = from_res(project, p["dest"]) if p.get("dest") else project / "assets" / folder
        target = dest / source.name if not dest.suffix else dest
        if p.get("dry_run"):
            return ok(f"Would copy {source.name} to {to_res(project, target)} and import.")
        target.parent.mkdir(parents=True, exist_ok=True)
        if source.resolve() != target.resolve():
            shutil.copy2(source, target)
        binary = self.require_binary("import assets")
        _, issues, log = import_project(binary, project)
        res = to_res(project, target)
        imported = target.with_name(target.name + ".import").exists()
        problems = [e for e in issues["errors"]] + ([] if imported else
                                                    [f"no .import file was written for {res}"])
        return checked(problems, f"Imported {source.name} as {res}.",
                       f"Import of {source.name} reported {len(problems)} problem(s).",
                       {"asset": res, "log": log}, issues["warnings"],
                       next=f"forjia engine scene.add --scene res://main.tscn --asset {res}")

    def op_scene_create(self, p: dict) -> Envelope:
        project = self.require_project()
        name = p.get("name") or "level"
        target = project / "scenes" / f"{name}.tscn"
        if target.exists():
            raise BadInput(f"{to_res(project, target)} already exists.")
        root = "".join(part.capitalize() for part in re.split(r"[-_ ]", name)) or "Root"
        text = scenes.new_scene(root, p.get("kind") or "3d")
        if not p.get("dry_run"):
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_text(text, encoding="utf-8")
        verb = "Would create" if p.get("dry_run") else "Created"
        return ok(f"{verb} scene {to_res(project, target)}.", {"scene": to_res(project, target)},
                  next=f"forjia engine scene.add --scene {to_res(project, target)} --primitive box")

    def op_scene_add(self, p: dict) -> Envelope:
        project = self.require_project()
        scene_path = from_res(project, p.get("scene") or "res://main.tscn")
        text = scenes.add_to_scene(scene_path, p.get("asset"), p.get("primitive"), p.get("name"),
                                   p.get("parent") or ".", p.get("position") or [0, 0, 0])
        if not p.get("dry_run"):
            scene_path.write_text(text, encoding="utf-8")
        node = text.split("[node name=\"")[-1].split("\"")[0]
        verb = "Would add" if p.get("dry_run") else "Added"
        return ok(f"{verb} {node} to {to_res(project, scene_path)}.",
                  {"scene": to_res(project, scene_path), "node": node},
                  next="forjia engine run --seconds 2")

    def op_script_add(self, p: dict) -> Envelope:
        project = self.require_project()
        code = p.get("code") or (Path(p["code_file"]).read_text(encoding="utf-8")
                                 if p.get("code_file") else None)
        if not code:
            raise BadInput("Pass --code or --code-file.")
        target = from_res(project, p.get("path") or f"res://scripts/{p.get('name', 'main')}.gd")
        if p.get("dry_run"):
            return ok(f"Would write {to_res(project, target)}.")
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(code.rstrip("\n") + "\n", encoding="utf-8")
        res = to_res(project, target)
        if p.get("scene"):
            scene_path = from_res(project, p["scene"])
            scene_path.write_text(scenes.attach_script(scene_path, res), encoding="utf-8")
        return self._check_script(project, res)

    def _check_script(self, project: Path, res: str) -> Envelope:
        binary = self.require_binary("check that the script compiles")
        args = ["--headless", "-s", str(GD_DIR / "check_script.gd"), "--", res]
        result, issues, log = run_godot(binary, project, args, CHECK_TIMEOUT_S, "check-script")
        payload = parse_result(result.stdout) or {"ok": False}
        problems = [] if payload.get("ok") else issues["errors"] or [f"{res} does not compile"]
        return checked(problems, f"{res} compiles.", f"{res} does not compile.",
                       {"script": res, "log": log}, issues["warnings"])

    def op_input_map(self, p: dict) -> Envelope:
        project, config = self._config()
        actions = p.get("actions") or {}
        if not isinstance(actions, dict) or not actions:
            raise BadInput('--actions must be JSON like {"jump": ["space", "joy:a"]}.')
        for action, bindings in actions.items():
            keys = [bindings] if isinstance(bindings, str) else list(bindings)
            config.set("input", action, inputs.action_value(keys))
        if not p.get("dry_run"):
            cfg.save(project / PROJECT_FILE, config)
        return ok(f"Mapped {len(actions)} input action(s).",
                  {"input_map": str(project / PROJECT_FILE), "actions": sorted(actions)})
