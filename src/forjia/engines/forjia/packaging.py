"""Pack a game for this computer: a folder that a person opens without writing a command."""

from __future__ import annotations

import shutil
from collections.abc import Callable
from pathlib import Path

from forjia.engines.base import manual
from forjia.engines.forjia.files import existing_scene, read_manifest
from forjia.engines.forjia.game import Answer, ask, compile_game
from forjia.env.system import os_name
from forjia.envelope import BadInput, Envelope, checked, ok

COMPUTERS = ("windows", "linux", "macos")
ARGUMENTS = "arguments.txt"  # the engine reads it when the game is opened without arguments
FOLDERS = ("scenes", "sounds")
FILES = ("bindings.json", "sounds.json")


def build(project: Path, p: dict, check: Callable[..., Answer]) -> Envelope:
    platform = p.get("platform") or os_name()
    if platform == "android":
        return manual("ForjIA Engine", "build", [
            "Clone https://github.com/acpdk/forjia-engine at the commit of Cargo.toml and copy the "
            "game into its games/ folder, with `workspace = true` for the engine's crates.",
            "Run its scripts/package_android.py, whose first lines say what it needs."],
            "adb install game.apk")
    if platform not in COMPUTERS:
        raise BadInput(f"ForjIA Engine has no build for {platform!r} yet; use one of "
                       f"{', '.join(COMPUTERS)} or android.")
    if platform != os_name():
        raise BadInput(f"A build for {platform} is made on {platform}; this computer is "
                       f"{os_name()}.")
    debug = p.get("configuration") == "debug"
    scene = existing_scene(project, p.get("scene"))
    out = _folder(project, p.get("out") or f"dist/{platform}")
    if p.get("dry_run"):
        return ok(f"Would build the game into {out}.", {"artifact": str(out)})
    compiled = compile_game(project, release=not debug)
    if compiled.problems:
        return checked(compiled.problems, "", "The game does not compile.", {"log": compiled.log})
    sounds = ["--sounds", "sounds.json"] if (project / "sounds.json").is_file() else []
    arguments = [f"scenes/{scene.name}", "--bindings", "bindings.json", *sounds]
    answer = check(compiled.program, scene, *arguments[1:])
    if not answer.ok:
        return checked(answer.problems(), "", "The game has mistakes, so it was not packed.",
                       {"log": compiled.log})
    program = _write(project, out, compiled.program, ["play", *arguments])
    packed = ask(out, program, ["check", *arguments])
    size = sum(f.stat().st_size for f in out.rglob("*") if f.is_file())
    return checked(packed.problems(), f"Built {out.name}/ ({size / 1024**2:.1f} MB); a person "
                   f"opens {program.name}.", "The package does not work.",
                   {"artifact": str(program), "folder": str(out), "bytes": size,
                    "log": compiled.log})


def _folder(project: Path, wanted: str) -> Path:
    """The build empties its folder first, so only a new one or an earlier build is accepted."""
    root = project.resolve()
    out = Path(wanted)
    out = (out if out.is_absolute() else root / out).resolve()
    if root.is_relative_to(out) or (out.is_relative_to(root)
                                    and out.relative_to(root).parts[0] != "dist"):
        raise BadInput(f"{out} holds the project's own files. Leave --out out (dist/) or name a "
                       "folder outside the project.")
    if out.exists() and not out.is_dir():
        raise BadInput(f"{out} is a file; --out needs a folder.")
    if out.is_dir() and any(out.iterdir()) and not (out / ARGUMENTS).is_file():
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
