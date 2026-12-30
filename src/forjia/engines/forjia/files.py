"""Files and names of a ForjIA Engine project."""

from __future__ import annotations

import json
import re
import tomllib
from collections.abc import Iterator
from contextlib import contextmanager
from pathlib import Path

from forjia.envelope import BadInput

NAME_RE = re.compile(r"^[A-Za-z0-9][A-Za-z0-9_-]*$")
SCENE_FORMAT = 2  # what the engine of new games reads (project.ENGINE_COMMIT)
RUST_NAME_RE = re.compile(r"^[a-z][a-z0-9]*(_[a-z0-9]+)*$")


# A list without lists or objects inside, such as a position.
PLAIN_LIST_RE = re.compile(r"\[\n[^\[\]{}]*\]")


def write_json(path: Path, data) -> None:
    """Positions and colours take one line each: an agent reads these files whole."""
    text = json.dumps(data, indent=2, ensure_ascii=False)
    text = PLAIN_LIST_RE.sub(lambda found: re.sub(r"\n\s*", " ", found[0]).replace("[ ", "[")
                             .replace(" ]", "]"), text)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text + "\n", encoding="utf-8")


def read_json(path: Path) -> dict:
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError) as exc:
        raise BadInput(f"Cannot read {path.name}: {exc}") from exc
    if not isinstance(data, dict):
        raise BadInput(f"{path.name} must hold a JSON object.")
    return data


def read_manifest(project: Path) -> dict:
    """Cargo.toml of a game of this engine."""
    path = project / "Cargo.toml"
    if not path.is_file():
        raise BadInput(f"{project} has no Cargo.toml; run project.create first.")
    try:
        manifest = tomllib.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError) as exc:
        raise BadInput(f"Cannot read Cargo.toml: {exc}") from exc
    if "forja-cli" not in (manifest.get("dependencies") or {}):
        raise BadInput(f"{path} does not use forja-cli, so it is not a game of ForjIA Engine.")
    return manifest


def checked_name(name: str, flag: str) -> str:
    if not NAME_RE.match(name):
        raise BadInput(f"{flag} {name!r}: use letters, digits, - and _ only.")
    return name


def scene_path(project: Path, raw: str | None) -> Path:
    """`main`, `main.json` or `scenes/main.json`. Scenes share one folder because a scene only
    opens models, images and fonts below its own."""
    name = (raw or "main").replace("\\", "/").removeprefix("scenes/").removesuffix(".json")
    return project / "scenes" / f"{checked_name(name, '--scene')}.json"


def existing_scene(project: Path, raw: str | None) -> Path:
    path = scene_path(project, raw)
    if not path.is_file():
        found = sorted(p.stem for p in (project / "scenes").glob("*.json"))
        raise BadInput(f"There is no scene {path.stem}.", {"scenes": found})
    return path


def scene_format(project: Path) -> int:
    """The format for a new scene. An engine reads only one, and a game may keep an older engine, so
    it is the format of the scenes that the game has."""
    found = sorted((project / "scenes").glob("*.json"), key=lambda path: path.stem != "main")
    return read_json(found[0]).get("format", SCENE_FORMAT) if found else SCENE_FORMAT


def path_inside(project: Path, raw: str) -> Path:
    path = Path(raw)
    path = (path if path.is_absolute() else project / path).resolve()
    if not path.is_relative_to(project.resolve()):
        raise BadInput(f"{raw} points outside the project.")
    return path


class Undo:
    """What `restoring` gives: `keep()` accepts the changes."""

    def __init__(self) -> None:
        self.kept = False

    def keep(self) -> None:
        self.kept = True


@contextmanager
def restoring(*paths: Path) -> Iterator[Undo]:
    """Puts the files back as they were unless the block calls `keep()`, so a change that does
    not work never leaves the game broken."""
    before = {path: path.read_bytes() if path.is_file() else None for path in paths}
    undo = Undo()
    try:
        yield undo
    finally:
        if not undo.kept:
            for path, content in before.items():
                if content is None:
                    path.unlink(missing_ok=True)
                else:
                    path.write_bytes(content)
