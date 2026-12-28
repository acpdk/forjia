"""Writing meshes, rigs and clips as a .glb file."""

from __future__ import annotations

import json
import struct

from model_math import add, cross, norm, sub
from model_mesh import Mesh, Rig
from model_palette import cell_uv, grid_for, palette_png

FLOAT, UBYTE, USHORT, UINT = 5126, 5121, 5123, 5125
ARRAY_BUFFER, ELEMENT_ARRAY_BUFFER = 34962, 34963
NEAREST = 9728
GLOW = 0.65            # emission of a glowing colour; below 1 the facets still read


class Builder:
    def __init__(self) -> None:
        self.blob = bytearray()
        self.views: list[dict] = []
        self.accessors: list[dict] = []

    def view(self, data: bytes, target: int | None = None) -> int:
        while len(self.blob) % 4:
            self.blob.append(0)
        entry = {"buffer": 0, "byteOffset": len(self.blob), "byteLength": len(data)}
        if target:
            entry["target"] = target
        self.blob += data
        self.views.append(entry)
        return len(self.views) - 1

    def accessor(self, values, kind: str, component: int, target=None, bounds=False,
                 normalized=False) -> int:
        width = {"SCALAR": 1, "VEC2": 2, "VEC3": 3, "VEC4": 4, "MAT4": 16}[kind]
        fmt = {FLOAT: "f", UBYTE: "B", USHORT: "H", UINT: "I"}[component]
        flat = [v for item in values for v in (item if width > 1 else (item,))]
        entry = {"bufferView": self.view(struct.pack(f"<{len(flat)}{fmt}", *flat), target),
                 "componentType": component, "count": len(values), "type": kind}
        if normalized:
            entry["normalized"] = True
        if bounds:
            columns = list(zip(*values)) if width > 1 else [values]
            entry["min"] = [min(col) for col in columns]
            entry["max"] = [max(col) for col in columns]
        self.accessors.append(entry)
        return len(self.accessors) - 1


def build_gltf(name: str, mesh: Mesh, rig: Rig | None, colours: dict, animations: dict | None,
               glow: frozenset[str] = frozenset()) -> bytes:
    """glow: colour names that light themselves (an emissive cell in a second palette)."""
    roles = list(colours)
    grid = grid_for(len(roles))
    cell = {colours[role]: cell_uv(index, grid) for index, role in
            reversed(list(enumerate(roles)))}
    lift = -min(p[1] for tri in mesh.tris for p in tri[:3])  # origin at the feet
    index_of: dict[tuple, int] = {}
    order: list[int] = []
    positions, normals, uvs, joints, weights = [], [], [], [], []
    for a, b, c, colour, wts, *given in mesh.tris:
        a, b, c = (add(p, (0, lift, 0)) for p in (a, b, c))
        face = norm(cross(sub(b, a), sub(c, a)))
        uv = cell[colour] if colour in cell else cell_uv(roles.index(colour), grid)
        for point, weight, normal in zip((a, b, c), wts, given[0] if given else (face,) * 3):
            (j0, w0), (j1, w1) = weight
            total = (w0 + w1) or 1.0
            vertex = (point, normal, uv, (j0, j1 if w1 > 0 else 0, 0, 0),
                      (w0 / total, w1 / total if w1 > 0 else 0.0, 0.0, 0.0))
            if vertex not in index_of:
                index_of[vertex] = len(positions)
                for store, value in zip((positions, normals, uvs, joints, weights), vertex):
                    store.append(value)
            order.append(index_of[vertex])
    out = Builder()
    attributes = {
        "POSITION": out.accessor(positions, "VEC3", FLOAT, ARRAY_BUFFER, bounds=True),
        "NORMAL": out.accessor(normals, "VEC3", FLOAT, ARRAY_BUFFER),
        "TEXCOORD_0": out.accessor(uvs, "VEC2", FLOAT, ARRAY_BUFFER)}
    count = len(positions)
    index_type = USHORT if count < 65536 else UINT
    indices = out.accessor(order, "SCALAR", index_type, ELEMENT_ARRAY_BUFFER)
    image_view = out.view(palette_png([colours[r] for r in roles]))
    doc: dict = {
        "asset": {"version": "2.0", "generator": "forjia model-sourcing make_model.py"},
        "scene": 0, "scenes": [{"name": name, "nodes": [0]}],
        "nodes": [{"name": name, "children": []}],
        "materials": [{"name": f"M_{name}", "pbrMetallicRoughness": {
            "baseColorTexture": {"index": 0}, "metallicFactor": 0.0, "roughnessFactor": 0.9}}],
        "textures": [{"sampler": 0, "source": 0}],
        "samplers": [{"magFilter": NEAREST, "minFilter": NEAREST}],
        "images": [{"name": f"T_{name}_palette", "bufferView": image_view,
                    "mimeType": "image/png"}],
    }
    if glow:
        lit = out.view(palette_png([colours[r] if r in glow else "#000000" for r in roles]))
        doc["images"].append({"name": f"T_{name}_glow", "bufferView": lit,
                              "mimeType": "image/png"})
        doc["textures"].append({"sampler": 0, "source": 1})
        doc["materials"][0].update({"emissiveTexture": {"index": 1},
                                    "emissiveFactor": [GLOW] * 3})
    primitive = {"attributes": attributes, "indices": indices, "material": 0}
    if rig:
        attributes["JOINTS_0"] = out.accessor(joints, "VEC4", UBYTE, ARRAY_BUFFER)
        attributes["WEIGHTS_0"] = out.accessor(weights, "VEC4", FLOAT, ARRAY_BUFFER)
    return finish_gltf(name, doc, out, [primitive], rig, animations, lift)


def finish_gltf(name: str, doc: dict, out: Builder, primitives: list, rig: Rig | None,
                animations: dict | None, lift: float, face: tuple = ((), ())) -> bytes:
    """Adds the mesh, the skeleton and its clips to a document and packs the file.

    face: primitives with morph targets, which become a mesh of their own, and the names."""
    mesh_node = {"name": f"{name}_mesh", "mesh": 0}
    if rig:
        first = len(doc["nodes"])
        world = [add(p, (0, lift, 0)) for p in rig.world]
        for index, joint_name in enumerate(rig.names):
            parent = rig.parents[index]
            local = sub(world[index], world[parent]) if parent >= 0 else world[index]
            node = {"name": joint_name, "translation": list(local)}
            doc["nodes"].append(node)
            if parent >= 0:
                doc["nodes"][first + parent].setdefault("children", []).append(first + index)
            else:
                doc["nodes"][0]["children"].append(first + index)
        inverse = [(1, 0, 0, 0, 0, 1, 0, 0, 0, 0, 1, 0, -p[0], -p[1], -p[2], 1) for p in world]
        doc["skins"] = [{"name": f"{name}_rig", "joints": list(range(first, first + len(world))),
                         "skeleton": first + rig.parents.index(-1),
                         "inverseBindMatrices": out.accessor(inverse, "MAT4", FLOAT)}]
        mesh_node["skin"] = 0
        if animations:
            doc["animations"] = animation_list(out, animations, first, rig, world)
    doc["meshes"] = [{"name": name, "primitives": primitives}]
    doc["nodes"][0]["children"].append(len(doc["nodes"]))
    doc["nodes"].append(mesh_node)
    if face[0]:
        doc["meshes"].append({"name": f"{name}_face", "primitives": list(face[0]),
                              "weights": [0.0] * len(face[1]),
                              "extras": {"targetNames": list(face[1])}})
        doc["nodes"][0]["children"].append(len(doc["nodes"]))
        doc["nodes"].append({**mesh_node, "name": f"{name}_face", "mesh": 1})
    return pack_glb(doc, out)


def pack_glb(doc: dict, out: Builder) -> bytes:
    """The bytes of a .glb file: the document, then the data the builder collected."""
    doc["accessors"], doc["bufferViews"] = out.accessors, out.views
    while len(out.blob) % 4:
        out.blob.append(0)
    doc["buffers"] = [{"byteLength": len(out.blob)}]
    text = json.dumps(doc, separators=(",", ":")).encode("utf-8")
    text += b" " * (-len(text) % 4)
    total = 12 + 8 + len(text) + 8 + len(out.blob)
    return (struct.pack("<4sII", b"glTF", 2, total) + struct.pack("<II", len(text), 0x4E4F534A)
            + text + struct.pack("<II", len(out.blob), 0x004E4942) + bytes(out.blob))


def animation_list(out: Builder, animations: dict, first: int, rig: Rig, world) -> list[dict]:
    """glTF animations from clips baked by model_clips.bake."""
    result = []
    for name, clip in animations.items():
        keys = clip["keys"]
        times = out.accessor([clip["length"] * k / (keys - 1) for k in range(keys)], "SCALAR",
                             FLOAT, bounds=True)
        samplers, channels = [], []
        for part, path, kind in (("rot", "rotation", "VEC4"), ("move", "translation", "VEC3"),
                                 ("scale", "scale", "VEC3")):
            for joint, values in clip[part].items():
                if part == "move":
                    parent = rig.parents[joint]
                    rest = sub(world[joint], world[parent]) if parent >= 0 else world[joint]
                    values = [add(rest, v) for v in values]
                samplers.append({"input": times, "interpolation": "LINEAR",
                                 "output": out.accessor(values, kind, FLOAT)})
                channels.append({"sampler": len(samplers) - 1,
                                 "target": {"node": first + joint, "path": path}})
        result.append({"name": name, "samplers": samplers, "channels": channels})
    return result
