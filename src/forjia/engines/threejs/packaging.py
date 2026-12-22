"""Wrap a built three.js game (dist/) for desktop with Electron or for phones with Capacitor.

Desktop builds finish here: electron-builder writes an unpacked app folder, which is what Steam
and itch.io upload. Phone builds stop at the native project, because compiling and signing it
needs Android Studio, or Xcode on a Mac.
"""

from __future__ import annotations

import json
import re
from collections.abc import Callable
from pathlib import Path

from forjia.engines.base import manual
from forjia.envelope import Envelope, checked, failed
from forjia.proc import run

HERE = Path(__file__).resolve().parent
DESKTOP = {"windows": "win", "linux": "linux", "macos": "mac"}
MOBILE = ("android", "ios")
PLATFORMS = ("web", *DESKTOP, *MOBILE)
# npm registry, 2026-12-22. A project that already lists a package keeps its own version.
ELECTRON = {"electron": "~45.8.2", "electron-builder": "~26.18.0"}
CAPACITOR = {"@capacitor/core": "~9.2.0", "@capacitor/cli": "~9.2.0"}
CAPACITOR_VERSION = "~9.2.0"
INSTALL_TIMEOUT_S = 900
PACKAGE_TIMEOUT_S = 1800

Log = Callable[[str, str], str]


def wrapper(platform: str) -> str:
    return "Electron" if platform in DESKTOP else "Capacitor"


def package(project: Path, platform: str, npm: str, log: Log) -> Envelope:
    if platform in DESKTOP:
        return _desktop(project, platform, npm, log)
    return _mobile(project, platform, npm, log)


def app_id(name: str) -> str:
    """A placeholder id both stores accept in form; the person sets the final one before release."""
    word = re.sub(r"[^a-z0-9]", "", name.lower()) or "game"
    return f"com.example.{word if word[0].isalpha() else 'g' + word}"


def _write_once(path: Path, text: str) -> None:
    """The person may have edited these files (icon, app id), so an existing one is kept."""
    if not path.exists():
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8")


def _package_json(project: Path) -> dict:
    return json.loads((project / "package.json").read_text(encoding="utf-8"))


def _add_packages(project: Path, wanted: dict[str, str], npm: str, log: Log) -> Envelope | None:
    """npm install what package.json does not list or node_modules lacks; None when all is well."""
    listed = _package_json(project)
    have = {**(listed.get("dependencies") or {}), **(listed.get("devDependencies") or {})}
    missing = [name if name in have else f"{name}@{version}" for name, version in wanted.items()
               if name not in have or not (project / "node_modules" / name).is_dir()]
    if not missing:
        return None
    result = run([npm, "install", "--save-dev", "--no-fund", "--no-audit", *missing],
                 timeout=INSTALL_TIMEOUT_S, cwd=project)
    path = log("package-install", result.output)
    if result.ok:
        return None
    return failed(f"npm could not install {', '.join(missing)}.", {"log": path})


def _npx(project: Path, npm: str, args: list[str], label: str, log: Log):
    result = run([npm, "exec", "--no", "--", *args], timeout=PACKAGE_TIMEOUT_S, cwd=project)
    return result, log(label, result.output)


def _desktop(project: Path, platform: str, npm: str, log: Log) -> Envelope:
    name = _package_json(project).get("name") or "game"
    _write_once(project / "desktop" / "main.cjs",
                (HERE / "electron-main.cjs").read_text(encoding="utf-8"))
    config = {"appId": app_id(name), "productName": name,
              "directories": {"output": "release"},
              # The game is bundled in dist/, so node_modules stays out of the app.
              "files": ["dist/**", "desktop/**", "package.json", "!node_modules/**"],
              "extraMetadata": {"main": "desktop/main.cjs"},
              "win": {"target": "dir"}, "linux": {"target": "dir"}, "mac": {"target": "dir"}}
    _write_once(project / "electron-builder.json", json.dumps(config, indent=2) + "\n")
    problem = _add_packages(project, ELECTRON, npm, log)
    if problem:
        return problem
    before = _mtimes(project / "release")
    result, path = _npx(project, npm, ["electron-builder", f"--{DESKTOP[platform]}", "--x64",
                                       "--publish", "never"], f"package-{platform}", log)
    made = [folder for folder, when in _mtimes(project / "release").items()
            if before.get(folder) != when]
    problems = [] if result.ok else [f"electron-builder exited with code {result.returncode}"]
    if result.ok and not made:
        problems.append("electron-builder wrote no app folder in release/")
    size = sum(f.stat().st_size for folder in made for f in folder.rglob("*")
               if f.is_file() and not f.is_symlink())
    return checked(problems, f"Built the {platform} app ({size / 1024**2:.0f} MB) in release/.",
                   f"The {platform} build failed.",
                   {"platform": platform, "artifact": str(made[0]) if made else None,
                    "bytes": size, "log": path},
                   ["Unsigned build: Windows and macOS warn the player until it is signed."]
                   if platform != "linux" else [])


def _mtimes(release: Path) -> dict[Path, int]:
    if not release.is_dir():
        return {}
    return {p: p.stat().st_mtime_ns for p in release.iterdir() if p.is_dir()}


def _reason(output: str) -> str:
    """The first error line, such as Capacitor asking for a newer Node.js."""
    lines = [re.sub(r"\x1b\[[0-9;]*m", "", line).strip() for line in output.splitlines()]
    lines = [line for line in lines if line]
    errors = [line for line in lines if re.search(r"fatal|error", line, re.IGNORECASE)]
    return (errors or lines or ["no output"])[0]


def _mobile(project: Path, platform: str, npm: str, log: Log) -> Envelope:
    name = _package_json(project).get("name") or "game"
    config = {"appId": app_id(name), "appName": name, "webDir": "dist"}
    _write_once(project / "capacitor.config.json", json.dumps(config, indent=2) + "\n")
    wanted = {**CAPACITOR, f"@capacitor/{platform}": CAPACITOR_VERSION}
    problem = _add_packages(project, wanted, npm, log)
    if problem:
        return problem
    commands = [["cap", "sync", platform]]
    if not (project / platform).is_dir():
        commands.insert(0, ["cap", "add", platform])
    for command in commands:
        result, path = _npx(project, npm, command, f"package-{platform}", log)
        if not result.ok:
            return failed(f"`{' '.join(command)}` failed: {_reason(result.output)}",
                          {"platform": platform, "log": path})
    if platform == "android":
        steps = ["Install Android Studio with an Android SDK, or set ANDROID_HOME.",
                 "In android/ run `./gradlew assembleDebug` (Windows: `gradlew.bat`) for a test "
                 "APK, or `./gradlew bundleRelease` for the store, signed with your key."]
        verify = "ls android/app/build/outputs"
    else:
        steps = ["On a Mac with Xcode, run `npx cap open ios`.",
                 "Choose your team under Signing, then Product > Archive."]
        verify = "npx cap doctor ios"
    done = manual("threejs", "build", steps, verify)
    done.summary = (f"The {platform} project is ready in {platform}/; compiling and signing it "
                    "needs data.steps.")
    done.data.update(platform=platform, native_project=str(project / platform))
    return done


__all__ = ["PLATFORMS", "app_id", "package", "wrapper"]
