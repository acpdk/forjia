"""three.js backend: a Vite project whose scenes are JSON data, driven by Bun and Playwright.

The project's runtime (template/src/forjia/runtime.js) builds each scene from
src/scenes/NAME.json, so scene.create, scene.add and input.map are plain file edits that the
scene test and a browser run can check. run and capture build the project with Vite and open it
in headless Chromium through the project's own Playwright (browser.mjs). They draw in software;
measure opens a window on the real graphics card.
"""

from __future__ import annotations

import json
import re
import shutil
import time
from pathlib import Path
from statistics import median

from forjia.engines.base import EngineBackend, log_issues
from forjia.engines.threejs import packaging
from forjia.env.browser import downloaded_chromium
from forjia.env.known_tools import BUN_HINT
from forjia.env.tools import require_bun
from forjia.envelope import BadInput, Envelope, ToolMissing, checked, failed, ok
from forjia.proc import run
from forjia.setup.repo_files import compose, templates

HERE = Path(__file__).resolve().parent
TEMPLATE = HERE / "template"
RUNNER = HERE / "browser.mjs"
RESULT_PREFIX = "FORJIA_RESULT "
# Versions for new projects (npm registry, 2026-12-18); existing projects keep package.json.
THREE_VERSION = "0.187.0"
DEV_PACKAGES = {"vite": "^8.4.4", "vitest": "^5.1.2", "playwright": "^1.66.1"}
INSTALL_TIMEOUT_S = 900
BUILD_TIMEOUT_S = 600
RUN_GRACE_S = 90
MAX_MEASURE_S = 60  # the measured card also draws the person's desktop
GPU_SHARE = 0.9  # a card that answers for fewer frames than this gets a warning
FPS_MARGIN = 0.97  # a screen of 60 Hz gives 59.9
TEST_TIMEOUT_S = 900
VITE = ("node_modules", "vite", "bin", "vite.js")
VITEST = ("node_modules", "vitest", "vitest.mjs")
ASSET_FOLDERS = {".glb": "models", ".gltf": "models", ".png": "textures", ".jpg": "textures",
                 ".jpeg": "textures", ".webp": "textures", ".ktx2": "textures", ".ogg": "audio",
                 ".mp3": "audio", ".wav": "audio"}
# Folders of a project that a build must never empty.
SOURCE_FOLDERS = {"src", "public", "tests", "docs", "tools", "art-source", "node_modules",
                  ".forjia", ".git", ".github"}
PRIMITIVES = ("box", "sphere", "capsule", "cylinder", "plane", "camera", "light", "group")
NAME_RE = re.compile(r"^[A-Za-z0-9][A-Za-z0-9_-]*$")
# A scene or script name may hold folders: `test/greybox`.
NAMED_FILE_RE = re.compile(r"^[A-Za-z0-9][A-Za-z0-9_-]*(/[A-Za-z0-9][A-Za-z0-9_-]*)*$")
# input.map bindings: friendly names to the canonical ids the runtime reads.
KEY_ALIASES = {"space": "Space", "enter": "Enter", "escape": "Escape", "esc": "Escape",
               "tab": "Tab", "backspace": "Backspace", "shift": "ShiftLeft",
               "ctrl": "ControlLeft", "alt": "AltLeft", "left": "ArrowLeft",
               "right": "ArrowRight", "up": "ArrowUp", "down": "ArrowDown"}
MOUSE = {"left": 0, "middle": 1, "right": 2}
PAD = {"a": 0, "b": 1, "x": 2, "y": 3, "lb": 4, "rb": 5, "lt": 6, "rt": 7, "select": 8,
       "start": 9, "ls": 10, "rs": 11, "up": 12, "down": 13, "left": 14, "right": 15}
# A stick pushed one way reads as a button: axes 0 and 1 are the left stick, 2 and 3 the right.
STICKS = {f"{stick}-{way}": f"axis{first + axis}{sign}"
          for stick, first in (("ls", 0), ("rs", 2))
          for way, axis, sign in (("left", 0, "-"), ("right", 0, "+"), ("up", 1, "-"),
                                  ("down", 1, "+"))}
CODE_RE = re.compile(r"^(Key[A-Z]|Digit[0-9]|Arrow(Left|Right|Up|Down)|F\d{1,2}|Numpad\w+|"
                     r"(Shift|Control|Alt|Meta)(Left|Right)|Space|Enter|Escape|Tab|Backspace)$")


BUN_THEN = ", then `bun install` in the project"


class ThreejsBackend(EngineBackend):
    name = "threejs"
    tool = "bun"
    install_hint = BUN_HINT + BUN_THEN

    # ------------------------------------------------------------------ project

    def op_project_create(self, p: dict) -> Envelope:
        target = Path(p.get("path") or self.project or p.get("name") or "game").resolve()
        three = _three_version(p.get("version"))
        if (target / "package.json").exists():
            raise BadInput(f"{target} already has a package.json; use project.info.")
        if p.get("dry_run"):
            return ok(f"Would create a three.js {three} project (Vite) in {target} and run "
                      "bun install.", {"project": str(target), "three": three})
        bun = self._bun("create a three.js project")
        write_template(target, p.get("name") or target.name, three, p.get("template") or "3d")
        self.project = target
        result = run([bun, "install"], timeout=INSTALL_TIMEOUT_S, cwd=target)
        log = self._log("install", result.output)
        if not result.ok:
            return failed("bun install failed; the files are written, rerun it in the project.",
                          {"project": str(target), "log": log}, next=f"cd {target} && bun install")
        built = self._vite_build(target / ".forjia" / "preview", "create")
        built.summary = (f"Created a three.js {three} project in {target}." if built.ok
                         else "The new project does not build: " + built.summary)
        built.data.update(project=str(target), three=three, install_log=log)
        return built

    def op_project_info(self, p: dict) -> Envelope:
        project = self._require_package()
        package = _read_json(project / "package.json")
        installed = project / "node_modules" / "three" / "package.json"
        version = _read_json(installed).get("version") if installed.is_file() else None
        scenes = sorted(_file_name(project, f, "scenes") for f in _scene_files(project))
        scripts = sorted(_file_name(project, f, "scripts") for f in
                         (project / "src" / "scripts").rglob("*.js"))
        input_map = project / "src" / "input-map.json"
        data = {"engine": "threejs", "project": str(project), "name": package.get("name"),
                "version": version, "three_range": (package.get("dependencies") or {}).get("three"),
                "installed": installed.is_file(), "scenes": scenes, "scripts": scripts,
                "actions": sorted(_read_json(input_map)) if input_map.is_file() else [],
                "runtime": (project / "src" / "forjia" / "runtime.js").is_file()}
        state = f"three {version}" if version else "packages not installed (bun install)"
        return ok(f"three.js project with {len(scenes)} scenes, {state}.", data)

    # ------------------------------------------------------------------ content

    def op_asset_import(self, p: dict) -> Envelope:
        project = self._require_runtime()
        source = Path(p.get("file") or "")
        if not source.is_file():
            raise BadInput(f"--file not found: {source}")
        suffix = source.suffix.lower()
        if suffix not in ASSET_FOLDERS:
            raise BadInput(f"three.js projects take {sorted(ASSET_FOLDERS)}; convert "
                           f"{source.name} first (FBX and OBJ: export glTF from Blender).")
        dest = _inside(project, p.get("dest") or f"src/assets/{ASSET_FOLDERS[suffix]}")
        if not _game_folder(project, dest):
            raise BadInput("--dest must be inside src/ (src/assets, or the feature's own folder) "
                           "so the runtime can find it.")
        extra = _gltf_resources(source) if suffix == ".gltf" else []
        problems = _check_asset(source)
        if problems:
            return checked(problems, "", f"{source.name} is not a valid asset.",
                           {"file": str(source)})
        target = dest / source.name
        rel = target.relative_to(project).as_posix()
        if p.get("dry_run"):
            return ok(f"Would copy {source.name} to {rel}.", {"asset": rel})
        dest.mkdir(parents=True, exist_ok=True)
        shutil.copy2(source, target)
        for resource in extra:
            out = dest / resource.relative_to(source.parent)
            out.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(resource, out)
        return ok(f"Imported {rel}; reference it as \"{rel}\" in scenes and assetUrl().",
                  {"asset": rel, "copied": [rel, *(str(r.name) for r in extra)]})

    def op_scene_create(self, p: dict) -> Envelope:
        project = self._require_runtime()
        path = _named_file(project, p.get("name") or "main", "scenes", ".json", "--name")
        name, rel = _file_name(project, path, "scenes"), path.relative_to(project).as_posix()
        if path.exists():
            raise BadInput(f"{rel} already exists.")
        kind = p.get("kind") or "3d"
        if kind not in ("3d", "2d", "ui"):
            raise BadInput("--kind must be 3d, 2d or ui.")
        if p.get("dry_run"):
            return ok(f"Would write {rel}.")
        write_json(path, new_scene(name, kind))
        return ok(f"Created {rel}; open it with ?scene={name}.", {"scene": rel, "name": name})

    def op_scene_add(self, p: dict) -> Envelope:
        project = self._require_runtime()
        path = self._scene_path(project, p.get("scene"))
        scene = _read_json(path)
        nodes = scene.setdefault("nodes", [])
        node = self._new_node(project, p, {n["name"] for n in nodes})
        if node.get("parent") and node["parent"] not in {n["name"] for n in nodes}:
            raise BadInput(f"--parent {node['parent']} is not a node of {path.name}.")
        if p.get("dry_run"):
            return ok(f"Would add {node['name']} to {path.name}.", {"node": node})
        nodes.append(node)
        write_json(path, scene)
        return ok(f"Added {node['name']} ({node['type']}) to {path.name}.",
                  {"scene": path.relative_to(project).as_posix(), "node": node})

    def op_script_add(self, p: dict) -> Envelope:
        project = self._require_runtime()
        code = p.get("code") or (Path(p["code_file"]).read_text(encoding="utf-8")
                                 if p.get("code_file") else None)
        if not code:
            raise BadInput("Pass --code or --code-file.")
        target = _named_file(project, p.get("path") or p.get("name") or "", "scripts", ".js",
                             "--name")
        name = _file_name(project, target, "scripts")
        rel = target.relative_to(project).as_posix()
        scene_path = self._scene_path(project, p["scene"]) if p.get("scene") else None
        if p.get("dry_run"):
            return ok(f"Would write {rel} and check its syntax.")
        bun = self._bun("check a script")
        previous = target.read_text(encoding="utf-8") if target.is_file() else None
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(code, encoding="utf-8")
        result = run([bun, "build", "--no-bundle", "--loader", ".js:js", str(target)],
                     timeout=60, cwd=project)
        problems = _error_lines(result.output) if not result.ok else []
        if "export default" not in code:
            problems.append("the module has no `export default function (node, game)`")
        if problems:
            # A script that does not parse breaks every build, so keep the last good one.
            if previous is None:
                target.unlink()
            else:
                target.write_text(previous, encoding="utf-8")
        attached = None
        if scene_path and not problems:
            attached = _attach(scene_path, name, p.get("parent"))
        return checked(problems, f"{rel} parses"
                       + (f" and runs on {attached}." if attached else "."),
                       f"{rel} has errors; the file was not changed.",
                       {"script": rel, "compiles": not problems,
                        "attached_to": attached})

    def op_input_map(self, p: dict) -> Envelope:
        project = self._require_runtime()
        actions = p.get("actions")
        if not isinstance(actions, dict) or not actions:
            raise BadInput('--actions must be JSON like {"jump": ["space", "joy:a"]}.')
        path = project / "src" / "input-map.json"
        current = _read_json(path) if path.is_file() else {}
        for action, bindings in actions.items():
            if not NAME_RE.match(action) or not isinstance(bindings, list):
                raise BadInput(f"Action {action!r} needs a name and a list of bindings.")
            current[action] = [canonical_binding(b) for b in bindings]
        if p.get("dry_run"):
            return ok("Would write src/input-map.json.", {"actions": current})
        write_json(path, current)
        return ok(f"{len(current)} actions in src/input-map.json; read them with "
                  "game.input.isDown('ACTION').", {"actions": current})

    # ------------------------------------------------------------------ running

    def op_run(self, p: dict) -> Envelope:
        seconds = float(p.get("seconds") or 5)
        return self._browser("run", p, ["--seconds", f"{seconds:g}"], seconds,
                             f"Ran {p.get('scene') or 'main'} for {seconds:g} s without errors.")

    def op_capture(self, p: dict) -> Envelope:
        project = self._require_runtime()
        from forjia.engines.godot.runtime import blank_check

        width, height = _resolution(p.get("resolution") or "1280x720")
        out = Path(p.get("out") or project / ".forjia" / "captures" / "capture.png").resolve()
        out.parent.mkdir(parents=True, exist_ok=True)
        if out.exists():
            out.unlink()
        envelope = self._browser("capture", p, ["--out", str(out), "--width", str(width),
                                                "--height", str(height)], 0,
                                 f"Captured {p.get('scene') or 'main'} to {out.name}.")
        blank, unchecked = blank_check(out) if out.exists() else (None, [])
        envelope.warnings += unchecked
        envelope.data.update(png=str(out), blank=blank)
        if envelope.ok and (blank or not out.exists()):
            envelope.ok = False
            envelope.summary = "Capture failed."
            envelope.data["problems"].append(
                "no PNG was written" if not out.exists() else
                "the capture is a single flat colour (camera or lighting missing?)")
        return envelope

    def op_measure(self, p: dict) -> Envelope:
        """Frame times on the real graphics card, with vsync and the game's frame limit on."""
        self._require_runtime()
        seconds, target = float(p.get("seconds") or 8), float(p.get("target") or 60)
        if not 1 <= seconds <= MAX_MEASURE_S:
            raise BadInput(f"--seconds must be from 1 to {MAX_MEASURE_S}.")
        if not 1 <= target <= 1000:
            raise BadInput("--target must be from 1 to 1000 frames a second.")
        width, height = _resolution(p.get("resolution") or "1920x1080")
        extra = ["--seconds", f"{seconds:g}", "--width", str(width), "--height", str(height),
                 *(["--webgl", "1"] if p.get("webgl") else [])]
        if p.get("out"):
            out = Path(p["out"]).resolve()
            out.parent.mkdir(parents=True, exist_ok=True)
            extra += ["--out", str(out)]
        envelope, payload = self._drive("measure", p, extra, seconds)
        if not payload:
            return envelope
        frames = payload.get("frame_ms") or []
        found = {"resolution": f"{width}x{height}", "gpu": payload.get("gpu"),
                 "png": payload.get("png"), **_frame_report(payload)}
        if p.get("frames") and frames:
            csv = Path(p["frames"]).resolve()
            csv.parent.mkdir(parents=True, exist_ok=True)
            csv.write_text("frame_ms\n" + "".join(f"{ms:.3f}\n" for ms in frames),
                           encoding="utf-8")
            found["frames_csv"] = str(csv)
        problems = envelope.data["problems"]
        if not frames and not problems:
            problems.append("no frame was drawn while measuring")
        elif frames and found["fps"] < target * FPS_MARGIN:
            problems.append(f"{found['fps']} frames a second is under the target of {target:g}"
                            + (" (the runtime draws at most 60 unless startGame gets maxFps)"
                               if target > 60 else ""))
        warnings = envelope.warnings
        if frames and found["gpu_ms"] is None:
            warnings.append("The browser gave no graphics card times; only frame and CPU times "
                            "were measured.")
        elif frames and found["gpu_frames"] < len(frames) * GPU_SHARE:
            warnings.append(f"The graphics card answered for {found['gpu_frames']} of "
                            f"{len(frames)} frames: compare gpu_ms with care.")
        return checked(problems, f"{found.get('fps')} frames a second on {found['gpu']}.",
                       f"The measure reported {len(problems)} problem(s).",
                       {**envelope.data, **found}, warnings)

    def op_logs(self, p: dict) -> Envelope:
        from forjia.engines.godot.runtime import _since

        project = self._require_package()
        since = _since(p.get("since"))
        files = [f for f in (project / ".forjia" / "logs").glob("threejs-*.log")
                 if f.stat().st_mtime >= since]
        if not files:
            return ok("No three.js logs found for that period.", {"files": []},
                      next="forjia engine run --seconds 5")
        latest = max(files, key=lambda f: f.stat().st_mtime)
        issues = log_issues(latest.read_text(encoding="utf-8", errors="replace"))
        return ok(f"{len(issues['errors'])} errors and {len(issues['warnings'])} warnings in "
                  f"{latest.name}.", {"log": str(latest), **issues})

    def op_test(self, p: dict) -> Envelope:
        project = self._require_installed(VITEST, "vitest")
        report = project / ".forjia" / "vitest.json"
        report.parent.mkdir(parents=True, exist_ok=True)
        if report.exists():
            report.unlink()
        args = [self._bun(), str(project.joinpath(*VITEST)), "run", "--reporter=json",
                f"--outputFile={report}", "--exclude", ".forjia/**",
                *([p["suite"]] if p.get("suite") else [])]
        result = run(args, timeout=TEST_TIMEOUT_S, cwd=project)
        log = self._log("test", result.output)
        summary = _read_json(report) if report.is_file() else {}
        counts = {"total": summary.get("numTotalTests", 0),
                  "passed": summary.get("numPassedTests", 0),
                  "failed": summary.get("numFailedTests", 0)}
        data = {"runner": "vitest", **counts, "exit_code": result.returncode, "log": log}
        if result.ok and counts["failed"] == 0 and counts["total"] > 0:
            return ok(f"vitest: {counts['passed']} tests passed.", data)
        reason = "no tests found" if not counts["total"] else f"exit {result.returncode}"
        return failed(f"vitest: tests failed ({reason}).", data,
                      log_issues(result.output)["errors"][:10])

    def op_build(self, p: dict) -> Envelope:
        platform = p.get("platform") or "web"
        if platform not in packaging.PLATFORMS:
            raise BadInput(f"three.js has no build for {platform!r}; use one of "
                           f"{', '.join(packaging.PLATFORMS)}. Consoles need another engine.")
        if platform != "web":
            return self._package(platform, p)
        project = self._require_package()
        out = self._build_folder(project, p.get("out"))
        if p.get("dry_run"):
            return ok(f"Would build the web game into {out}.")
        release = _is_release(p)
        envelope = self._vite_build(out, "build", release=release)
        if envelope.ok:
            envelope.warnings += _only_at_the_root(out)
            if release:
                envelope.warnings += _bot_left_in(out)
            size = sum(f.stat().st_size for f in out.rglob("*") if f.is_file())
            envelope.data.update(artifact=str(out / "index.html"), bytes=size)
            envelope.summary = f"Built {out.name}/ ({size / 1024**2:.1f} MB); upload the folder."
        return envelope

    @staticmethod
    def _build_folder(project: Path, wanted: str | None) -> Path:
        """The folder to build into. Vite empties it first, so a folder that holds anything
        other than an earlier build is refused."""
        out = Path(wanted or "dist")
        out = (out if out.is_absolute() else project / out).resolve()
        root = project.resolve()
        inside = out.relative_to(root).parts if out.is_relative_to(root) else None
        if root.is_relative_to(out) or (inside and inside[0] in SOURCE_FOLDERS):
            raise BadInput(f"The build empties its output folder first, and {out} holds the "
                           "project's own files. Leave --out out (dist/) or name a new folder.")
        if out.exists() and not out.is_dir():
            raise BadInput(f"{out} is a file; --out needs a folder.")
        default = inside == ("dist",)
        if out.is_dir() and not default and any(out.iterdir()) \
                and not ((out / "index.html").is_file() and (out / "assets").is_dir()):
            raise BadInput(f"The build empties its output folder first, and {out} holds files "
                           "that are not an earlier build. Name a new or empty folder.")
        return out

    def _package(self, platform: str, p: dict) -> Envelope:
        project = self._require_package()
        if p.get("dry_run"):
            return ok(f"Would build the web game and wrap it for {platform} with "
                      f"{packaging.wrapper(platform)}.", {"platform": platform})
        bun = self._bun(f"build for {platform}")
        built = self._vite_build(project / "dist", "build", release=_is_release(p))
        if not built.ok:
            return built
        left = _only_at_the_root(project / "dist")
        left += _bot_left_in(project / "dist") if _is_release(p) else []
        packaged = packaging.package(project, platform, bun, self._log)
        packaged.warnings += left
        return packaged

    # ------------------------------------------------------------------ helpers

    def _require_package(self) -> Path:
        project = self.require_project()
        if not (project / "package.json").is_file():
            raise BadInput(f"{project} has no package.json; run project.create first.")
        return project

    def _require_runtime(self) -> Path:
        project = self._require_package()
        if not (project / "src" / "forjia" / "runtime.js").is_file():
            raise BadInput(f"{project} has no src/forjia/runtime.js: it was not made by "
                           "forjia engine project.create, so edit its code directly.")
        return project

    def _require_installed(self, parts: tuple[str, ...], package: str) -> Path:
        """A build and the tests need the project's tool, never the template's runtime."""
        project = self._require_package()
        if not project.joinpath(*parts).is_file():
            listed = _read_json(project / "package.json")
            if package not in {**(listed.get("dependencies") or {}),
                               **(listed.get("devDependencies") or {})}:
                raise BadInput(f"{project} does not use {package} (package.json), and this needs "
                               f"it. Add it with `bun add -d {package}`, or run the project's "
                               "own command.")
            raise ToolMissing(package, "Run `bun install` in the project.", f"use {package}")
        return project

    def _log(self, label: str, text: str) -> str:
        """Logs live in the game project, so `logs` finds them whatever the current folder."""
        folder = self.require_project() / ".forjia" / "logs"
        folder.mkdir(parents=True, exist_ok=True)
        path = folder / f"threejs-{label}-{time.strftime('%Y%m%d-%H%M%S')}.log"
        path.write_text(text, encoding="utf-8", errors="replace")
        return str(path)

    def _bun(self, purpose: str = "run the project's tools") -> str:
        return require_bun(purpose, BUN_THEN)

    def _scene_path(self, project: Path, scene: str | None) -> Path:
        path = _named_file(project, scene or "main", "scenes", ".json", "--scene")
        if not path.is_file():
            raise BadInput(f"{path.relative_to(project).as_posix()} does not exist; run "
                           "scene.create.")
        return path

    def _new_node(self, project: Path, p: dict, taken: set[str]) -> dict:
        if bool(p.get("asset")) == bool(p.get("primitive")):
            raise BadInput("Pass exactly one of --asset or --primitive.")
        if p.get("primitive"):
            kind = p["primitive"]
            if kind not in PRIMITIVES:
                raise BadInput(f"--primitive must be one of {list(PRIMITIVES)}.")
            node = {"type": kind}
        else:
            asset = _inside(project, p["asset"])
            if not asset.is_file():
                raise BadInput(f"{p['asset']} not found; run asset.import first.")
            rel = asset.relative_to(project).as_posix()
            if not _game_folder(project, asset):
                raise BadInput("--asset must be under src/ (use asset.import).")
            image = asset.suffix.lower() in (".png", ".jpg", ".jpeg", ".webp")
            node = {"type": "sprite" if image else "asset", "asset": rel}
        base = p.get("name") or (Path(p["asset"]).stem if p.get("asset") else p["primitive"])
        name = _checked_name(base, "--name")
        if name in taken:
            raise BadInput(f"A node named {name} already exists; pass another --name.")
        node = {"name": name, **node}
        if p.get("parent"):
            node["parent"] = p["parent"]
        if p.get("position"):
            if len(p["position"]) != 3:
                raise BadInput("--position needs x,y,z.")
            node["position"] = p["position"]
        return node

    def _vite_build(self, out: Path, label: str, sourcemap: bool = False,
                    release: bool = False) -> Envelope:
        project = self._require_installed(VITE, "vite")
        args = [self._bun(), str(project.joinpath(*VITE)), "build", "--outDir", str(out),
                "--emptyOutDir", "--logLevel", "warn", *(["--sourcemap"] if sourcemap else [])]
        result = run(args, timeout=BUILD_TIMEOUT_S, cwd=project,
                     env={"VITE_RELEASE": "1"} if release else None)
        log = self._log(label, result.output)
        problems = _error_lines(result.output) if not result.ok else []
        if not result.ok:
            problems.append(f"vite build exited with code {result.returncode}")
        if result.ok and not (out / "index.html").is_file():
            problems.append("vite wrote no index.html")
        return checked(problems, f"Vite built {out.name}.", "The Vite build failed.",
                       {"out": str(out), "log": log})

    def _browser(self, mode: str, p: dict, extra: list[str], seconds: float,
                 done: str) -> Envelope:
        envelope, _ = self._drive(mode, p, extra, seconds)
        if envelope.ok:
            envelope.summary = done
        return envelope

    def _drive(self, mode: str, p: dict, extra: list[str], seconds: float,
               ) -> tuple[Envelope, dict]:
        """Build the game and open it with browser.mjs: the envelope and the driver's own result,
        empty when the driver did not finish."""
        self._require_runtime()
        project = self._require_installed(VITE, "vite")
        preview = project / ".forjia" / "preview"
        scene = _file_name(project, self._scene_path(project, p["scene"]), "scenes") \
            if p.get("scene") else None
        built = self._vite_build(preview, "preview", sourcemap=True)
        if not built.ok:
            return built, {}
        other = downloaded_chromium()
        args = [self._bun(), str(RUNNER), "--project", str(project), "--dist", str(preview),
                "--mode", mode, *(["--scene", scene] if scene else []), *extra,
                *(["--chromium", other] if other else [])]
        started = time.time()
        result = run(args, timeout=seconds + RUN_GRACE_S, cwd=project)
        log = self._log(mode, result.output)
        payload = _parse_result(result.stdout)
        if payload.get("missing") == "playwright":
            raise ToolMissing("playwright", "Run `bun install` in the project (it is a dev "
                              "dependency).", f"{mode} the game in a browser")
        if payload.get("missing") == "chromium":
            raise ToolMissing("Chromium for Playwright", "Run `bun x playwright install chromium` "
                              "in the project, or set FORJIA_CHROMIUM to a Chrome binary.",
                              f"{mode} the game in a browser")
        problems = list(payload.get("problems") or [])
        if payload.get("message"):  # the browser did not open
            problems.append(payload["message"])
        if not payload:
            problems.append("timed out" if result.timed_out else
                            f"the browser driver exited with code {result.returncode}")
        issues = log_issues(result.output)
        data = {"scene": payload.get("scene"), "frames": payload.get("frames"),
                "state": payload.get("state"), "backend": payload.get("backend"),
                "seconds_wall": round(time.time() - started, 1),
                "log": log}
        return checked(problems, f"The {mode} finished.",
                       f"The {mode} reported {len(problems)} problem(s).", data,
                       issues["warnings"]), payload


# ---------------------------------------------------------------------- module helpers


def _frame_report(payload: dict) -> dict:
    """What the frame times of a measure come to, in milliseconds."""
    def middle(key: str) -> float | None:
        """The median: a card that slows down to save power for a moment does not move it."""
        values = payload.get(key) or []
        # A browser that gives no graphics card times answers 0 every time.
        return round(median(values), 2) if any(values) else None

    def high(values: list[float], share: int) -> float | None:
        ordered = sorted(values)
        return round(ordered[-(-len(ordered) * share // 100) - 1], 2) if any(values) else None

    frames, card = payload.get("frame_ms") or [], payload.get("gpu_ms") or []
    return {"fps": round(1000 * len(frames) / sum(frames), 1) if frames else None,
            "frame_ms": middle("frame_ms"), "frame_ms_p95": high(frames, 95),
            "frame_ms_p99": high(frames, 99), "cpu_ms": middle("cpu_ms"),
            "gpu_ms": middle("gpu_ms"), "gpu_ms_p95": high(card, 95),
            "gpu_frames": len(card) if any(card) else 0, "compute_ms": middle("compute_ms"),
            "draw_calls": payload.get("draw_calls"), "triangles": payload.get("triangles"),
            "frames_measured": len(frames)}


def write_template(target: Path, name: str, three: str, kind: str = "3d") -> None:
    """Write a new project: template files, package.json and the main scene.

    Files that already exist are kept, so a folder with the person's work is never overwritten.
    """
    for source in TEMPLATE.rglob("*"):
        out = target / source.relative_to(TEMPLATE)
        if source.is_dir() or out.exists():
            continue
        out.parent.mkdir(parents=True, exist_ok=True)
        text = source.read_text(encoding="utf-8")
        out.write_text(text.replace("{{TITLE}}", name), encoding="utf-8")
    package = {"name": _package_name(name), "private": True, "version": "0.1.0",
               "type": "module",
               "scripts": {"dev": "bun x --bun vite", "build": "bun x --bun vite build",
                           "preview": "bun x --bun vite preview", "test": "bun x --bun vitest run"},
               "dependencies": {"three": f"~{three}"}, "devDependencies": DEV_PACKAGES}
    write_json(target / "package.json", package)
    main_scene = target / "src" / "scenes" / "main.json"
    if not main_scene.exists():
        write_json(main_scene, new_scene("main", "2d" if kind == "2d" else "3d"))
    for folder in ("models", "textures", "audio"):
        (target / "src" / "assets" / folder).mkdir(parents=True, exist_ok=True)
        (target / "src" / "assets" / folder / ".gitkeep").touch(exist_ok=True)
    gitignore = target / ".gitignore"
    if not gitignore.exists():
        gitignore.write_text(compose(templates("gitignore", "threejs")), encoding="utf-8")
    (target / "src" / "scripts").mkdir(exist_ok=True)
    (target / "src" / "scripts" / ".gitkeep").touch(exist_ok=True)


def _is_release(p: dict) -> bool:
    return p.get("configuration") in ("release", "shipping")


def _only_at_the_root(out: Path) -> list[str]:
    """Stores such as itch.io serve a game from a folder, where `/assets/...` is not found."""
    page = (out / "index.html").read_text(encoding="utf-8", errors="replace")
    if not re.search(r"""(?:src|href)=["']/(?!/)""", page):
        return []
    return ["index.html asks for its files from the root of the site, so the game stays blank in "
            "any other folder. Set base: './' in the Vite configuration."]


def _bot_left_in(out: Path) -> list[str]:
    """A release build carries nothing of the bot (playthrough-bot, The bridge)."""
    held = sorted(f.name for f in out.rglob("*.js")
                  if "forjia_bot" in f.read_text(encoding="utf-8", errors="replace"))
    return [f"The release build still holds the bot's hooks ({', '.join(held)}): keep them in "
            "tools/bot/ and import them only when import.meta.env.VITE_RELEASE is not set."] \
        if held else []


def new_scene(name: str, kind: str) -> dict:
    """A scene that renders something visible: a camera, and lights in 3D."""
    if kind == "3d":
        nodes = [{"name": "camera", "type": "camera", "position": [0, 3, 8], "target": [0, 0, 0]},
                 {"name": "sky", "type": "light", "light": "ambient", "intensity": 1},
                 {"name": "sun", "type": "light", "position": [5, 10, 5], "intensity": 2.5},
                 {"name": "ground", "type": "plane", "scale": [20, 1, 20], "color": "#4a5a4a"}]
    else:
        nodes = [{"name": "camera", "type": "camera", "position": [0, 0, 10], "size": 10}]
    return {"name": name, "kind": kind, "background": "#1d2330", "nodes": nodes, "scripts": []}


def canonical_binding(binding: str) -> str:
    """`space`, `w`, `KeyW`, `mouse:left`, `joy:a` → the runtime's key:/mouse:/pad: ids."""
    if not isinstance(binding, str) or not binding:
        raise BadInput(f"Bad binding {binding!r}.")
    if binding.startswith(("key:", "mouse:", "pad:")) and _valid_canonical(binding):
        return binding
    low = binding.lower()
    if low.startswith("mouse:") and low[6:] in MOUSE:
        return f"mouse:{MOUSE[low[6:]]}"
    if low.startswith(("joy:", "pad:")) and low[4:] in PAD:
        return f"pad:{PAD[low[4:]]}"
    if low.startswith(("joy:", "pad:")) and low[4:] in STICKS:
        return f"pad:{STICKS[low[4:]]}"
    if low in KEY_ALIASES:
        return "key:" + KEY_ALIASES[low]
    if len(binding) == 1 and binding.isalpha():
        return "key:Key" + binding.upper()
    if len(binding) == 1 and binding.isdigit():
        return "key:Digit" + binding
    if CODE_RE.match(binding):
        return "key:" + binding
    raise BadInput(f"Unknown binding {binding!r}: use a key (space, w, KeyW, left), "
                   f"mouse:left|middle|right or joy:{'|'.join([*PAD, *STICKS])}.")


def _valid_canonical(binding: str) -> bool:
    kind, _, value = binding.partition(":")
    if kind == "key":
        return bool(CODE_RE.match(value))
    if kind == "pad" and value in STICKS.values():
        return True
    return value.isdigit()


def _error_lines(output: str) -> list[str]:
    """The message part of a Node or Vite error: lines before the stack trace, no blanks."""
    lines = []
    for line in output.splitlines():
        if line.strip().startswith("at "):
            break
        if line.strip(" │╭╰─┬┴╯\t"):
            lines.append(line.rstrip())
    return lines[:12]


def write_json(path: Path, data) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, indent=2) + "\n", encoding="utf-8")


def _read_json(path: Path) -> dict:
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError) as exc:
        raise BadInput(f"Cannot read {path.name}: {exc}") from exc


def _three_version(raw: str | None) -> str:
    if not raw:
        return THREE_VERSION
    match = re.fullmatch(r"(?:r|0\.)?(\d{3})(?:\.(\d+))?", raw.strip())
    if not match:
        raise BadInput("--version for three.js looks like r187, 187 or 0.187.0.")
    return f"0.{match.group(1)}.{match.group(2) or 0}"


def _package_name(name: str) -> str:
    slug = re.sub(r"[^a-z0-9-]+", "-", name.lower()).strip("-")
    return slug or "game"


def _checked_name(name: str, flag: str) -> str:
    if not NAME_RE.match(name):
        raise BadInput(f"{flag} {name!r}: use letters, digits, - and _ only.")
    return name


def _named_file(project: Path, raw: str, folder: str, suffix: str, flag: str) -> Path:
    """The file of a scene or a script. `level-01` and `test/greybox` are in src/<folder>/; a path
    from src/ (`src/levels/level-01/main.json`) or the name the runtime gives such a file
    (`levels/level-01/main`) is in the folder of its feature."""
    name = raw.replace("\\", "/").removesuffix(suffix)
    if not NAMED_FILE_RE.match(name):
        raise BadInput(f"{flag} {raw!r}: use letters, digits, - and _, with / between folders.")
    src, home = project / "src", project / "src" / folder
    if name.startswith("src/"):
        path = project / f"{name}{suffix}"
        if not _game_folder(project, path):
            raise BadInput("src/forjia/ belongs to forjia; use another folder of src/.")
        return path
    name = name.removeprefix(f"{folder}/")
    in_feature = src / f"{name}{suffix}"
    wanted = home / f"{name}{suffix}"
    return in_feature if "/" in name and in_feature.is_file() and not wanted.exists() else wanted


def _file_name(project: Path, path: Path, folder: str) -> str:
    """The name the runtime opens it by: from src/<folder>/, else from src/."""
    src = project / "src"
    base = src / folder if path.is_relative_to(src / folder) else src
    return path.relative_to(base).with_suffix("").as_posix()


def _scene_files(project: Path) -> list[Path]:
    """The scenes of src/scenes/ and of every feature folder, as the runtime finds them."""
    src = project / "src"
    found = [f for f in src.rglob("*.json") if not f.is_relative_to(src / "assets")]
    return [f for f in found if f.is_relative_to(src / "scenes") or "nodes" in _read_json(f)]


def _game_folder(project: Path, path: Path) -> bool:
    src = project / "src"
    return path.is_relative_to(src) and not path.is_relative_to(src / "forjia")


def _inside(project: Path, raw: str) -> Path:
    path = Path(raw)
    path = (path if path.is_absolute() else project / path).resolve()
    if not path.is_relative_to(project.resolve()):
        raise BadInput(f"{raw} points outside the project.")
    return path


def _attach(scene_path: Path, script: str, node_name: str | None) -> str:
    scene = _read_json(scene_path)
    if node_name:
        node = next((n for n in scene.get("nodes", []) if n["name"] == node_name), None)
        if not node:
            raise BadInput(f"No node {node_name} in {scene_path.name}.")
        node["script"] = script
        where = f"{node_name} in {scene_path.stem}"
    else:
        scripts = scene.setdefault("scripts", [])
        if script not in scripts:
            scripts.append(script)
        where = f"the {scene_path.stem} scene"
    write_json(scene_path, scene)
    return where


def _check_asset(path: Path) -> list[str]:
    suffix = path.suffix.lower()
    if suffix in (".glb", ".gltf"):
        from forjia.assets.gltf import read_document

        try:
            document = read_document(path)
        except BadInput as exc:
            return [str(exc.args[0])]
        version = (document.get("asset") or {}).get("version")
        return [] if version == "2.0" else [f"glTF asset.version is {version!r}, not 2.0"]
    head = path.read_bytes()[:12]
    signatures = {".png": [b"\x89PNG"], ".jpg": [b"\xff\xd8"], ".jpeg": [b"\xff\xd8"],
                  ".webp": [b"RIFF"], ".ktx2": [b"\xabKTX 20"], ".ogg": [b"OggS"],
                  ".wav": [b"RIFF"], ".mp3": [b"ID3", b"\xff\xfb", b"\xff\xf3", b"\xff\xf2"]}
    if not any(head.startswith(s) for s in signatures[suffix]):
        return [f"{path.name} does not look like a {suffix[1:].upper()} file"]
    return []


def _gltf_resources(path: Path) -> list[Path]:
    """External buffers and images a .gltf references, so they are copied with it."""
    from forjia.assets.gltf import read_document

    document = read_document(path)
    found = []
    for item in [*document.get("buffers", []), *document.get("images", [])]:
        uri = item.get("uri")
        if not uri or uri.startswith("data:"):
            continue
        resource = (path.parent / uri).resolve()
        if not resource.is_relative_to(path.parent.resolve()) or not resource.is_file():
            raise BadInput(f"{path.name} references {uri}, which is missing or outside its "
                           "folder; export a .glb instead.")
        found.append(resource)
    return found


def _resolution(text: str) -> tuple[int, int]:
    match = re.fullmatch(r"(\d+)x(\d+)", text)
    if not match:
        raise BadInput("--resolution must look like 1280x720.")
    return int(match.group(1)), int(match.group(2))


def _parse_result(stdout: str) -> dict:
    for line in reversed(stdout.splitlines()):
        if line.startswith(RESULT_PREFIX):
            try:
                return json.loads(line[len(RESULT_PREFIX):])
            except ValueError:
                return {}
    return {}
