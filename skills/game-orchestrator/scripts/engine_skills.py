"""What the engine, the look and the stores of a brief change in a plan: the skills each
{placeholder} of the plan template stands for, and the real paths behind the owned ones.

Imported by orchestrate.py; it has no command line. Python 3.10+, standard library only.
"""

from __future__ import annotations

import functools
import json
import re
from pathlib import Path

import code_gate

TABLE = Path(__file__).resolve().parents[1] / "assets" / "engine-skills.json"
# Owned paths that live at the repository root in every engine; any other owned path is game
# content and goes under the engine's content folder (asset-conventions folder layout).
PROJECT_LEVEL = ("docs/", "art-source/", "tests/", "tools/", ".github/", "build/", "store/",
                 "server/", ".forjia/", ".gitignore", ".gitattributes", "CREDITS.md",
                 "THIRD_PARTY_NOTICES.md")
# In `owns`: the engine's project files, and the files that join the features into one game (entry
# point, input map, first scene). The second are game code, so the setup task does not own them.
ENGINE_FILES = {"{settings}": "settings", "{wiring}": "wiring"}
CODERS = ("programmer", "ui")  # roles whose code may live outside the content folder


@functools.lru_cache
def table() -> dict:
    """The table, read once: callers never change it."""
    return json.loads(TABLE.read_text(encoding="utf-8"))


def pick(by_engine: dict, brief: dict) -> list[str]:
    """The entry of the brief's engine: a list, or a list per dims."""
    found = by_engine.get(brief["engine"], [])
    return found.get(brief["dims"], []) if isinstance(found, dict) else found


def store_skills(stores: dict, brief: dict) -> list[str]:
    """The publish skill of every store that sells the brief's targets."""
    return [skill for target in brief.get("targets", []) for skill in stores.get(target, [])]


def expand(skills: list[str], brief: dict, extra: dict[str, list[str]]) -> list[str]:
    """Skill names with every placeholder replaced for this brief, each name once."""
    data = table()
    engine = brief["engine"]
    values = {name: pick(by_engine, brief) for name, by_engine in data["engines"].items()}
    values |= {
        "{engine}": [f"engine-{engine}"] if engine != "other" else [],
        "{code}": code_gate.with_code_skill(values["{code}"]),
        "{test}": values["{test}"] + (["web-game-playtest"] if "web" in brief.get("targets", [])
                                      else []),
        "{art}": data["art"][brief["dims"]],
        "{rigging}": data["rigging"][brief["dims"]],
        "{look}": values["{look}"] + data["looks"].get(brief.get("style_family") or "", []),
        "{stores}": store_skills(data["stores"], brief),
        **extra,
    }
    return list(dict.fromkeys(name for skill in skills for name in values.get(skill, [skill])))


def content_root(brief: dict) -> str:
    """Folder that holds game content inside the engine project (asset-conventions)."""
    return named(table()["content"].get(brief["engine"], ""), brief)


def named(path: str, brief: dict) -> str:
    return path.replace("<Name>", "".join(w.capitalize() for w in brief["game"].split("-")))


def owned_paths(row: dict, number: str, brief: dict) -> list[str]:
    """A template task's owned paths as this engine lays them out."""
    data, engine = table(), brief["engine"]
    root, places = content_root(brief), data["places"].get(engine, {})
    code = data["code"].get(engine) if row["role"] in CODERS else None
    result = []
    for path in row["owns"]:
        if path in ENGINE_FILES:
            result += [named(p, brief) for p in data[ENGINE_FILES[path]].get(engine, [])]
        elif path.startswith(PROJECT_LEVEL):
            result.append(path)
        else:
            start = next((s for s in places if path.startswith(s)), "")
            result += [there + path[len(start):] for there in places.get(start, [root])]
            if code:
                result += code_paths(named(code, brief), path)
    return [path.replace("{n}", number) for path in result]


def code_paths(root: str, path: str) -> list[str]:
    """Where the code of an owned path goes, for an engine that keeps code apart from content."""
    if "<part>" not in root:
        return [root + path]
    part = root.replace("<part>", re.sub(r"\W+", "_", path.strip("/")))
    return [f"{part}.rs", f"{part}/"]
