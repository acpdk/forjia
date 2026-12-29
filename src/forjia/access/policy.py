"""What ForjIA may do on this computer, in one game or with one site.

Everything is allowed until the person denies it, because every operation is a fixed one: none runs
a command or opens an address that an agent wrote. The answers live in the person's folder and never
in the game, so a game that somebody downloads cannot give itself a permission.
"""

from __future__ import annotations

import json
from pathlib import Path

from forjia.envelope import BadInput, ForjiaError
from forjia.locations import find_project, forjia_home

CAPABILITIES = {
    "network": "search and download assets from the banks ForjIA knows",
    "graphics": "test the graphics card and read how busy the computer is",
    "run": "start a game or its engine: run, capture, measure, profile, record, test and the bot",
    "blender": "run Blender with the scripts of ForjIA",
}
DOMAIN = "domain:"


class Denied(ForjiaError):
    def __init__(self, what: str, where: str):
        place, flag = (("on this computer", "") if where == "computer"
                       else ("in this game", " --project ."))
        super().__init__(
            f"The person does not allow '{what}' {place}.",
            {"denied": what, "where": where},
            next=f"Ask the person. Only they undo it, in their own terminal: "
                 f"forjia access allow {what}{flag}")


def policy_file() -> Path:
    return forjia_home() / "access.json"


def load() -> dict:
    path = policy_file()
    if not path.is_file():
        return {"denied": [], "projects": {}}
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
        denied, projects = data["denied"], data["projects"]
        if not all(isinstance(it, list) for it in (denied, *projects.values())):
            raise TypeError("a list was expected")
        return {"denied": denied, "projects": projects}
    except (OSError, ValueError, KeyError, TypeError, AttributeError) as exc:
        # Closed, not open: what the person denied can no longer be read.
        raise ForjiaError(f"{path} cannot be read ({type(exc).__name__}), so nothing it may deny "
                          "is done.", next="The person corrects or deletes that file.") from exc


def save(data: dict) -> None:
    path = policy_file()
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = path.with_suffix(".tmp")
    temporary.write_text(json.dumps(data, indent=2), encoding="utf-8")
    temporary.replace(path)


def checked_name(what: str) -> str:
    """A capability, or `domain:` and a site."""
    name = what.strip().lower()
    host = name.removeprefix(DOMAIN)
    if name in CAPABILITIES or (name != host and host.replace("-", "").replace(".", "").isalnum()):
        return name
    raise BadInput(f"'{what}' is not something to allow or deny.",
                   {"known": [*CAPABILITIES, "domain:<site>"]})


def denials(project: str | Path | None = None) -> dict[str, str]:
    """What is denied, and whether on the whole computer or in this game."""
    data = load()
    root = Path(project).resolve() if project else find_project()
    found = {}
    # A folder inside of a game that the person limited is limited too.
    for folder, names in data["projects"].items():
        if root and root.is_relative_to(folder):
            found.update(dict.fromkeys(names, "project"))
    return {**found, **dict.fromkeys(data["denied"], "computer")}


def require(what: str, project: str | Path | None = None) -> None:
    where = denials(project).get(what)
    if where:
        raise Denied(what, where)


def denied_sites(project: str | Path | None = None) -> list[str]:
    return sorted(name.removeprefix(DOMAIN) for name in denials(project)
                  if name.startswith(DOMAIN))
