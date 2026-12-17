"""Report on every mesh (or one collection): triangles, n-gons, non-manifold edges, UV overlap,
unapplied scale and texel density.

Usage: blender --background file.blend --python mesh_report.py --
       [--collection NAME] [--texture-size 2048] [--uv-grid 256]

Modifiers are applied (evaluated mesh). UV overlap is estimated by rasterising UV triangles on a
grid: the share of covered cells hit by more than one face. Texel density is in pixels per metre
for the given texture size. Tested with the bpy 5.0 module; written for Blender 4.2 and later.
"""

import argparse
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import bmesh
import bpy
from forjia_bpy import emit, has_unapplied_scale, objects_in, script_args

MAX_UV_FACES = 20000
OVERLAP_WARN_RATIO = 0.02


def _inside(px, py, a, b, c) -> bool:
    def side(p1, p2):
        return (px - p2[0]) * (p1[1] - p2[1]) - (p1[0] - p2[0]) * (py - p2[1])
    d1, d2, d3 = side(a, b), side(b, c), side(c, a)
    negative = d1 < 0 or d2 < 0 or d3 < 0
    positive = d1 > 0 or d2 > 0 or d3 > 0
    return not (negative and positive)


def _rasterise(triangle, grid: int, counts: dict, face_id: int) -> None:
    xs = [p[0] * grid for p in triangle]
    ys = [p[1] * grid for p in triangle]
    scaled = list(zip(xs, ys))
    for gx in range(max(int(min(xs)), 0), min(int(max(xs)) + 1, grid)):
        for gy in range(max(int(min(ys)), 0), min(int(max(ys)) + 1, grid)):
            if _inside(gx + 0.5, gy + 0.5, *scaled):
                counts.setdefault((gx, gy), set()).add(face_id)


def uv_overlap(bm, uv_layer, grid: int) -> float | None:
    if uv_layer is None:
        return None
    counts: dict = {}
    step = max(1, len(bm.faces) // MAX_UV_FACES)
    for face in list(bm.faces)[::step]:
        uvs = [tuple(loop[uv_layer].uv) for loop in face.loops]
        for i in range(1, len(uvs) - 1):
            _rasterise((uvs[0], uvs[i], uvs[i + 1]), grid, counts, face.index)
    if not counts:
        return 0.0
    return round(sum(1 for faces in counts.values() if len(faces) > 1) / len(counts), 4)


def texel_density(bm, uv_layer, texture_size: int) -> float | None:
    if uv_layer is None:
        return None
    world_area = uv_area = 0.0
    for face in bm.faces:
        world_area += face.calc_area()
        uvs = [loop[uv_layer].uv for loop in face.loops]
        uv_area += abs(sum(uvs[i].x * uvs[i - 1].y - uvs[i - 1].x * uvs[i].y
                           for i in range(len(uvs)))) / 2
    if world_area <= 0:
        return None
    return round(math.sqrt(uv_area / world_area) * texture_size, 1)


def report_object(obj, depsgraph, texture_size: int, grid: int) -> dict:
    bm = bmesh.new()
    bm.from_object(obj, depsgraph)
    bm.transform(obj.matrix_world)
    bm.faces.ensure_lookup_table()
    uv_layer = bm.loops.layers.uv.active
    entry = {
        "name": obj.name,
        "triangles": sum(len(f.verts) - 2 for f in bm.faces),
        "ngons": sum(1 for f in bm.faces if len(f.verts) > 4),
        "boundary_edges": sum(1 for e in bm.edges if e.is_boundary),
        "non_manifold_edges": sum(1 for e in bm.edges if not e.is_manifold and not e.is_boundary),
        "has_uvs": uv_layer is not None,
        "uv_overlap_ratio": uv_overlap(bm, uv_layer, grid),
        "texel_density_px_per_m": texel_density(bm, uv_layer, texture_size),
        "unapplied_scale": has_unapplied_scale(obj),
        "materials": [slot.material.name for slot in obj.material_slots if slot.material],
    }
    bm.free()
    return entry


def warnings_for(entry: dict) -> list:
    name, out = entry["name"], []
    if entry["ngons"]:
        out.append(f"'{name}': {entry['ngons']} n-gons (triangulate or fix before export)")
    if entry["non_manifold_edges"]:
        out.append(f"'{name}': {entry['non_manifold_edges']} non-manifold edges")
    if not entry["has_uvs"]:
        out.append(f"'{name}': no UV map")
    elif (entry["uv_overlap_ratio"] or 0) > OVERLAP_WARN_RATIO:
        out.append(f"'{name}': {entry['uv_overlap_ratio']:.0%} of UV area overlaps "
                   "(fine only for mirrored or tiled parts; lightmap UVs must not overlap)")
    if entry["unapplied_scale"]:
        out.append(f"'{name}': unapplied object scale")
    return out


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--collection")
    parser.add_argument("--texture-size", type=int, default=2048)
    parser.add_argument("--uv-grid", type=int, default=256)
    args = script_args(parser)
    depsgraph = bpy.context.evaluated_depsgraph_get()
    objects = objects_in(args.collection)
    entries = [report_object(o, depsgraph, args.texture_size, args.uv_grid) for o in objects]
    warnings = [w for e in entries for w in warnings_for(e)]
    total = sum(e["triangles"] for e in entries)
    emit({"summary": f"{len(entries)} meshes, {total} triangles, {len(warnings)} warnings.",
          "triangles": total, "meshes": entries, "texture_size": args.texture_size,
          "warnings": warnings})


main()
