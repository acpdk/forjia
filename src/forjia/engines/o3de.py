"""O3DE backend: the o3de script, AssetProcessorBatch, CMake builds and CTest.

Command lines follow the O3DE documentation; they could not be run in forjia's own test suite.
"""

from __future__ import annotations

import json
import shutil
from pathlib import Path

from forjia.engines.base import EngineBackend, log_issues, manual, run_checked
from forjia.env.known_tools import BY_NAME
from forjia.env.system import os_name
from forjia.envelope import BadInput, Envelope, ToolMissing, ok
from forjia.proc import which

CREATE_TIMEOUT_S = 900
ASSET_TIMEOUT_S = 3600
BUILD_TIMEOUT_S = 4 * 3600
BUILD_DIRS = {"windows": "build/windows", "linux": "build/linux", "macos": "build/mac"}
OS_DIRS = {"windows": "Windows", "linux": "Linux", "macos": "Mac"}
EXE = ".exe" if os_name() == "windows" else ""


class O3deBackend(EngineBackend):
    name = "o3de"
    tool = "o3de"
    install_hint = BY_NAME["o3de"].install_hint

    def _engine_root(self) -> Path:
        return Path(self.require_binary("use O3DE")).resolve().parent.parent

    def _project_json(self) -> dict:
        path = self.require_project() / "project.json"
        if not path.is_file():
            raise BadInput(f"{self.project} has no project.json.")
        return json.loads(path.read_text(encoding="utf-8"))

    def _installed_engine_version(self) -> str | None:
        """The engine's own version lives in engine.json next to the o3de script, not in the
        project; None when O3DE is not installed or the file has no version."""
        from forjia.env.tools import locate

        binary = locate("o3de")
        if not binary:
            return None
        engine_json = Path(binary).resolve().parent.parent / "engine.json"
        if not engine_json.is_file():
            return None
        data = json.loads(engine_json.read_text(encoding="utf-8"))
        return data.get("version") or data.get("O3DEVersion")

    def _asset_processor(self) -> str:
        name = f"AssetProcessorBatch{EXE}"
        roots = [self.require_project() / BUILD_DIRS[os_name()] / "bin" / "profile",
                 self._engine_root() / "bin" / OS_DIRS[os_name()] / "profile" / "Default"]
        for root in roots:
            if (root / name).is_file():
                return str(root / name)
        raise ToolMissing("AssetProcessorBatch", "Build the project (profile) or install the "
                          "O3DE SDK: https://o3de.org/download/", "process assets")

    def op_project_create(self, p: dict) -> Envelope:
        target = Path(p.get("path") or self.project or p.get("name") or "game")
        args = [self.require_binary("create a project"), "create-project", "--project-path",
                str(target)]
        if p.get("template"):
            args += ["--template-name", p["template"]]
        if p.get("dry_run"):
            return ok(f"Would create an O3DE project in {target}.", {"command": args})
        return run_checked(args, CREATE_TIMEOUT_S, "o3de-create", f"Created {target}.",
                           {"project": str(target)})

    def op_project_info(self, p: dict) -> Envelope:
        data = self._project_json()
        levels = sorted(str(lv.relative_to(self.project)) for lv in
                        (self.project / "Levels").rglob("*.prefab")) \
            if (self.project / "Levels").is_dir() else []
        info = {"engine": "o3de", "project": str(self.project), "name": data.get("project_name"),
                "engine_name": data.get("engine"),
                "version": data.get("engine_version") or self._installed_engine_version(),
                "gems": data.get("gem_names", []), "levels": levels}
        return ok(f"O3DE project '{info['name']}' with {len(levels)} levels.", info)

    def op_asset_import(self, p: dict) -> Envelope:
        source = Path(p.get("file") or "")
        if not source.is_file():
            raise BadInput(f"--file not found: {source}")
        target = self.require_project() / "Assets" / source.name
        if p.get("dry_run"):
            return ok(f"Would copy {source.name} to Assets/ and run AssetProcessorBatch.")
        processor = self._asset_processor()
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(source, target)
        return run_checked([processor, f"--project-path={self.project}"], ASSET_TIMEOUT_S,
                           "o3de-assets", f"Processed {source.name}.",
                           {"asset": f"Assets/{source.name}"})

    def op_run(self, p: dict) -> Envelope:
        name = self._project_json().get("project_name", "")
        launcher = (self.require_project() / BUILD_DIRS[os_name()] / "bin" / "profile"
                    / f"{name}.GameLauncher{EXE}")
        if not launcher.is_file():
            return manual("o3de", "run", ["Build the GameLauncher: forjia engine build.",
                                          "Re-run forjia engine run."], "forjia engine build")
        seconds = float(p.get("seconds") or 10)
        return run_checked([str(launcher), "-rhi=null"], seconds, "o3de-run",
                           f"Ran {seconds:g} s without errors.", stop_after_timeout=True)

    def op_build(self, p: dict) -> Envelope:
        cmake = which("cmake")
        if not cmake:
            raise ToolMissing("cmake", "https://cmake.org/download/", "build O3DE projects")
        name = self._project_json().get("project_name", "")
        build_dir = self.require_project() / BUILD_DIRS[os_name()]
        config = p.get("configuration") or "profile"
        args = [cmake, "--build", str(build_dir), "--target", f"{name}.GameLauncher",
                "--config", config]
        if not build_dir.is_dir():
            return manual("o3de", "build", [f"Configure once: cmake -B {build_dir} -S "
                                            f"{self.project} -G Ninja Multi-Config",
                                            "Re-run forjia engine build."], "forjia engine build")
        if p.get("dry_run"):
            return ok(f"Would build {name}.GameLauncher ({config}).", {"command": args})
        return run_checked(args, BUILD_TIMEOUT_S, "o3de-build", f"Built {name}.GameLauncher.")

    def op_test(self, p: dict) -> Envelope:
        ctest = which("ctest")
        build_dir = self.require_project() / BUILD_DIRS[os_name()]
        if not ctest or not build_dir.is_dir():
            raise ToolMissing("ctest and a configured build", "Install CMake and build the "
                              "project first (forjia engine build).", "run O3DE tests")
        args = [ctest, "--test-dir", str(build_dir), "-C", p.get("configuration") or "profile"]
        if p.get("suite"):
            args += ["-R", p["suite"]]
        return run_checked(args, BUILD_TIMEOUT_S, "o3de-test", "Tests passed.")

    def op_logs(self, p: dict) -> Envelope:
        folder = self.require_project() / "user" / "log"
        logs = sorted(folder.glob("*.log"), key=lambda f: f.stat().st_mtime) \
            if folder.is_dir() else []
        if not logs:
            return ok("No O3DE logs found.", {"folder": str(folder)})
        issues = log_issues(logs[-1].read_text(encoding="utf-8", errors="replace"))
        return ok(f"{len(issues['errors'])} errors in {logs[-1].name}.",
                  {"log": str(logs[-1]), **issues})
