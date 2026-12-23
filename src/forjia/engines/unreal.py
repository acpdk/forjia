"""Unreal Engine backend: UnrealEditor-Cmd (Python commandlet, automation tests), RunUAT
BuildCookRun, and the built-in Unreal MCP (5.9+) for editor work.

Command lines follow Epic's documentation; they could not be run in forjia's own test suite.
"""

from __future__ import annotations

import json
import tempfile
from pathlib import Path

from forjia.engines.base import EngineBackend, log_issues, run_checked
from forjia.env.known_tools import BY_NAME
from forjia.env.system import os_name
from forjia.envelope import BadInput, Envelope, ok

HEADLESS = ["-unattended", "-nullrhi", "-nosplash", "-nosound", "-stdout", "-FullStdOutLogOutput"]
IMPORT_TIMEOUT_S = 1800
TEST_TIMEOUT_S = 3600
BUILD_TIMEOUT_S = 4 * 3600
UAT = {"windows": "RunUAT.bat", "linux": "RunUAT.sh", "macos": "RunUAT.sh"}
PLATFORMS = {"windows": "Win64", "linux": "Linux", "macos": "Mac", "android": "Android",
             "ios": "IOS"}
IMPORT_SCRIPT = '''import json
import unreal
task = unreal.AssetImportTask()
task.filename = {file!r}
task.destination_path = {dest!r}
task.automated = True
task.save = True
task.replace_existing = True
unreal.AssetToolsHelpers.get_asset_tools().import_asset_tasks([task])
paths = [str(p) for p in task.imported_object_paths]
print("FORJIA_RESULT " + json.dumps({{"ok": bool(paths), "assets": paths}}))
'''


# The contract's portable names (release, debug) map to Unreal's build configurations.
UNREAL_CONFIGS = {"release": "Shipping", "shipping": "Shipping", "development": "Development",
                  "debug": "DebugGame", "debuggame": "DebugGame", "test": "Test"}


class UnrealBackend(EngineBackend):
    name = "unreal"
    tool = "unreal"
    install_hint = BY_NAME["unreal"].install_hint

    def _uproject(self) -> Path:
        project = self.require_project()
        if project.suffix == ".uproject":
            return project
        found = sorted(project.glob("*.uproject"))
        if not found:
            raise BadInput(f"No .uproject in {project}.")
        return found[0]

    def op_project_create(self, p: dict) -> Envelope:
        target = Path(p.get("path") or self.project or p.get("name") or "Game")
        name = p.get("name") or target.name
        uproject = target / f"{name}.uproject"
        if uproject.exists():
            raise BadInput(f"{uproject} already exists.")
        descriptor = {"FileVersion": 3, "EngineAssociation": p.get("version") or "",
                      "Category": "", "Description": "",
                      # asset.import runs -run=pythonscript, which needs this plugin enabled
                      "Plugins": [{"Name": "PythonScriptPlugin", "Enabled": True}]}
        if p.get("dry_run"):
            return ok(f"Would create a Blueprint-only project {uproject}.")
        for folder in ("Content", "Config"):
            (target / folder).mkdir(parents=True, exist_ok=True)
        uproject.write_text(json.dumps(descriptor, indent="\t") + "\n", encoding="utf-8")
        return ok(f"Created Blueprint-only project {uproject.name}.", {"project": str(uproject)},
                  ["Open it once in the editor to pick the engine version and generate config."],
                  next="forjia engine project.info")

    def op_project_info(self, p: dict) -> Envelope:
        uproject = self._uproject()
        data = json.loads(uproject.read_text(encoding="utf-8"))
        content = uproject.parent / "Content"
        maps = sorted(str(m.relative_to(content)) for m in content.rglob("*.umap")) \
            if content.is_dir() else []
        plugins = [pl["Name"] for pl in data.get("Plugins", []) if pl.get("Enabled")]
        info = {"engine": "unreal", "project": str(uproject),
                "version": data.get("EngineAssociation"), "maps": maps,
                "modules": [m["Name"] for m in data.get("Modules", [])], "plugins": plugins,
                "cpp": bool(data.get("Modules"))}
        return ok(f"Unreal {info['version']} project with {len(maps)} maps.", info)

    def op_asset_import(self, p: dict) -> Envelope:
        source = Path(p.get("file") or "").resolve()
        if not source.is_file():
            raise BadInput(f"--file not found: {source}")
        dest = p.get("dest") or "/Game/Imported"
        if p.get("dry_run"):
            return ok(f"Would import {source.name} into {dest}.")
        editor = self.require_binary("import assets")
        script = Path(tempfile.mkdtemp(prefix="forjia-ue-")) / "forjia_import.py"
        script.write_text(IMPORT_SCRIPT.format(file=str(source), dest=dest), encoding="utf-8")
        args = [editor, str(self._uproject()), "-run=pythonscript", f"-script={script}", *HEADLESS]
        return run_checked(args, IMPORT_TIMEOUT_S, "unreal-import",
                           f"Imported {source.name} into {dest}.", {"destination": dest})

    def op_run(self, p: dict) -> Envelope:
        seconds = float(p.get("seconds") or 10)
        editor = self.require_binary("run the game")
        scene = [p["scene"]] if p.get("scene") else []
        # The game keeps running; forjia stops it after `seconds` and treats that as success.
        args = [editor, str(self._uproject()), *scene, "-game", *HEADLESS, "-log"]
        return run_checked(args, seconds, "unreal-run", f"Ran {seconds:g} s without errors.",
                           stop_after_timeout=True)

    def op_test(self, p: dict) -> Envelope:
        editor = self.require_binary("run automation tests")
        report = self._uproject().parent / "Saved" / "forjia-tests"
        suite = p.get("suite") or "Project"
        args = [editor, str(self._uproject()), f"-ExecCmds=Automation RunTests {suite};Quit",
                "-TestExit=Automation Test Queue Empty", f"-ReportExportPath={report}",
                *HEADLESS]
        index = report / "index.json"
        index.unlink(missing_ok=True)  # the last run's counts are not this run's
        envelope = run_checked(args, TEST_TIMEOUT_S, "unreal-test", f"Tests '{suite}' passed.")
        if index.is_file():
            summary = json.loads(index.read_text(encoding="utf-8-sig"))
            envelope.data.update({"passed": summary.get("succeeded"),
                                  "failed": summary.get("failed")})
            envelope.ok = envelope.ok and not summary.get("failed")
        return envelope

    def op_build(self, p: dict) -> Envelope:
        editor = Path(self.require_binary("build the game"))
        root = editor.parents[3]
        uat = root / "Engine" / "Build" / "BatchFiles" / UAT[os_name()]
        platform = PLATFORMS.get(p.get("platform") or os_name(), p.get("platform"))
        out = Path(p.get("out") or "Build")
        out = out if out.is_absolute() else self._uproject().parent / out
        config = UNREAL_CONFIGS.get((p.get("configuration") or "shipping").lower())
        if not config:
            raise BadInput(f"Unknown configuration '{p.get('configuration')}'.",
                           {"configurations": sorted(UNREAL_CONFIGS)})
        args = [str(uat), "BuildCookRun", f"-project={self._uproject()}", "-noP4",
                f"-platform={platform}", f"-clientconfig={config}", "-build", "-cook", "-stage",
                "-pak", "-archive", f"-archivedirectory={out}", "-unattended", "-utf8output"]
        if p.get("dry_run"):
            return ok(f"Would run BuildCookRun for {platform}.", {"command": args})
        return run_checked(args, BUILD_TIMEOUT_S, "unreal-build", f"Built {platform} into {out}.",
                           {"artifact": str(out)})

    def op_logs(self, p: dict) -> Envelope:
        uproject = self._uproject()
        log = uproject.parent / "Saved" / "Logs" / f"{uproject.stem}.log"
        if not log.is_file():
            return ok("No Unreal log found yet.", {"log": str(log)})
        issues = log_issues(log.read_text(encoding="utf-8", errors="replace"))
        return ok(f"{len(issues['errors'])} errors in {log.name}.", {"log": str(log), **issues})
