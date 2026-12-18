"""Read glTF 2.0 (.gltf / .glb) with the standard library and report what a budget needs."""

from __future__ import annotations

import json
import struct
from pathlib import Path

from forjia.envelope import BadInput

GLB_MAGIC = b"glTF"
CHUNK_JSON = 0x4E4F534A
CHUNK_BIN = 0x004E4942
HEADER = struct.Struct("<4sII")
CHUNK_HEADER = struct.Struct("<II")
MODE_TRIANGLES, MODE_STRIP, MODE_FAN = 4, 5, 6
LARGE_EXTENT_M = 1000.0
SMALL_EXTENT_M = 0.01
SCALE_TOLERANCE = 1e-4
QUANTIZATION = "KHR_mesh_quantization"
# Normalised integer accessors keep raw min/max; divide by the type's largest value (glTF 2.0
# spec, "Animations" and KHR_mesh_quantization: byte 127, ubyte 255, short 32767, ushort 65535).
NORMALIZED_MAX = {5120: 127.0, 5121: 255.0, 5122: 32767.0, 5123: 65535.0}


def read_document(path: Path) -> dict:
    raw = path.read_bytes()
    if path.suffix.lower() == ".glb" or raw[:4] == GLB_MAGIC:
        return _read_glb(raw, path)
    try:
        return json.loads(raw.decode("utf-8"))
    except (UnicodeDecodeError, json.JSONDecodeError) as exc:
        raise BadInput(f"{path.name} is not valid glTF JSON: {exc}") from exc


def _read_glb(raw: bytes, path: Path) -> dict:
    if len(raw) < HEADER.size + CHUNK_HEADER.size:
        raise BadInput(f"{path.name} is too short to be a GLB file.")
    magic, version, length = HEADER.unpack_from(raw, 0)
    if magic != GLB_MAGIC or version != 2:
        raise BadInput(f"{path.name} is not a glTF 2.0 binary (magic {magic!r}, v{version}).")
    chunk_length, chunk_type = CHUNK_HEADER.unpack_from(raw, HEADER.size)
    if chunk_type != CHUNK_JSON:
        raise BadInput(f"{path.name}: first GLB chunk is not JSON.")
    start = HEADER.size + CHUNK_HEADER.size
    document = json.loads(raw[start:start + chunk_length].decode("utf-8"))
    document["_glb_length"] = length
    return document


def primitive_triangles(document: dict, primitive: dict) -> int:
    accessors = document.get("accessors", [])
    mode = primitive.get("mode", MODE_TRIANGLES)
    if "indices" in primitive:
        count = accessors[primitive["indices"]]["count"]
    elif "POSITION" in primitive.get("attributes", {}):
        count = accessors[primitive["attributes"]["POSITION"]]["count"]
    else:
        return 0
    if mode == MODE_TRIANGLES:
        return count // 3
    if mode in (MODE_STRIP, MODE_FAN):
        return max(count - 2, 0)
    return 0


def mesh_triangles(document: dict) -> list[int]:
    return [sum(primitive_triangles(document, p) for p in mesh.get("primitives", []))
            for mesh in document.get("meshes", [])]


def _node_instances(document: dict) -> list[tuple[int, list[float], list[float]]]:
    """(mesh index, accumulated scale, accumulated translation) for each mesh node in the scene.

    Rotation is ignored, so the bounds are an approximation good enough to catch unit errors.
    """
    nodes = document.get("nodes", [])
    scenes = document.get("scenes", [])
    roots = scenes[document.get("scene", 0)].get("nodes", []) if scenes else range(len(nodes))
    found: list[tuple[int, list[float], list[float]]] = []
    stack = [(i, [1.0, 1.0, 1.0], [0.0, 0.0, 0.0]) for i in roots]
    while stack:
        index, scale, offset = stack.pop()
        node = nodes[index]
        local_scale = node.get("scale", [1.0, 1.0, 1.0])
        local_move = node.get("translation", [0.0, 0.0, 0.0])
        world_scale = [s * ls for s, ls in zip(scale, local_scale)]
        world_move = [o + s * lm for o, s, lm in zip(offset, scale, local_move)]
        if "mesh" in node:
            found.append((node["mesh"], world_scale, world_move))
        stack.extend((child, world_scale, world_move) for child in node.get("children", []))
    return found


def _bounds(document: dict, instances) -> tuple[list[float], list[float]] | None:
    accessors = document.get("accessors", [])
    low, high = [float("inf")] * 3, [float("-inf")] * 3
    for mesh_index, scale, move in instances:
        for primitive in document["meshes"][mesh_index].get("primitives", []):
            position = primitive.get("attributes", {}).get("POSITION")
            accessor = accessors[position] if position is not None else None
            if not accessor or "min" not in accessor or "max" not in accessor:
                continue
            unit = NORMALIZED_MAX.get(accessor.get("componentType"), 1.0) \
                if accessor.get("normalized") else 1.0
            for axis in range(3):
                ends = [accessor["min"][axis] / unit * scale[axis],
                        accessor["max"][axis] / unit * scale[axis]]
                low[axis] = min(low[axis], min(ends) + move[axis])
                high[axis] = max(high[axis], max(ends) + move[axis])
    return (low, high) if low[0] != float("inf") else None


def _uv_warnings(document: dict) -> list[str]:
    warnings = []
    for mesh in document.get("meshes", []):
        for primitive in mesh.get("primitives", []):
            material = primitive.get("material")
            if material is None:
                continue
            textured = any(key.endswith("Texture") for key in
                           _flatten_keys(document.get("materials", [])[material]))
            if textured and "TEXCOORD_0" not in primitive.get("attributes", {}):
                warnings.append(f"mesh '{mesh.get('name', '?')}' uses textures but has no UVs")
    return warnings


def _flatten_keys(value) -> list[str]:
    if isinstance(value, dict):
        return list(value) + [k for v in value.values() for k in _flatten_keys(v)]
    return []


def analyse(path: Path) -> dict:
    document = read_document(path)
    per_mesh = mesh_triangles(document)
    instances = _node_instances(document)
    scene_tris = sum(per_mesh[m] for m, _, _ in instances) if instances else sum(per_mesh)
    warnings = _uv_warnings(document)
    quantized = QUANTIZATION in document.get("extensionsUsed", [])
    for node in [] if quantized else document.get("nodes", []):  # quantizers scale nodes
        scale = node.get("scale")
        if scale and any(abs(s - 1.0) > SCALE_TOLERANCE for s in scale):
            warnings.append(f"node '{node.get('name', '?')}' has unapplied scale {scale}")
    bounds = _bounds(document, instances)
    size = [round(h - lo, 4) for lo, h in zip(*bounds)] if bounds else None
    if size and max(size) > LARGE_EXTENT_M:
        warnings.append(f"largest extent is {max(size)} m: exported in centimetres or wrong scale?")
    if size and 0 < max(size) < SMALL_EXTENT_M:
        warnings.append(f"largest extent is {max(size)} m: model is tiny, check export units")
    images = document.get("images", [])
    draw_calls = [len(mesh.get("primitives", [])) for mesh in document.get("meshes", [])]
    return {
        "kind": "mesh", "format": "glb" if "_glb_length" in document else "gltf",
        "triangles": scene_tris, "meshes": len(per_mesh), "mesh_triangles": per_mesh,
        "materials": len(document.get("materials", [])), "images": len(images),
        "textures": len(document.get("textures", [])), "nodes": len(document.get("nodes", [])),
        "animations": len(document.get("animations", [])), "skins": len(document.get("skins", [])),
        "size_m": size, "warnings": warnings,
        "primitives_per_mesh": draw_calls,
        "extensions_used": sorted(document.get("extensionsUsed", [])),
        "image_types": sorted({image.get("mimeType", Path(image.get("uri", "")).suffix.lstrip("."))
                               for image in images} - {""}),
    }
