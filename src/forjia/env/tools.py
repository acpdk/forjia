"""Find tools on PATH or in their usual install folders and read their versions."""

from __future__ import annotations

import glob
import os
import re
from concurrent.futures import ThreadPoolExecutor
from functools import cache
from pathlib import Path

from forjia.env.known_tools import (
    BUN_HINT,
    BUN_MINIMUM,
    BY_NAME,
    PACKAGE_MANAGERS,
    TOOLS,
    KnownTool,
)
from forjia.env.system import os_name
from forjia.envelope import ToolMissing
from forjia.proc import env_override, run, which

VERSION_TIMEOUT_S = 15
VERSION_RE = re.compile(r"(\d+\.\d+(?:\.\d+)?)")
PATH_VERSION_RE = re.compile(r"(?:UE_|Editor/|O3DE/|Blender )(\d+\.\d+[\w.]*)")
MAX_WORKERS = 8


def expand_pattern(pattern: str) -> str:
    return pattern.format(
        home=str(Path.home()),
        programfiles=os.environ.get("PROGRAMFILES", "C:/Program Files"),
        localappdata=os.environ.get("LOCALAPPDATA", str(Path.home() / "AppData/Local")),
    )


def _glob_newest(patterns: tuple[str, ...]) -> str | None:
    matches: list[str] = []
    for pattern in patterns:
        matches.extend(m for m in glob.glob(expand_pattern(pattern)) if Path(m).is_file())
    return sorted(matches)[-1] if matches else None


@cache
def locate(name: str) -> str | None:
    """Path of a known tool: FORJIA_<NAME> override, then PATH, then install folders."""
    tool = BY_NAME[name]
    found = env_override(name) or which(*tool.executables)
    if found and _is_the_tool(tool, found):
        return found
    return _glob_newest(tool.globs.get(os_name(), ()))


def _is_the_tool(tool: KnownTool, path: str) -> bool:
    """False for another program that has the same name (only checked for tools with a marker)."""
    if not tool.marker or tool.version_args is None:
        return True
    output = run([path, *tool.version_args], timeout=VERSION_TIMEOUT_S).output
    return tool.marker in output.lower()


def require(name: str, purpose: str = "") -> str:
    path = locate(name)
    if not path:
        raise ToolMissing(name, BY_NAME[name].install_hint, purpose)
    return path


def _version(tool: KnownTool, path: str) -> str | None:
    from_path = PATH_VERSION_RE.search(path.replace("\\", "/"))
    if tool.version_args is None:
        return from_path.group(1) if from_path else None
    result = run([path, *tool.version_args], timeout=VERSION_TIMEOUT_S)
    match = VERSION_RE.search(result.output) if not result.timed_out else None
    if match:
        return match.group(1)
    return from_path.group(1) if from_path else None


def require_bun(purpose: str, then: str = "") -> str:
    """Bun, new enough to drive a browser on every system; `then` ends the install hint."""
    path, hint = locate("bun"), BUN_HINT + then
    if not path:
        raise ToolMissing("bun", hint, purpose)
    version = _version(BY_NAME["bun"], path)
    if version and tuple(int(n) for n in version.split(".")[:2]) < BUN_MINIMUM:
        raise ToolMissing(f"bun {BUN_MINIMUM[0]}.{BUN_MINIMUM[1]} or newer", hint,
                          f"{purpose} (this one is {version}; `bun upgrade` updates it)")
    return path


def probe(tool: KnownTool) -> dict:
    path = locate(tool.name)
    if not path:
        return {"name": tool.name, "found": False, "install": tool.install_hint}
    return {"name": tool.name, "found": True, "path": path, "version": _version(tool, path)}


def detect_all() -> list[dict]:
    with ThreadPoolExecutor(max_workers=MAX_WORKERS) as pool:
        return list(pool.map(probe, TOOLS))


def package_managers() -> list[str]:
    return [name for name in PACKAGE_MANAGERS if which(name)]
