"""three.js backend: a Vite project whose scenes are JSON data, driven by Bun and Playwright.

The project's runtime (template/src/forjia/runtime.js) builds each scene from
src/scenes/NAME.json, so scene.create, scene.add and input.map are plain file edits that the
scene test and a browser run can check. run and capture build the project with Vite and open it
in headless Chromium through the project's own Playwright (browser.mjs). They draw in software;
measure opens a window on the real graphics card.
"""

from __future__ import annotations

import re
import shutil
from pathlib import Path
from statistics import median

from forjia.engines import speed
from forjia.engines.base import log_issues
from forjia.engines.threejs import packaging
from forjia.engines.threejs.bindings import canonical_binding
from forjia.engines.threejs.files import (
    NAME_RE,
    asset_problems,
    checked_name,
    file_name,
    gltf_resources,
    is_game_folder,
    named_file,
    path_inside,
    read_json,
    scene_files,
    three_version,
    write_json,
)
from forjia.engines.threejs.scenes import attach_script, new_scene, write_template
from forjia.engines.threejs.vite import ViteProject, error_lines
from forjia.envelope import BadInput, Envelope, checked, failed, ok
from forjia.proc import run

INSTALL_TIMEOUT_S = 900
MAX_MEASURE_S = 60  # the measured card also draws the person's desktop
GPU_SHARE = 0.9  # a card that answers for fewer frames than this gets a warning
FPS_MARGIN = 0.97  # a screen of 60 Hz gives 59.9
TEST_TIMEOUT_S = 900
VITEST = ("node_modules", "vitest", "vitest.mjs")
ASSET_FOLDERS = {".glb": "models", ".gltf": "models", ".png": "textures", ".jpg": "textures",
                 ".jpeg": "textures", ".webp": "textures", ".ktx2": "textures", ".ogg": "audio",
                 ".mp3": "audio", ".wav": "audio"}

# Folders of a project that a build must never empty.
SOURCE_FOLDERS = {"src", "public", "tests", "docs", "tools", "art-source", "node_modules",
                  ".forjia", ".git", ".github"}
PRIMITIVES = ("box", "sphere", "capsule", "cylinder", "plane", "camera", "light", "group")


class ThreejsBackend(ViteProject):
    # ------------------------------------------------------------------ project

    def op_project_create(self, p: dict) -> Envelope:
        target = Path(p.get("path") or self.project or p.get("name") or "game").resolve()
        three = three_version(p.get("version"))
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
        package = read_json(project / "package.json")
        installed = project / "node_modules" / "three" / "package.json"
        version = read_json(installed).get("version") if installed.is_file() else None
        scenes = sorted(file_name(project, f, "scenes") for f in scene_files(project))
        scripts = sorted(file_name(project, f, "scripts") for f in
                         (project / "src" / "scripts").rglob("*.js"))
        input_map = project / "src" / "input-map.json"
        data = {"engine": "threejs", "project": str(project), "name": package.get("name"),
                "version": version, "three_range": (package.get("dependencies") or {}).get("three"),
                "installed": installed.is_file(), "scenes": scenes, "scripts": scripts,
                "actions": sorted(read_json(input_map)) if input_map.is_file() else [],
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
        dest = path_inside(project, p.get("dest") or f"src/assets/{ASSET_FOLDERS[suffix]}")
        if not is_game_folder(project, dest):
            raise BadInput("--dest must be inside src/ (src/assets, or the feature's own folder) "
                           "so the runtime can find it.")
        extra = gltf_resources(source) if suffix == ".gltf" else []
        problems = asset_problems(source)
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
        path = named_file(project, p.get("name") or "main", "scenes", ".json", "--name")
        name, rel = file_name(project, path, "scenes"), path.relative_to(project).as_posix()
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
        scene = read_json(path)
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
        target = named_file(project, p.get("path") or p.get("name") or "", "scripts", ".js",
                            "--name")
        name = file_name(project, target, "scripts")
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
        problems = error_lines(result.output) if not result.ok else []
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
            attached = attach_script(scene_path, name, p.get("parent"))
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
        current = read_json(path) if path.is_file() else {}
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
        with speed.Resources(self.require_project()) as used:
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
        used.add_to(found, warnings)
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
        summary = read_json(report) if report.is_file() else {}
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

    def _new_node(self, project: Path, p: dict, taken: set[str]) -> dict:
        if bool(p.get("asset")) == bool(p.get("primitive")):
            raise BadInput("Pass exactly one of --asset or --primitive.")
        if p.get("primitive"):
            kind = p["primitive"]
            if kind not in PRIMITIVES:
                raise BadInput(f"--primitive must be one of {list(PRIMITIVES)}.")
            node = {"type": kind}
        else:
            asset = path_inside(project, p["asset"])
            if not asset.is_file():
                raise BadInput(f"{p['asset']} not found; run asset.import first.")
            rel = asset.relative_to(project).as_posix()
            if not is_game_folder(project, asset):
                raise BadInput("--asset must be under src/ (use asset.import).")
            image = asset.suffix.lower() in (".png", ".jpg", ".jpeg", ".webp")
            node = {"type": "sprite" if image else "asset", "asset": rel}
        base = p.get("name") or (Path(p["asset"]).stem if p.get("asset") else p["primitive"])
        name = checked_name(base, "--name")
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
    # The screen and the game's own limit hold the frames back, so the work says what fits.
    works = [ms for ms in (high(payload.get("cpu_ms") or [], 99), high(card, 99)) if ms]
    return {"speed": speed.speed(payload.get("gpu") or "", middle("frame_ms"), high(frames, 99),
                                 max(works, default=None), middle("cpu_ms"), middle("gpu_ms")),
            "fps": round(1000 * len(frames) / sum(frames), 1) if frames else None,
            "frame_ms": middle("frame_ms"), "frame_ms_p95": high(frames, 95),
            "frame_ms_p99": high(frames, 99), "cpu_ms": middle("cpu_ms"),
            "gpu_ms": middle("gpu_ms"), "gpu_ms_p95": high(card, 95),
            "gpu_frames": len(card) if any(card) else 0, "compute_ms": middle("compute_ms"),
            "draw_calls": payload.get("draw_calls"), "triangles": payload.get("triangles"),
            "frames_measured": len(frames)}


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


def _resolution(text: str) -> tuple[int, int]:
    match = re.fullmatch(r"(\d+)x(\d+)", text)
    if not match:
        raise BadInput("--resolution must look like 1280x720.")
    return int(match.group(1)), int(match.group(2))
