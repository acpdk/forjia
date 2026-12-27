"""The project and its build credit everything they use."""

from __future__ import annotations

import zipfile
from pathlib import Path

from delivery_files import InputError

CREDITS_NAMES = ("credits", "credits.md", "credits.txt")


def credits_file(folder: Path, deep: bool = False) -> Path | None:
    files = folder.rglob("*") if deep else folder.iterdir()
    for path in sorted(files):
        if path.is_file() and path.name.lower() in CREDITS_NAMES:
            return path
    return None


def credit_problems(root: Path, build: Path | None) -> tuple[list[str], list[str], dict]:
    problems = []
    found = credits_file(root)
    if found is None:
        problems.append("no CREDITS file at the project root: list every author, tool, font, "
                        "sound and music track with its licence (CREDITS.md)")
    else:
        lines = [ln.strip() for ln in found.read_text(encoding="utf-8", errors="replace")
                 .splitlines()]
        if not any(ln and not ln.startswith("#") for ln in lines):
            problems.append(f"{found.name} has no credits, only a heading or nothing")
    shipped = None
    if build is not None:
        if build.is_file() and zipfile.is_zipfile(build):
            with zipfile.ZipFile(build) as archive:
                names = [n for n in archive.namelist()
                         if n.rstrip("/").rsplit("/", 1)[-1].lower() in CREDITS_NAMES]
            shipped = f"{build}!{names[0]}" if names else None
        elif build.is_dir():
            shipped = credits_file(build, deep=True)
        else:
            raise InputError(f"build folder or zip not found: {build}")
        if shipped is None:
            problems.append(f"the build {build} has no CREDITS file: copy it into the build "
                            "(itch.io and store zips too)")
    return problems, [], {"file": str(found) if found else None,
                          "in_build": str(shipped) if shipped else None}
