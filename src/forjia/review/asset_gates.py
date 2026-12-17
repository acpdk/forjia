"""Mesh and texture gates: the asset reports turned into pass/fail checks against budgets."""

from __future__ import annotations

from pathlib import Path

from forjia.assets import gltf, png
from forjia.assets.check import expand_paths
from forjia.blender.runner import run_script
from forjia.envelope import BadInput, Envelope, checked
from forjia.project.game_file import load_game_or_empty

MAX_UV_OVERLAP = 0.02
DEFAULT_MAX_TEXTURE_PX = 4096


def _budget(key: str | None) -> tuple[str | None, float | None]:
    budgets = load_game_or_empty().get("budgets") or {}
    if key and key not in budgets:
        raise BadInput(f"Budget '{key}' is not in game.yaml.", {"budgets": budgets})
    return key, budgets.get(key) if key else None


def _blend_problems(report: dict, limit: float | None) -> list[str]:
    problems = []
    for mesh in report.get("meshes", []):
        name = mesh["name"]
        if mesh["ngons"]:
            problems.append(f"{name}: {mesh['ngons']} n-gons")
        if mesh["non_manifold_edges"]:
            problems.append(f"{name}: {mesh['non_manifold_edges']} non-manifold edges")
        if mesh["unapplied_scale"]:
            problems.append(f"{name}: unapplied scale")
        if not mesh["has_uvs"]:
            problems.append(f"{name}: no UVs")
        elif (mesh["uv_overlap_ratio"] or 0) > MAX_UV_OVERLAP:
            problems.append(f"{name}: {mesh['uv_overlap_ratio']:.0%} UV overlap")
    if limit is not None and report.get("triangles", 0) > limit:
        problems.append(f"{report['triangles']} triangles exceed the budget of {limit:g}")
    return problems


def mesh_gate(path: str, budget: str | None = None, collection: str | None = None) -> Envelope:
    key, limit = _budget(budget)
    source = Path(path)
    if source.suffix.lower() == ".blend":
        args = ["--collection", collection] if collection else []
        envelope = run_script("mesh_report", str(source), args)
        if not envelope.ok:
            return envelope
        report = envelope.data
        problems = _blend_problems(report, limit)
    elif source.suffix.lower() in (".glb", ".gltf"):
        report = gltf.analyse(source)
        problems = [w for w in report["warnings"] if "scale" in w or "extent" in w or "UV" in w]
        if limit is not None and report["triangles"] > limit:
            problems.append(f"{report['triangles']} triangles exceed {key} = {limit:g}")
    else:
        raise BadInput("The mesh gate reads .blend (through Blender) or .glb/.gltf files.")
    return checked(problems, f"{source.name} passes the mesh gate ({report['triangles']} tris).",
                   f"{source.name}: {len(problems)} mesh problem(s).",
                   {"triangles": report["triangles"], "budget": key, "limit": limit,
                    "report": report})


def texture_gate(paths: list[str], max_px: int = DEFAULT_MAX_TEXTURE_PX) -> Envelope:
    files = [f for f in expand_paths(paths) if f.suffix.lower() == ".png"]
    if not files:
        raise BadInput("No PNG textures found.")
    memory_limit = (load_game_or_empty().get("budgets") or {}).get("texture_memory_mb")
    problems, total, reports = [], 0.0, []
    for path in files:
        report = png.analyse(path)
        reports.append({"path": str(path), **report})
        total += report["memory_mb_uncompressed"]
        if not (png.is_power_of_two(report["width"]) and png.is_power_of_two(report["height"])):
            problems.append(f"{path.name}: {report['width']}x{report['height']} not a power of two")
        if max(report["width"], report["height"]) > max_px:
            problems.append(f"{path.name}: larger than {max_px} px")
    if memory_limit is not None and total > memory_limit:
        problems.append(f"{total:.0f} MB uncompressed exceeds texture_memory_mb = "
                        f"{memory_limit:g} (GPU compression divides this by 4-8)")
    return checked(problems, f"{len(files)} textures pass ({total:.0f} MB uncompressed).",
                   f"{len(problems)} texture problem(s).",
                   {"textures": reports, "memory_mb_uncompressed": round(total, 1)})
