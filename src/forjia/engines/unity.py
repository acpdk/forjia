"""Unity backend: batch-mode command lines (-batchmode -nographics), Unity MCP for editor work."""

from __future__ import annotations

import glob
import json
import re
import shutil
import xml.etree.ElementTree as ET
from pathlib import Path

from forjia.engines.base import EngineBackend, manual, run_checked
from forjia.env.known_tools import BY_NAME
from forjia.env.system import os_name
from forjia.env.tools import expand_pattern
from forjia.envelope import BadInput, Envelope, ToolMissing, checked, ok
from forjia.proc import env_override

BATCH = ["-batchmode", "-nographics"]
MCP_PACKAGES = ("com.unity.ai", "com.coplaydev.unity-mcp")  # Unity's own, the community one
OPEN_TIMEOUT_S = 1800
TEST_TIMEOUT_S = 3600
BUILD_TIMEOUT_S = 7200
BUILD_FLAGS = {"windows": ("Win64", "-buildWindows64Player", ".exe"),
               "linux": ("Linux64", "-buildLinux64Player", ".x86_64"),
               "macos": ("OSXUniversal", "-buildOSXUniversalPlayer", ".app")}
EDITOR_LOGS = {"windows": "{localappdata}/Unity/Editor/Editor.log",
               "macos": "{home}/Library/Logs/Unity/Editor.log",
               "linux": "{home}/.config/unity3d/Editor.log"}
VERSION_RE = re.compile(r"m_EditorVersion:\s*(\S+)")
ASSET_FOLDERS = {".fbx": "Models", ".glb": "Models", ".gltf": "Models", ".png": "Textures",
                 ".wav": "Audio", ".ogg": "Audio", ".cs": "Scripts"}


class UnityBackend(EngineBackend):
    name = "unity"
    tool = "unity"
    install_hint = BY_NAME["unity"].install_hint

    def _version(self) -> str | None:
        path = self.require_project() / "ProjectSettings" / "ProjectVersion.txt"
        match = VERSION_RE.search(path.read_text(encoding="utf-8")) if path.is_file() else None
        return match.group(1) if match else None

    def _editor(self, purpose: str) -> str:
        """FORJIA_UNITY when set, else the editor matching ProjectVersion.txt when installed,
        else the newest one."""
        override = env_override("unity")
        if override:
            return override
        version = self._version() if self.project and self.project.exists() else None
        candidates = sorted(c for p in BY_NAME["unity"].globs.get(os_name(), ())
                            for c in glob.glob(expand_pattern(p)))
        matching = [c for c in candidates if version and f"/{version}/" in c.replace("\\", "/")]
        if matching or candidates:
            return (matching or candidates)[-1]
        if version:
            raise ToolMissing(f"Unity {version}", f"Unity Hub > Installs > Install {version}",
                              purpose)
        return self.require_binary(purpose)

    def _batch(self, extra: list[str], timeout: float, label: str, done: str,
               data: dict | None = None, quit_after: bool = True) -> Envelope:
        editor = self._editor(label)
        args = [editor, *BATCH, *(["-quit"] if quit_after else []),
                "-projectPath", str(self.require_project()), "-logFile", "-", *extra]
        return run_checked(args, timeout, f"unity-{label}", done, data)

    def op_project_create(self, p: dict) -> Envelope:
        target = Path(p.get("path") or self.project or p.get("name") or "game")
        if p.get("dry_run"):
            return ok(f"Would create a Unity project in {target}.")
        editor = self._editor("create a project")
        args = [editor, *BATCH, "-quit", "-createProject", str(target), "-logFile", "-"]
        return run_checked(args, OPEN_TIMEOUT_S, "unity-create", f"Created {target}.",
                           {"project": str(target)})

    def op_project_info(self, p: dict) -> Envelope:
        project = self.require_project()
        build = project / "ProjectSettings" / "EditorBuildSettings.asset"
        scenes = re.findall(r"path:\s*(\S+\.unity)", build.read_text(encoding="utf-8")) \
            if build.is_file() else []
        manifest = project / "Packages" / "manifest.json"
        packages = sorted(json.loads(manifest.read_text(encoding="utf-8")).get(
            "dependencies", {})) if manifest.is_file() else []
        data = {"engine": "unity", "project": str(project), "version": self._version(),
                "scenes": scenes, "packages": packages,
                "mcp_package": any(p.startswith(MCP_PACKAGES) for p in packages)}
        return ok(f"Unity {data['version']} project with {len(scenes)} scenes in the build.", data)

    def op_asset_import(self, p: dict) -> Envelope:
        source = Path(p.get("file") or "")
        if not source.is_file():
            raise BadInput(f"--file not found: {source}")
        folder = ASSET_FOLDERS.get(source.suffix.lower(), "Imported")
        target = self.require_project() / "Assets" / folder / source.name
        if p.get("dry_run"):
            return ok(f"Would copy {source.name} to Assets/{folder} and import.")
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(source, target)
        envelope = self._batch([], OPEN_TIMEOUT_S, "import", f"Imported Assets/{folder}/"
                               f"{source.name}.", {"asset": f"Assets/{folder}/{source.name}"})
        meta = target.with_name(target.name + ".meta")
        if envelope.ok and not meta.exists():
            envelope.ok, envelope.summary = False, "Unity did not write a .meta file."
        return envelope

    def op_script_add(self, p: dict) -> Envelope:
        code = p.get("code") or (Path(p["code_file"]).read_text(encoding="utf-8")
                                 if p.get("code_file") else None)
        if not code:
            raise BadInput("Pass --code or --code-file.")
        name = p.get("name") or "NewBehaviour"
        target = self.require_project() / "Assets" / "Scripts" / f"{name}.cs"
        if p.get("dry_run"):
            return ok(f"Would write Assets/Scripts/{name}.cs and compile.")
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(code, encoding="utf-8")
        return self._batch([], OPEN_TIMEOUT_S, "compile", f"Assets/Scripts/{name}.cs compiles.",
                           {"script": f"Assets/Scripts/{name}.cs"})

    def op_run(self, p: dict) -> Envelope:
        if not p.get("method"):
            return manual("unity", "run", ["Open the project in Unity.", "Press Play.",
                                           "Watch the Console for errors."], "forjia engine logs")
        return self._batch(["-executeMethod", p["method"]], OPEN_TIMEOUT_S, "run",
                           f"{p['method']} finished.")

    def op_test(self, p: dict) -> Envelope:
        results = self.require_project() / ".forjia" / "unity-tests.xml"
        results.parent.mkdir(parents=True, exist_ok=True)
        results.unlink(missing_ok=True)  # the last run's counts are not this run's
        platform = p.get("suite") or "EditMode"
        envelope = self._batch(["-runTests", "-testPlatform", platform, "-testResults",
                                str(results)], TEST_TIMEOUT_S, "test", f"{platform} tests passed.",
                               quit_after=False)
        counts = _nunit_counts(results)
        envelope.data.update(counts)
        if counts.get("failed"):
            envelope.ok, envelope.summary = False, f"{counts['failed']} {platform} test(s) failed."
        return envelope

    def op_build(self, p: dict) -> Envelope:
        platform = p.get("platform") or os_name()
        if platform not in BUILD_FLAGS:
            raise BadInput(f"Unity CLI builds: {sorted(BUILD_FLAGS)}; others need a build script "
                           "(--method).")
        target, flag, suffix = BUILD_FLAGS[platform]
        project = self.require_project()
        out = Path(p.get("out") or project / "Builds" / platform / f"{project.name}{suffix}")
        out = out if out.is_absolute() else project / out  # Unity reads it from its own folder
        if p.get("dry_run"):
            return ok(f"Would build {platform} to {out}.")
        envelope = self._batch(["-buildTarget", target, flag, str(out)], BUILD_TIMEOUT_S, "build",
                               f"Built {out.name}.", {"artifact": str(out)})
        return checked(envelope.data.get("problems", []) + ([] if out.exists() else
                       ["no artifact was written"]), envelope.summary, "The build failed.",
                       envelope.data, envelope.warnings)

    def op_logs(self, p: dict) -> Envelope:
        from forjia.engines.base import log_issues

        path = Path(expand_pattern(EDITOR_LOGS[os_name()]))
        if not path.is_file():
            return ok("No Unity Editor.log found.", {"log": str(path)})
        issues = log_issues(path.read_text(encoding="utf-8", errors="replace"))
        issues["errors"] += [line for line in path.read_text(encoding="utf-8", errors="replace")
                             .splitlines() if "error CS" in line][:50]
        return ok(f"{len(issues['errors'])} errors in Editor.log.", {"log": str(path), **issues})


def _nunit_counts(path: Path) -> dict:
    if not path.is_file():
        return {}
    root = ET.parse(path).getroot()
    return {k: int(root.get(k, 0)) for k in ("total", "passed", "failed", "skipped")}
