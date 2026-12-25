"""Godot operations that run the game: run, capture, logs, test and build."""

from __future__ import annotations

import os
import re
import time
from pathlib import Path

from forjia.engines.base import log_issues
from forjia.engines.godot import cfg
from forjia.engines.godot.common import GD_DIR, parse_result, run_godot
from forjia.env.system import os_name
from forjia.envelope import BadInput, Envelope, ToolMissing, checked, failed, ok
from forjia.logfile import write_log
from forjia.proc import run, which
from forjia.texture.pack import PILLOW_HINT

PHYSICS_FPS = 60
RUN_GRACE_S = 120
CAPTURE_FRAMES = 30
TEST_TIMEOUT_S = 1800
BUILD_TIMEOUT_S = 3600
GUT_TOTALS = {"passed": re.compile(r"Passing\s+(\d+)"), "failed": re.compile(r"Failing\s+(\d+)")}
GDUNIT_SUMMARY = re.compile(r"(\d+)\s+test cases?\s*\|\s*(\d+)\s+errors?\s*\|\s*(\d+)\s+failures?")
TEMPLATE_MARKERS = ("export template", "No export template")
USER_DATA = {"linux": "~/.local/share/godot/app_userdata",
             "macos": "~/Library/Application Support/Godot/app_userdata",
             "windows": "{appdata}/Godot/app_userdata"}


class GodotRuntime:
    def op_run(self, p: dict) -> Envelope:
        project = self.require_project()
        seconds = float(p.get("seconds") or 5)
        args = ["--headless", "--fixed-fps", str(PHYSICS_FPS),
                "--quit-after", str(int(seconds * PHYSICS_FPS))]
        if p.get("scene"):
            args.append(p["scene"])
        binary = self.require_binary("run the game")
        result, issues, log = run_godot(binary, project, args, seconds + RUN_GRACE_S, "run")
        problems = issues["errors"] + (["timed out"] if result.timed_out else [])
        if result.returncode not in (0,) and not result.timed_out:
            problems.append(f"Godot exited with code {result.returncode}")
        return checked(problems, f"Ran {seconds:g} s of game time without errors.",
                       f"The run reported {len(problems)} problem(s).",
                       {"exit_code": result.returncode, "log": log}, issues["warnings"])

    def op_capture(self, p: dict) -> Envelope:
        project = self.require_project()
        width, height = _resolution(p.get("resolution") or "1280x720")
        out = Path(p.get("out") or project / ".forjia" / "captures" / "capture.png").resolve()
        out.parent.mkdir(parents=True, exist_ok=True)
        scene = p.get("scene") or cfg.unquote(cfg.load(project / "project.godot")
                                              .get("application", "run/main_scene"))
        if not scene:
            raise BadInput("Pass --scene (the project has no main scene).")
        binary = self.require_binary("capture a screenshot")
        args = ["-s", str(GD_DIR / "capture.gd"), "--rendering-driver", "opengl3",
                "--resolution", f"{width}x{height}",
                "--", scene, str(out), str(width), str(height), str(CAPTURE_FRAMES),
                p.get("camera") or ""]
        result = run([*_display_prefix(f"{width}x{height}"), binary, "--path", str(project), *args],
                     timeout=RUN_GRACE_S)
        issues, log = log_issues(result.output), write_log("godot-capture", result.output)
        payload = parse_result(result.stdout) or {}
        blank, unchecked = blank_check(out) if out.exists() else (None, [])
        problems = [] if payload.get("ok") and out.exists() else \
            [payload.get("message") or "no PNG was written"] + issues["errors"]
        if blank:
            problems.append("the capture is a single flat colour (camera or lighting missing?)")
        return checked(problems, f"Captured {scene} to {out.name}.", "Capture failed.",
                       {"png": str(out), "blank": blank, "log": log},
                       [*issues["warnings"], *unchecked])

    def op_logs(self, p: dict) -> Envelope:
        project = self.require_project()
        if not (project / "project.godot").is_file():
            raise BadInput(f"{project} has no project.godot.")
        since = _since(p.get("since"))
        files = [f for f in _log_files(project) if f.stat().st_mtime >= since]
        if not files:
            return ok("No Godot logs found for that period.", {"files": []},
                      next="forjia engine run --seconds 5")
        latest = max(files, key=lambda f: f.stat().st_mtime)
        issues = log_issues(latest.read_text(encoding="utf-8", errors="replace"))
        return ok(f"{len(issues['errors'])} errors and {len(issues['warnings'])} warnings in "
                  f"{latest.name}.", {"log": str(latest), **issues})

    def op_test(self, p: dict) -> Envelope:
        project = self.require_project()
        suite = p.get("suite") or "res://test"
        binary = self.require_binary("run tests")
        if (project / "addons" / "gut").is_dir():
            args = ["--headless", "-s", "res://addons/gut/gut_cmdln.gd", f"-gdir={suite}",
                    "-ginclude_subdirs", "-gexit"]
            return self._tests(binary, project, args, "gut")
        if (project / "addons" / "gdUnit4").is_dir():
            args = ["--headless", "-s", "-d", "res://addons/gdUnit4/bin/GdUnitCmdTool.gd",
                    "-a", suite, "--ignoreHeadlessMode"]
            return self._tests(binary, project, args, "gdunit4")
        raise ToolMissing("GUT or gdUnit4", "Install GUT (https://github.com/bitwes/Gut) or "
                          "gdUnit4 (https://github.com/MikeSchulze/gdUnit4) into addons/.",
                          "run Godot tests")

    def _tests(self, binary: str, project: Path, args: list[str], runner: str) -> Envelope:
        result, issues, log = run_godot(binary, project, args, TEST_TIMEOUT_S, f"test-{runner}")
        counts = _test_counts(result.output, runner)
        passed = result.returncode == 0 and not result.timed_out and counts.get("failed", 0) == 0
        data = {"runner": runner, **counts, "exit_code": result.returncode, "log": log}
        if passed:
            return ok(f"{runner}: {counts.get('passed', '?')} tests passed.", data)
        return failed(f"{runner}: tests failed (exit {result.returncode}).", data,
                      issues["errors"][:10])

    def op_build(self, p: dict) -> Envelope:
        project = self.require_project()
        preset = _pick_preset(project, p.get("preset"), p.get("platform"))
        out = Path(p.get("out") or preset["export_path"] or "")
        if not out.name:
            raise BadInput(f"Preset '{preset['name']}' has no export_path; pass --out.")
        out = out if out.is_absolute() else (project / out)
        mode = "--export-debug" if p.get("configuration") == "debug" else "--export-release"
        if p.get("dry_run"):
            return ok(f"Would export preset '{preset['name']}' to {out}.")
        out.parent.mkdir(parents=True, exist_ok=True)
        binary = self.require_binary("export the game")
        before = _written(out)
        result, issues, log = run_godot(binary, project, ["--headless", mode, preset["name"],
                                                          str(out)], BUILD_TIMEOUT_S, "build")
        fresh = out.exists() and (out.is_dir() or _written(out) != before)
        if any(m in result.output for m in TEMPLATE_MARKERS) and not fresh:
            raise ToolMissing("Godot export templates", "forjia setup apply --yes (downloads "
                              "the templates for the installed Godot, no editor needed)",
                              "export the game")
        problems = list(issues["errors"])
        if not fresh:  # an earlier build at the same path proves nothing
            problems.append("no artifact was written")
        if result.timed_out or result.returncode != 0:
            problems.append("timed out" if result.timed_out else f"exit code {result.returncode}")
        size = out.stat().st_size if out.exists() else 0
        return checked(problems, f"Built {out.name} ({size / 1024**2:.1f} MB).",
                       "The export failed.", {"artifact": str(out), "bytes": size, "log": log},
                       issues["warnings"])


def _written(path: Path) -> tuple[int, int] | None:
    """Size and time of a file, to tell a new artifact from the last build's."""
    if not path.exists():
        return None
    stat = path.stat()
    return stat.st_size, stat.st_mtime_ns


def _resolution(text: str) -> tuple[int, int]:
    match = re.fullmatch(r"(\d+)x(\d+)", text)
    if not match:
        raise BadInput("--resolution must look like 1280x720.")
    return int(match.group(1)), int(match.group(2))


def _display_prefix(resolution: str = "1920x1080") -> list[str]:
    """[] when a display is available, xvfb-run on headless Linux with a screen that holds the
    resolution; ToolMissing otherwise."""
    if os_name() != "linux" or os.environ.get("DISPLAY") or os.environ.get("WAYLAND_DISPLAY"):
        return []
    if which("xvfb-run"):
        width, height = _resolution(resolution)
        return ["xvfb-run", "-a", "-s", f"-screen 0 {max(width, 1920)}x{max(height, 1080)}x24"]
    raise ToolMissing("a display or xvfb-run", "Install xvfb (e.g. `sudo apt install xvfb`) or "
                      "run on a machine with a display.", "render a capture")


def blank_check(png: Path) -> tuple[bool | None, list[str]]:
    """(the capture is one flat colour, warnings): None with a warning when it was not checked."""
    try:
        from PIL import Image
    except ImportError:
        return None, [f"nobody checked whether {png.name} is blank: Pillow is missing. Look at the "
                      f"image, or install it: {PILLOW_HINT}"]
    with Image.open(png) as image:
        extrema = image.convert("RGB").getextrema()
    return all(low == high for low, high in extrema), []


def _since(value: str | None) -> float:
    if not value:
        return 0.0
    match = re.fullmatch(r"(\d+)([smhd])", value)
    if not match:
        raise BadInput("--since must look like 30m, 2h or 1d.")
    factor = {"s": 1, "m": 60, "h": 3600, "d": 86400}[match.group(2)]
    return time.time() - int(match.group(1)) * factor


def _log_files(project: Path) -> list[Path]:
    files = list((project / ".forjia" / "logs").glob("godot-*.log"))
    name = cfg.unquote(cfg.load(project / "project.godot").get("application", "config/name"))
    base = USER_DATA[os_name()].replace("{appdata}", os.environ.get("APPDATA", ""))
    user_logs = Path(os.path.expanduser(base)) / (name or "") / "logs"
    return files + (list(user_logs.glob("*.log")) if name and user_logs.is_dir() else [])


def _test_counts(output: str, runner: str) -> dict:
    if runner == "gut":
        return {k: int(m.group(1)) for k, rx in GUT_TOTALS.items() if (m := rx.search(output))}
    match = GDUNIT_SUMMARY.search(output)
    if not match:
        return {}
    total, errors, failures = (int(g) for g in match.groups())
    return {"total": total, "failed": errors + failures, "passed": total - errors - failures}


def _pick_preset(project: Path, name: str | None, platform: str | None) -> dict:
    path = project / "export_presets.cfg"
    if not path.is_file():
        raise BadInput("No export_presets.cfg: add an export preset in Project > Export first.")
    config = cfg.load(path)
    presets = [{"name": cfg.unquote(config.get(s, "name")),
                "platform": cfg.unquote(config.get(s, "platform")),
                "export_path": cfg.unquote(config.get(s, "export_path"))}
               for s, _ in config.sections if re.fullmatch(r"preset\.\d+", s)]
    for preset in presets:
        if (name and preset["name"] == name) or (
                not name and platform and platform.lower() in (preset["platform"] or "").lower()):
            return preset
    if not name and not platform and len(presets) == 1:
        return presets[0]
    raise BadInput("Choose an export preset with --preset NAME or --platform.",
                   {"presets": presets})
