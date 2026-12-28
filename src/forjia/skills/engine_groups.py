"""Which skills belong to one engine, so the ones of an engine nobody asked for stay unloaded.

three.js makes the quick prototypes, before a game has an engine, so its skills are always listed.
The skills of the other engines stay in the source folder: `forjia skills path NAME` and the MCP
tool `skill_read` reach them when a game uses that engine or the person asks for it.
"""

from __future__ import annotations

from collections.abc import Iterable

from forjia.envelope import BadInput

ALWAYS_LISTED = "threejs"
ON_DEMAND = ("godot", "unity", "unreal", "o3de", "cryengine", "forjia")


def engine_of(skill: str) -> str | None:
    """The on-demand engine a skill belongs to; None for a skill that is always listed."""
    return next((engine for engine in ON_DEMAND
                 if skill == f"engine-{engine}" or skill.startswith(f"{engine}-")), None)


def parse(value: str | None) -> set[str] | None:
    """`godot,unity`, `all` or `none` from the command line; None when it was not given."""
    if value is None:
        return None
    names = {part.strip().lower() for part in value.split(",") if part.strip()}
    if names == {"all"}:
        return set(ON_DEMAND)
    if names == {"none"}:
        return set()
    names.discard(ALWAYS_LISTED)
    unknown = names - set(ON_DEMAND)
    if unknown:
        raise BadInput(f"Unknown engine {', '.join(sorted(unknown))}; use all, none or a comma "
                       f"list of {', '.join(ON_DEMAND)}.")
    return names


def listed(skill: str, engines: Iterable[str]) -> bool:
    engine = engine_of(skill)
    return engine is None or engine in engines
