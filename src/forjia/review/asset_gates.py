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

# Defaults when game.yaml has no budget of its own (common practice; override in budgets).
TRIANGLES_PER_ASSET = {"jam": 3000, "indie": 10000, "aa": 30000, "aaa": 100000}
MATERIALS_PER_MESH = 2          # each material is one more draw call
LOD_MIN_TRIANGLES = 500         # below this a LOD saves too little to matter
LOD_LEVELS = 2                  # LOD1 and LOD2 at least
MAX_TEXEL_DENSITY = 2048        # px/m: twice the first-person close-up default; more is unseen
TEXEL_TOLERANCE = 0.2           # ±20 % of budgets.texel_density_px_m (blender-uv-bake)
PALETTE_TEXTURE_PX = 256        # palette atlases and gradients carry no texel density
COLLISION_PREFIXES = ("UCX_", "UBX_", "UCP_", "USP_")
COLLISION_MARKS = ("-col", "-convcol", "-colonly", "-convcolonly", "_phys")
WEB_MESH_COMPRESSION = ("EXT_meshopt_compression", "KHR_draco_mesh_compression")
WEB_TEXTURE_COMPRESSION = "KHR_texture_basisu"
GODOT_LOD_NOTE = "Godot makes LODs on import: keep Meshes > Generate LODs on in the import dock"


def _budget(key: str | None) -> tuple[str | None, float | None]:
    budgets = load_game_or_empty().get("budgets") or {}
    if key and key not in budgets:
        raise BadInput(f"Budget '{key}' is not in game.yaml.", {"budgets": budgets})
    return key, budgets.get(key) if key else None


def mesh_limits(game: dict, key: str | None = None) -> dict:
    """The numbers the mesh gate holds every asset to, from game.yaml or the defaults above."""
    budgets = game.get("budgets") or {}
    info = game.get("game") or {}
    if key:
        triangles, source = budgets[key], key
    elif "triangles_asset" in budgets:
        triangles, source = budgets["triangles_asset"], "triangles_asset"
    else:
        scope = info.get("scope", "indie")
        triangles, source = TRIANGLES_PER_ASSET.get(scope, TRIANGLES_PER_ASSET["indie"]), \
            f"default for scope {scope}"
    return {
        "triangles": triangles, "triangles_source": source,
        "materials_per_mesh": budgets.get("materials_per_mesh", MATERIALS_PER_MESH),
        "lod_min_triangles": budgets.get("lod_min_triangles", LOD_MIN_TRIANGLES),
        "texel_density": budgets.get("texel_density_px_m"),
        "engine_makes_lods": (game.get("engine") or {}).get("name") == "godot",
        "web": "web" in (info.get("targets") or []) or
               (game.get("engine") or {}).get("name") == "threejs",
    }


def is_collision(name: str) -> bool:
    return name.startswith(COLLISION_PREFIXES) or any(m in name for m in COLLISION_MARKS)


def _texel_problems(mesh: dict, target: float | None) -> list[str]:
    density, size = mesh.get("texel_density_px_per_m"), mesh.get("texture_px")
    if density is None or size is None or size <= PALETTE_TEXTURE_PX:
        return []
    name = mesh["name"]
    if density > MAX_TEXEL_DENSITY:
        return [f"{name}: {density:g} px/m from a {size} px texture is more detail than the "
                f"screen shows (over {MAX_TEXEL_DENSITY} px/m): use a smaller texture"]
    if target and abs(density - target) > target * TEXEL_TOLERANCE:
        return [f"{name}: {density:g} px/m, target {target:g} ±{TEXEL_TOLERANCE:.0%}: "
                "resize the texture or scale the UV islands"]
    return []


def lod_problems(meshes: list[dict], lods: dict, limits: dict) -> list[str]:
    if limits["engine_makes_lods"]:
        return []
    problems = []
    for mesh in meshes:
        if mesh.get("lod_level", 0) or is_collision(mesh["name"]):
            continue
        base = mesh.get("lod_base", mesh["name"])
        found = [level for level in lods.get(base, [0]) if level > 0]
        if mesh["triangles"] >= limits["lod_min_triangles"] and len(found) < LOD_LEVELS:
            problems.append(f"{mesh['name']}: {mesh['triangles']} triangles and "
                            f"{len(found)} LOD level(s); make at least {LOD_LEVELS} with "
                            "create_lod.py")
    return problems


def blend_problems(report: dict, limits: dict) -> list[str]:
    problems = []
    render = [m for m in report.get("meshes", []) if not is_collision(m["name"])]
    for mesh in report.get("meshes", []):
        name = mesh["name"]
        for field, what in (("ngons", "n-gons"), ("non_manifold_edges", "non-manifold edges"),
                            ("degenerate_faces", "zero-area faces"),
                            ("loose_vertices", "loose vertices")):
            if mesh.get(field):
                problems.append(f"{name}: {mesh[field]} {what}")
        if mesh["unapplied_scale"]:
            problems.append(f"{name}: unapplied scale")
        if is_collision(name):
            continue
        if not mesh["has_uvs"]:
            problems.append(f"{name}: no UVs")
        elif (mesh["uv_overlap_ratio"] or 0) > MAX_UV_OVERLAP:
            problems.append(f"{name}: {mesh['uv_overlap_ratio']:.0%} UV overlap")
        if len(mesh.get("materials", [])) > limits["materials_per_mesh"]:
            problems.append(f"{name}: {len(mesh['materials'])} materials (one draw call each); "
                            f"limit {limits['materials_per_mesh']:g}: merge them or use a "
                            "palette atlas or trim sheet")
        if mesh.get("lod_level", 0) == 0 and mesh["triangles"] > limits["triangles"]:
            problems.append(f"{name}: {mesh['triangles']} triangles exceed "
                            f"{limits['triangles']:g} ({limits['triangles_source']})")
        problems += _texel_problems(mesh, limits["texel_density"])
    return problems + lod_problems(render, report.get("lods", {}), limits)


def gltf_problems(report: dict, limits: dict) -> list[str]:
    problems = [w for w in report["warnings"] if "scale" in w or "extent" in w or "UV" in w]
    largest = max(report["mesh_triangles"] or [0])
    if largest > limits["triangles"]:
        problems.append(f"a mesh has {largest} triangles, over {limits['triangles']:g} "
                        f"({limits['triangles_source']})")
    worst = max(report.get("primitives_per_mesh") or [0])
    if worst > limits["materials_per_mesh"]:
        problems.append(f"a mesh has {worst} primitives (one draw call each); limit "
                        f"{limits['materials_per_mesh']:g}: merge materials or use an atlas")
    if limits["web"]:
        used = set(report.get("extensions_used", []))
        if not used & set(WEB_MESH_COMPRESSION):
            problems.append("web target: geometry is not compressed; run `forjia export "
                            "--engine threejs` or gltf-transform optimize (meshopt)")
        if report.get("images") and WEB_TEXTURE_COMPRESSION not in used:
            problems.append("web target: textures are PNG/JPEG inside the glb; compress them "
                            "to KTX2 (gltf-transform optimize --texture-compress ktx2)")
    return problems


def mesh_gate(path: str, budget: str | None = None, collection: str | None = None) -> Envelope:
    key, _ = _budget(budget)
    limits = mesh_limits(load_game_or_empty(), key)
    source = Path(path)
    warnings = []
    if source.suffix.lower() == ".blend":
        args = ["--collection", collection] if collection else []
        envelope = run_script("mesh_report", str(source), args)
        if not envelope.ok:
            return envelope
        report = envelope.data
        problems = blend_problems(report, limits)
        warnings += [f"{m['name']}: {m['gpu_vertices']} GPU vertices for {m['triangles']} "
                     "triangles: many UV seams or hard edges (fine for a flat-shaded style)"
                     for m in report.get("meshes", [])
                     if m.get("gpu_vertices", 0) > 2 * max(m["triangles"], 1)]
    elif source.suffix.lower() in (".glb", ".gltf"):
        report = gltf.analyse(source)
        problems = gltf_problems(report, limits)
    else:
        raise BadInput("The mesh gate reads .blend (through Blender) or .glb/.gltf files.")
    if limits["engine_makes_lods"]:
        warnings.append(GODOT_LOD_NOTE)
    return checked(problems, f"{source.name} passes the mesh gate ({report['triangles']} tris).",
                   f"{source.name}: {len(problems)} mesh problem(s).",
                   {"triangles": report["triangles"], "budget": key, "limits": limits,
                    "report": report}, warnings)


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
