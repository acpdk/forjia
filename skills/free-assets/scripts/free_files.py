"""Downloaded files: kept once in a cache of the computer, checked, unpacked and compared with those
the game has. Not a command."""

from __future__ import annotations

import hashlib
import io
import json
import os
import time
import zipfile
from pathlib import Path, PurePosixPath

from free_web import MAX_MB, Problem

CACHE_DAYS = 30  # a site can correct a file under the same address
CACHE_MAX_GB = 5
MB = 1024 * 1024
STARTS = {".glb": (b"glTF",), ".png": (b"\x89PNG",), ".jpg": (b"\xff\xd8\xff",),
          ".jpeg": (b"\xff\xd8\xff",), ".exr": (b"\x76\x2f\x31\x01",), ".hdr": (b"#?",),
          ".zip": (b"PK",), ".ogg": (b"OggS",), ".flac": (b"fLaC",), ".wav": (b"RIFF", b"RF64"),
          ".mp3": (b"ID3", b"\xff\xfb", b"\xff\xfa", b"\xff\xf3", b"\xff\xf2")}
# What a game or Blender reads. The rest of an archive stays in it.
KEPT = {*STARTS, ".gltf", ".bin", ".webp", ".tga", ".tif", ".tiff", ".ktx2", ".fbx", ".obj", ".mtl",
        ".usda", ".usdc", ".usdz", ".mtlx", ".txt"} - {".zip"}


def check_kind(name: str, data: bytes) -> None:
    """A site that is down or wants a login answers with a page, under the name of the file."""
    suffix = PurePosixPath(name).suffix.lower()
    right = True
    if suffix in STARTS:
        right = data.startswith(STARTS[suffix])
    elif suffix == ".gltf":
        try:
            right = isinstance(json.loads(data), dict)
        except ValueError:
            right = False
    if not data or not right:
        raise Problem(f"{name}: what came is not a {suffix or 'file'} file ({len(data)} bytes)")


def cache_dir() -> Path:
    home = os.environ.get("FORJIA_HOME")
    return (Path(home) if home else Path.home() / ".forjia") / "cache" / "assets"


def _trim(folder: Path) -> None:
    files = sorted(((p.stat().st_mtime, p.stat().st_size, p) for p in folder.iterdir()),
                   reverse=True)
    total = 0
    for _, size, path in files:
        total += size
        if total > CACHE_MAX_GB * 1024 * MB:
            path.unlink(missing_ok=True)


def fetch(url: str, name: str, opener, md5: str | None = None,
          key: str | None = None) -> tuple[bytes, bool]:
    """The file and whether the cache had it. `key` names a file whose address changes."""
    path = cache_dir() / hashlib.sha256((key or url).encode()).hexdigest()
    if path.is_file():
        data = path.read_bytes()
        fresh = time.time() - path.stat().st_mtime < CACHE_DAYS * 86400
        if hashlib.md5(data).hexdigest() == md5 if md5 else fresh:
            return data, True
    data = opener(url)
    check_kind(name, data)
    if md5 and hashlib.md5(data).hexdigest() != md5:
        raise Problem(f"{name}: what came is not the file its source lists (md5 differs); "
                      "try again")
    try:
        path.parent.mkdir(parents=True, exist_ok=True)
        temporary = path.with_suffix(f".{os.getpid()}")
        temporary.write_bytes(data)
        temporary.replace(path)
        _trim(path.parent)
    except OSError:
        pass  # a full or read-only disk loses the cache, not the asset
    return data, False


def unpack(data: bytes, archive_name: str) -> list[tuple[str, bytes]]:
    """The files of a ZIP that a game or Blender reads; none may leave its folder."""
    files, total = [], 0
    try:
        with zipfile.ZipFile(io.BytesIO(data)) as archive:
            for info in archive.infolist():
                path = PurePosixPath(info.filename.replace("\\", "/"))
                if path.is_absolute() or ".." in path.parts or ":" in info.filename:
                    raise Problem(f"refusing a file outside the asset's folder: {info.filename}")
                if info.is_dir() or path.suffix.lower() not in KEPT:
                    continue
                total += info.file_size
                if total > 2 * MAX_MB * MB:
                    raise Problem(f"{archive_name} unpacks to over {2 * MAX_MB} MB")
                files.append((str(path), archive.read(info)))
                check_kind(*files[-1])
    except (zipfile.BadZipFile, NotImplementedError, RuntimeError) as exc:
        raise Problem(f"{archive_name} cannot be unpacked: {exc}") from exc
    if not files:
        raise Problem(f"{archive_name} holds no file that a game reads")
    return files


def same_files(root: Path, folder: Path, files: list[tuple[str, bytes]]) -> list[str]:
    """Files under `root`, outside `folder`, that are equal to one of these."""
    sizes: dict[int, list[bytes]] = {}
    for _, data in files:
        sizes.setdefault(len(data), []).append(data)
    return sorted(str(path) for path in (root.rglob("*") if root.is_dir() else [])
                  if path.is_file() and folder not in path.parents
                  and path.stat().st_size in sizes
                  and path.read_bytes() in sizes[path.stat().st_size])
