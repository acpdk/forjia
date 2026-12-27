"""The Vite project on disk: its tools, its builds and the browser that runs them."""

from __future__ import annotations

import json
import time
from pathlib import Path

from forjia.engines.base import EngineBackend, log_issues
from forjia.engines.threejs.files import file_name, named_file, read_json
from forjia.env.browser import downloaded_chromium
from forjia.env.known_tools import BUN_HINT
from forjia.env.tools import require_bun
from forjia.envelope import BadInput, Envelope, ToolMissing, checked
from forjia.proc import run

RUNNER = Path(__file__).resolve().parent / "browser.mjs"
RESULT_PREFIX = "FORJIA_RESULT "
BUILD_TIMEOUT_S = 600
RUN_GRACE_S = 90
VITE = ("node_modules", "vite", "bin", "vite.js")
BUN_THEN = ", then `bun install` in the project"


class ViteProject(EngineBackend):
    """The project on disk and the tools that build it and open it in a browser."""

    name = "threejs"
    tool = "bun"
    install_hint = BUN_HINT + BUN_THEN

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
            listed = read_json(project / "package.json")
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

    def _vite_build(self, out: Path, label: str, sourcemap: bool = False,
                    release: bool = False) -> Envelope:
        project = self._require_installed(VITE, "vite")
        args = [self._bun(), str(project.joinpath(*VITE)), "build", "--outDir", str(out),
                "--emptyOutDir", "--logLevel", "warn", *(["--sourcemap"] if sourcemap else [])]
        result = run(args, timeout=BUILD_TIMEOUT_S, cwd=project,
                     env={"VITE_RELEASE": "1"} if release else None)
        log = self._log(label, result.output)
        problems = error_lines(result.output) if not result.ok else []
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
        scene = file_name(project, self._scene_path(project, p["scene"]), "scenes") \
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

    def _scene_path(self, project: Path, scene: str | None) -> Path:
        path = named_file(project, scene or "main", "scenes", ".json", "--scene")
        if not path.is_file():
            raise BadInput(f"{path.relative_to(project).as_posix()} does not exist; run "
                           "scene.create.")
        return path


def error_lines(output: str) -> list[str]:
    """The message part of a Node or Vite error: lines before the stack trace, no blanks."""
    lines = []
    for line in output.splitlines():
        if line.strip().startswith("at "):
            break
        if line.strip(" │╭╰─┬┴╯\t"):
            lines.append(line.rstrip())
    return lines[:12]


def _parse_result(stdout: str) -> dict:
    for line in reversed(stdout.splitlines()):
        if line.startswith(RESULT_PREFIX):
            try:
                return json.loads(line[len(RESULT_PREFIX):])
            except ValueError:
                return {}
    return {}
