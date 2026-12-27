"""Names, paths and JSON files of a three.js project, and the check of an imported asset."""

from __future__ import annotations

import json
import re
from pathlib import Path

from forjia.envelope import BadInput

# Versions for new projects (npm registry, 2026-12-18); existing projects keep package.json.
THREE_VERSION = "0.187.0"
DEV_PACKAGES = {"vite": "^8.4.4", "vitest": "^5.1.2", "playwright": "^1.66.1"}
NAME_RE = re.compile(r"^[A-Za-z0-9][A-Za-z0-9_-]*$")

# A scene or script name may hold folders: `test/greybox`.
NAMED_FILE_RE = re.compile(r"^[A-Za-z0-9][A-Za-z0-9_-]*(/[A-Za-z0-9][A-Za-z0-9_-]*)*$")


def write_json(path: Path, data) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, indent=2) + "\n", encoding="utf-8")


def read_json(path: Path) -> dict:
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError) as exc:
        raise BadInput(f"Cannot read {path.name}: {exc}") from exc


def three_version(raw: str | None) -> str:
    if not raw:
        return THREE_VERSION
    match = re.fullmatch(r"(?:r|0\.)?(\d{3})(?:\.(\d+))?", raw.strip())
    if not match:
        raise BadInput("--version for three.js looks like r187, 187 or 0.187.0.")
    return f"0.{match.group(1)}.{match.group(2) or 0}"


def package_name(name: str) -> str:
    slug = re.sub(r"[^a-z0-9-]+", "-", name.lower()).strip("-")
    return slug or "game"


def checked_name(name: str, flag: str) -> str:
    if not NAME_RE.match(name):
        raise BadInput(f"{flag} {name!r}: use letters, digits, - and _ only.")
    return name


def named_file(project: Path, raw: str, folder: str, suffix: str, flag: str) -> Path:
    """The file of a scene or a script. `level-01` and `test/greybox` are in src/<folder>/; a path
    from src/ (`src/levels/level-01/main.json`) or the name the runtime gives such a file
    (`levels/level-01/main`) is in the folder of its feature."""
    name = raw.replace("\\", "/").removesuffix(suffix)
    if not NAMED_FILE_RE.match(name):
        raise BadInput(f"{flag} {raw!r}: use letters, digits, - and _, with / between folders.")
    src, home = project / "src", project / "src" / folder
    if name.startswith("src/"):
        path = project / f"{name}{suffix}"
        if not is_game_folder(project, path):
            raise BadInput("src/forjia/ belongs to forjia; use another folder of src/.")
        return path
    name = name.removeprefix(f"{folder}/")
    in_feature = src / f"{name}{suffix}"
    wanted = home / f"{name}{suffix}"
    return in_feature if "/" in name and in_feature.is_file() and not wanted.exists() else wanted


def file_name(project: Path, path: Path, folder: str) -> str:
    """The name the runtime opens it by: from src/<folder>/, else from src/."""
    src = project / "src"
    base = src / folder if path.is_relative_to(src / folder) else src
    return path.relative_to(base).with_suffix("").as_posix()


def scene_files(project: Path) -> list[Path]:
    """The scenes of src/scenes/ and of every feature folder, as the runtime finds them."""
    src = project / "src"
    found = [f for f in src.rglob("*.json") if not f.is_relative_to(src / "assets")]
    return [f for f in found if f.is_relative_to(src / "scenes") or "nodes" in read_json(f)]


def is_game_folder(project: Path, path: Path) -> bool:
    src = project / "src"
    return path.is_relative_to(src) and not path.is_relative_to(src / "forjia")


def path_inside(project: Path, raw: str) -> Path:
    path = Path(raw)
    path = (path if path.is_absolute() else project / path).resolve()
    if not path.is_relative_to(project.resolve()):
        raise BadInput(f"{raw} points outside the project.")
    return path


def asset_problems(path: Path) -> list[str]:
    suffix = path.suffix.lower()
    if suffix in (".glb", ".gltf"):
        from forjia.assets.gltf import read_document

        try:
            document = read_document(path)
        except BadInput as exc:
            return [str(exc.args[0])]
        version = (document.get("asset") or {}).get("version")
        return [] if version == "2.0" else [f"glTF asset.version is {version!r}, not 2.0"]
    head = path.read_bytes()[:12]
    signatures = {".png": [b"\x89PNG"], ".jpg": [b"\xff\xd8"], ".jpeg": [b"\xff\xd8"],
                  ".webp": [b"RIFF"], ".ktx2": [b"\xabKTX 20"], ".ogg": [b"OggS"],
                  ".wav": [b"RIFF"], ".mp3": [b"ID3", b"\xff\xfb", b"\xff\xf3", b"\xff\xf2"]}
    if not any(head.startswith(s) for s in signatures[suffix]):
        return [f"{path.name} does not look like a {suffix[1:].upper()} file"]
    return []


def gltf_resources(path: Path) -> list[Path]:
    """External buffers and images a .gltf references, so they are copied with it."""
    from forjia.assets.gltf import read_document

    document = read_document(path)
    found = []
    for item in [*document.get("buffers", []), *document.get("images", [])]:
        uri = item.get("uri")
        if not uri or uri.startswith("data:"):
            continue
        resource = (path.parent / uri).resolve()
        if not resource.is_relative_to(path.parent.resolve()) or not resource.is_file():
            raise BadInput(f"{path.name} references {uri}, which is missing or outside its "
                           "folder; export a .glb instead.")
        found.append(resource)
    return found
