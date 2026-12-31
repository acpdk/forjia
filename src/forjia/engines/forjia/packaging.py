"""Pack a game: for this computer, a folder that a person opens without writing a command; for
browsers, a folder for a web server."""

from __future__ import annotations

import json
import shutil
import sys
from collections.abc import Callable
from pathlib import Path

from forjia.engines.base import manual
from forjia.engines.forjia import web
from forjia.engines.forjia.files import existing_scene, read_manifest
from forjia.engines.forjia.game import Answer, ask, compile_game, last_errors
from forjia.engines.forjia.project import engine_of
from forjia.env.system import os_name
from forjia.envelope import BadInput, Envelope, ForjiaError, checked, ok
from forjia.proc import run

COMPUTERS = ("windows", "linux", "macos")
PHONES = {
    "android": ("package_android.py", "adb install game.apk"),
    "ios": ("package_ios.py", "xcrun simctl install booted Game.app"),
}
SCRIPT_TIMEOUT_S = 120
ARGUMENTS = "arguments.txt"  # the engine reads it when the game is opened without arguments
FOLDERS = ("scenes", "sounds")
FILES = ("bindings.json", "sounds.json")
PUBLISHED = "scripts/published.py"  # of the engine: what a program for players keeps to itself
OLD_ENGINE = ("the engine of this game is older than what hides from players the folders of this "
              "computer, the commands that make the game and the comments of its materials: use a "
              "newer version (engine-forjia, Changing the engine's version)")


def build(project: Path, p: dict, check: Callable[..., Answer]) -> Envelope:
    platform = p.get("platform") or os_name()
    if platform in PHONES:
        script, verify = PHONES[platform]
        return manual("ForjIA Engine", "build", [
            "Clone https://github.com/acpdk/forjia-engine at the commit of Cargo.toml and copy the "
            "game into its games/ folder, with `workspace = true` for the engine's crates.",
            f"Run its scripts/{script}, whose first lines say what it needs. The package is for "
            "tests: it is not signed for a store."], verify)
    if platform != "web" and platform not in COMPUTERS:
        raise BadInput(f"ForjIA Engine has no build for {platform!r} yet; use one of "
                       f"{', '.join((*COMPUTERS, 'web', *PHONES))}.")
    if platform not in ("web", os_name()):
        raise BadInput(f"A build for {platform} is made on {platform}; this computer is "
                       f"{os_name()}.")
    debug = p.get("configuration") == "debug"
    scene = existing_scene(project, p.get("scene"))
    mark = f"{web.FILES}/{ARGUMENTS}" if platform == "web" else ARGUMENTS
    out = _folder(project, p.get("out") or f"dist/{platform}", mark)
    if p.get("dry_run"):
        return ok(f"Would build the game into {out}.", {"artifact": str(out)})
    # The rules are also checked here for a browser, where a mistake is harder to read.
    final = not debug and platform != "web"
    script = engine_of(read_manifest(project)) / PUBLISHED if final else None
    hides = script is not None and script.is_file()
    options = tuple(json.loads(_published(script, "options", project))) if hides else ()
    compiled = compile_game(project, release=final, options=options)
    if compiled.problems:
        return checked(compiled.problems, "", "The game does not compile.", {"log": compiled.log})
    sounds = ["--sounds", "sounds.json"] if (project / "sounds.json").is_file() else []
    arguments = [f"scenes/{scene.name}", "--bindings", "bindings.json", *sounds]
    answer = check(compiled.program, scene, *arguments[1:])
    if not answer.ok:
        return checked(answer.problems(), "", "The game has mistakes, so it was not packed.",
                       {"log": compiled.log})
    if platform == "web":
        return web.build(project, out, ["play", *arguments], (*FOLDERS, *FILES), debug)
    program = _write(project, out, compiled.program, ["play", *arguments])
    if hides:
        _published(script, "files", out)
    packed = ask(out, program, ["check", *arguments])
    size = sum(f.stat().st_size for f in out.rglob("*") if f.is_file())
    return checked(packed.problems(), f"Built {out.name}/ ({size / 1024**2:.1f} MB); a person "
                   f"opens {program.name}.", "The package does not work.",
                   {"artifact": str(program), "folder": str(out), "bytes": size,
                    "log": compiled.log}, [OLD_ENGINE] if final and not hides else [])


def _published(script: Path, action: str, folder: Path) -> str:
    result = run([sys.executable, str(script), action, str(folder)], timeout=SCRIPT_TIMEOUT_S)
    if not result.ok:
        raise ForjiaError(f"The engine could not prepare the game for players: "
                          f"{last_errors(result)[0]}", {"output": result.output[-2000:]})
    return result.stdout


def _folder(project: Path, wanted: str, mark: str) -> Path:
    """The build empties its folder first, so only a new one or an earlier build, which has the file
    `mark`, is accepted."""
    root = project.resolve()
    out = Path(wanted)
    out = (out if out.is_absolute() else root / out).resolve()
    if root.is_relative_to(out) or (out.is_relative_to(root)
                                    and out.relative_to(root).parts[0] != "dist"):
        raise BadInput(f"{out} holds the project's own files. Leave --out out (dist/) or name a "
                       "folder outside the project.")
    if out.exists() and not out.is_dir():
        raise BadInput(f"{out} is a file; --out needs a folder.")
    if out.is_dir() and any(out.iterdir()) and not (out / mark).is_file():
        raise BadInput(f"{out} holds files that are not an earlier build. Name a new or empty "
                       "folder.")
    return out


def _write(project: Path, out: Path, program: Path, arguments: list[str]) -> Path:
    if out.exists():
        shutil.rmtree(out)
    out.mkdir(parents=True)
    # The mark of a build goes first: a copy that stops half way can be built again.
    (out / ARGUMENTS).write_text("".join(f"{it}\n" for it in arguments), encoding="utf-8")
    for folder in FOLDERS:
        if (project / folder).is_dir():
            shutil.copytree(project / folder, out / folder,
                            ignore=shutil.ignore_patterns(".*"))
    for file in FILES:
        if (project / file).is_file():
            shutil.copyfile(project / file, out / file)
    name = (read_manifest(project).get("package") or {}).get("name") or program.stem
    target = out / f"{name}{program.suffix}"
    shutil.copy2(program, target)
    return target
