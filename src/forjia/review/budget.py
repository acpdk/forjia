"""`forjia budget`: triangles, texture memory and build size against game.yaml budgets."""

from __future__ import annotations

from pathlib import Path

from forjia.assets import gltf, png
from forjia.envelope import BadInput, Envelope, checked
from forjia.locations import find_project
from forjia.project.game_file import load_game_or_empty

SKIPPED_DIRS = {".git", ".forjia", ".godot", "Library", "Intermediate", "Saved", "node_modules"}
BUILD_DIRS = ("build", "builds", "Build", "Builds", "export")
TOP_N = 10
BYTES_PER_MB = 1024**2


def _files(root: Path, suffixes: tuple[str, ...]) -> list[Path]:
    return [p for p in root.rglob("*") if p.suffix.lower() in suffixes
            and not SKIPPED_DIRS.intersection(p.relative_to(root).parts)]


def _build_size_mb(root: Path, build: str | None) -> float | None:
    folder = Path(build) if build else next((root / d for d in BUILD_DIRS
                                             if (root / d).is_dir()), None)
    if folder is None or not folder.exists():
        return None
    files = [folder] if folder.is_file() else [p for p in folder.rglob("*") if p.is_file()]
    return round(sum(p.stat().st_size for p in files) / BYTES_PER_MB, 1)


def budget(path: str | None = None, build: str | None = None) -> Envelope:
    root = Path(path) if path else (find_project() or Path.cwd())
    if not root.is_dir():
        raise BadInput(f"Not a folder: {root}")
    budgets = load_game_or_empty().get("budgets") or {}
    meshes = sorted(((gltf.analyse(p)["triangles"], p) for p in _files(root, (".glb", ".gltf"))),
                    reverse=True)
    textures = [(png.analyse(p)["memory_mb_uncompressed"], p) for p in _files(root, (".png",))]
    texture_mb = round(sum(mb for mb, _ in textures), 1)
    build_mb = _build_size_mb(root, build)
    problems = []
    if "texture_memory_mb" in budgets and texture_mb > budgets["texture_memory_mb"]:
        problems.append(f"textures use {texture_mb} MB uncompressed, budget "
                        f"{budgets['texture_memory_mb']} MB")
    if build_mb is not None and "build_size_mb" in budgets and build_mb > budgets["build_size_mb"]:
        problems.append(f"build is {build_mb} MB, budget {budgets['build_size_mb']} MB")
    tri_limits = {k: v for k, v in budgets.items() if k.startswith("triangles")}
    largest = max(tri_limits.values(), default=None)
    problems += [f"{p.name}: {tris} triangles exceed the largest triangle budget {largest:g}"
                 for tris, p in meshes if largest is not None and tris > largest]
    data = {"root": str(root), "budgets": budgets,
            "triangles_total": sum(t for t, _ in meshes),
            "heaviest_meshes": [{"path": str(p), "triangles": t} for t, p in meshes[:TOP_N]],
            "texture_memory_mb_uncompressed": texture_mb, "build_size_mb": build_mb}
    warnings = [] if budgets else ["game.yaml has no budgets; only totals are reported."]
    return checked(problems, "Within budget.", f"{len(problems)} budget problem(s).", data,
                   warnings)
