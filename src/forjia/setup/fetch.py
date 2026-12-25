"""Setup actions that need no editor window: unpack tool archives, add Godot add-ons and export
templates, enable Unreal plugins. `forjia setup apply --yes` runs them; tests pass a fake opener.

Downloads use the standard library (urllib honours HTTPS_PROXY). Archives are zip or tar.
"""

from __future__ import annotations

import hashlib
import io
import json
import re
import shutil
import tarfile
import tempfile
import zipfile
from collections.abc import Callable
from pathlib import Path, PurePosixPath
from urllib.request import Request, urlopen

from forjia.env.system import os_name

DOWNLOAD_TIMEOUT_S = 600
TOOLS_HOME = Path.home() / ".forjia" / "tools"
USER_AGENT = "forjia-setup"
Opener = Callable[[str], bytes]


def http_get(url: str) -> bytes:
    request = Request(url, headers={"User-Agent": USER_AGENT})
    with urlopen(request, timeout=DOWNLOAD_TIMEOUT_S) as response:
        return response.read()


def _safe_members(names: list[str]) -> None:
    for name in names:
        path = PurePosixPath(name.replace("\\", "/"))
        if path.is_absolute() or ".." in path.parts:
            raise ValueError(f"archive entry escapes its folder: {name}")


def unpack(data: bytes, target: Path) -> None:
    """Unpack a zip or tar archive into target, refusing entries that leave it."""
    target.mkdir(parents=True, exist_ok=True)
    if zipfile.is_zipfile(io.BytesIO(data)):
        with zipfile.ZipFile(io.BytesIO(data)) as archive:
            _safe_members(archive.namelist())
            archive.extractall(target)
        return
    with tarfile.open(fileobj=io.BytesIO(data)) as archive:
        _safe_members(archive.getnames())
        try:
            archive.extractall(target, filter="data")
        except TypeError:  # Python before 3.10.12 has no extraction filters; names were checked
            archive.extractall(target)


def latest_asset(repo: str, pattern: str, opener: Opener = http_get) -> str:
    """Download URL of the newest release asset of a public GitHub repository matching pattern."""
    release = json.loads(opener(f"https://api.github.com/repos/{repo}/releases/latest"))
    for asset in release.get("assets", []):
        if re.search(pattern, asset.get("name", "")):
            return asset["browser_download_url"]
    raise ValueError(f"no asset of {repo} {release.get('tag_name', '')} matches {pattern!r}")


def install_tool(tool: str, source: dict | str, opener: Opener = http_get,
                 home: Path = TOOLS_HOME) -> Path:
    """Put an `archive` URL, a `github` release asset or a pinned `binary` into home/<tool>/."""
    if isinstance(source, dict) and "sha256" in source:
        return install_binary(tool, source, opener, home)
    url = source if isinstance(source, str) else latest_asset(source["repo"], source["asset"],
                                                               opener)
    target = home / tool
    if target.exists():
        shutil.rmtree(target)
    unpack(opener(url), target)
    for path in target.rglob("*"):
        if path.is_file() and os_name() != "windows" and not path.suffix:
            path.chmod(path.stat().st_mode | 0o111)  # unpacked binaries lose their mode in zips
    return target


def install_binary(tool: str, source: dict, opener: Opener = http_get,
                   home: Path = TOOLS_HOME) -> Path:
    """Save one program as home/<tool>/<tool>[.exe], only when its SHA-256 is the pinned one."""
    data = opener(source["url"])
    if hashlib.sha256(data).hexdigest() != source["sha256"]:
        raise ValueError(f"{source['url']} does not match its pinned SHA-256; nothing installed")
    target = home / tool
    target.mkdir(parents=True, exist_ok=True)
    program = target / (f"{tool}.exe" if source["url"].endswith(".exe") else tool)
    program.write_bytes(data)
    program.chmod(program.stat().st_mode | 0o111)
    return target


def enable_godot_plugin(project_file: Path, addon: str) -> None:
    """Add res://addons/<addon>/plugin.cfg to [editor_plugins] enabled in project.godot."""
    text = project_file.read_text(encoding="utf-8")
    entry = f'"res://addons/{addon}/plugin.cfg"'
    if entry in text:
        return
    match = re.search(r"^enabled=PackedStringArray\((.*)\)$", text, re.M)
    if match:
        items = ", ".join(i for i in (match.group(1).strip(), entry) if i)
        text = text[:match.start()] + f"enabled=PackedStringArray({items})" + text[match.end():]
    else:
        text = text.rstrip("\n") + f"\n\n[editor_plugins]\n\nenabled=PackedStringArray({entry})\n"
    project_file.write_text(text, encoding="utf-8")


def godot_addon(project: Path, repo: str, addon: str, opener: Opener = http_get) -> Path:
    """Copy addons/<addon>/ from the latest release of repo into the project and enable it."""
    project_file = project / "project.godot"
    if not project_file.is_file():
        raise ValueError(f"no project.godot in {project}")
    release = json.loads(opener(f"https://api.github.com/repos/{repo}/releases/latest"))
    with tempfile.TemporaryDirectory() as scratch:
        unpack(opener(release["zipball_url"]), Path(scratch))
        found = sorted(Path(scratch).glob(f"*/addons/{addon}")) + \
            sorted(Path(scratch).glob(f"addons/{addon}"))
        if not found:
            raise ValueError(f"{repo} {release.get('tag_name', '')} has no addons/{addon}")
        target = project / "addons" / addon
        if target.exists():
            shutil.rmtree(target)
        shutil.copytree(found[0], target)
    if (target / "plugin.cfg").is_file():
        enable_godot_plugin(project_file, addon)
    return target


def templates_dir(version: str) -> Path:
    """Godot's export templates folder for a version such as 4.3.stable."""
    if os_name() == "windows":
        base = Path.home() / "AppData" / "Roaming" / "Godot"
    elif os_name() == "macos":
        base = Path.home() / "Library" / "Application Support" / "Godot"
    else:
        base = Path.home() / ".local" / "share" / "godot"
    return base / "export_templates" / version


def godot_version(output: str) -> tuple[str, str]:
    """Templates folder and release tag from `godot --version` output: 4.3.stable.official.x
    gives ('4.3.stable', '4.3-stable'); a .NET build gives ('4.3.stable.mono', '4.3-stable')."""
    match = re.search(r"(\d+\.\d+(?:\.\d+)?)\.([a-z]+\d*)(\.mono)?", output)
    if not match:
        raise ValueError(f"cannot read a Godot version from {output.strip()!r}")
    number, status, mono = match.groups()
    return f"{number}.{status}{mono or ''}", f"{number}-{status}"


def godot_export_templates(version_output: str, opener: Opener = http_get,
                           target: Path | None = None) -> Path:
    folder, tag = godot_version(version_output)
    name = "mono_" if folder.endswith(".mono") else ""
    url = (f"https://github.com/godotengine/godot/releases/download/{tag}/"
           f"Godot_v{tag}_{name}export_templates.tpz")
    target = target or templates_dir(folder)
    with tempfile.TemporaryDirectory() as scratch:
        unpack(opener(url), Path(scratch))
        source = Path(scratch) / "templates"
        if not source.is_dir():
            raise ValueError(f"{url} has no templates/ folder")
        target.mkdir(parents=True, exist_ok=True)
        for item in source.iterdir():
            shutil.move(str(item), target / item.name)
    return target


def unreal_plugin(project: Path, plugin: str) -> Path:
    """Enable a plugin in the project's .uproject descriptor."""
    found = [project] if project.suffix == ".uproject" else sorted(project.glob("*.uproject"))
    if not found:
        raise ValueError(f"no .uproject in {project}")
    data = json.loads(found[0].read_text(encoding="utf-8"))
    plugins = data.setdefault("Plugins", [])
    entry = next((p for p in plugins if p.get("Name") == plugin), None)
    if entry is None:
        plugins.append({"Name": plugin, "Enabled": True})
    else:
        entry["Enabled"] = True
    found[0].write_text(json.dumps(data, indent="\t") + "\n", encoding="utf-8")
    return found[0]
