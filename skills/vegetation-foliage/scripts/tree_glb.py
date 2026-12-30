"""The mesh parts of a tree and the GLB that holds them. Imported by grow_tree.py, never run."""

from __future__ import annotations

import json
import struct
import sys
from array import array

FLOAT, UINT, UBYTE = 5126, 5125, 5121


class Part:
    """Vertices and triangles that share a material."""

    def __init__(self):
        self.points, self.normals, self.uvs = array("f"), array("f"), array("f")
        self.colours, self.faces = array("B"), array("I")

    @property
    def count(self) -> int:
        return len(self.points) // 3

    @property
    def triangles(self) -> int:
        return len(self.faces) // 3

    def add(self, point, normal, uv, colour) -> int:
        """`colour` goes from 0 to 1 and multiplies the one of the material."""
        self.points.extend(point)
        self.normals.extend(normal)
        self.uvs.extend(uv)
        self.colours.extend([max(0, min(255, round(c * 255))) for c in colour])
        self.colours.append(255)
        return self.count - 1


def little(values: array) -> bytes:
    if sys.byteorder == "big":
        values = array(values.typecode, values)
        values.byteswap()
    return values.tobytes()


class Glb:
    def __init__(self):
        self.views, self.accessors, self.blob = [], [], bytearray()
        self.images, self.textures = [], []

    def view(self, data: bytes) -> int:
        self.blob.extend(b"\0" * (-len(self.blob) % 4))
        self.views.append({"buffer": 0, "byteOffset": len(self.blob), "byteLength": len(data)})
        self.blob.extend(data)
        return len(self.views) - 1

    def accessor(self, values: array, kind: str, size: int, component: int) -> int:
        entry = {"bufferView": self.view(little(values)), "componentType": component,
                 "count": len(values) // size, "type": kind}
        if component == UBYTE:
            entry["normalized"] = True
        self.accessors.append(entry)
        return len(self.accessors) - 1

    def texture(self, picture: bytes) -> dict:
        kind = "image/png" if picture.startswith(b"\x89PNG") else "image/jpeg"
        self.images.append({"bufferView": self.view(picture), "mimeType": kind})
        self.textures.append({"source": len(self.images) - 1, "sampler": 0})
        return {"index": len(self.textures) - 1}

    def material(self, look: dict) -> dict:
        """`look`: name, colour, roughness, two_sided, cutoff and the pictures as bytes."""
        surface = {"baseColorFactor": [*look["colour"], 1.0], "metallicFactor": 0.0,
                   "roughnessFactor": look["roughness"]}
        out = {"name": look["name"], "pbrMetallicRoughness": surface}
        if look.get("picture"):
            surface["baseColorTexture"] = self.texture(look["picture"])
        if look.get("rough"):
            surface["metallicRoughnessTexture"] = self.texture(look["rough"])
            surface["roughnessFactor"] = 1.0
        if look.get("normal"):
            out["normalTexture"] = self.texture(look["normal"])
        if look.get("two_sided"):
            out["doubleSided"] = True
        if look.get("cutoff"):
            out |= {"alphaMode": "MASK", "alphaCutoff": look["cutoff"]}
        return out

    def primitive(self, part: Part, material: int) -> dict:
        places = {"POSITION": self.accessor(part.points, "VEC3", 3, FLOAT),
                  "NORMAL": self.accessor(part.normals, "VEC3", 3, FLOAT),
                  "TEXCOORD_0": self.accessor(part.uvs, "VEC2", 2, FLOAT),
                  "COLOR_0": self.accessor(part.colours, "VEC4", 4, UBYTE)}
        box = self.accessors[places["POSITION"]]
        box["min"] = [min(part.points[axis::3]) for axis in range(3)]
        box["max"] = [max(part.points[axis::3]) for axis in range(3)]
        return {"attributes": places, "indices": self.accessor(part.faces, "SCALAR", 1, UINT),
                "material": material}


def build(name: str, parts: list[tuple[Part, dict]]) -> bytes:
    """A GLB with one mesh, and one primitive for each part that has triangles."""
    glb = Glb()
    used = [(part, look) for part, look in parts if part.triangles]
    materials = [glb.material(look) for _, look in used]
    primitives = [glb.primitive(part, k) for k, (part, _) in enumerate(used)]
    scene = {"asset": {"version": "2.0", "generator": "ForjIA grow_tree.py"}, "scene": 0,
             "scenes": [{"nodes": [0]}], "nodes": [{"name": name, "mesh": 0}],
             "meshes": [{"name": name, "primitives": primitives}], "materials": materials,
             "accessors": glb.accessors, "bufferViews": glb.views}
    if glb.images:
        scene |= {"images": glb.images, "textures": glb.textures,
                  "samplers": [{"magFilter": 9729, "minFilter": 9987, "wrapS": 10497,
                                "wrapT": 10497}]}
    glb.blob.extend(b"\0" * (-len(glb.blob) % 4))
    scene["buffers"] = [{"byteLength": len(glb.blob)}]
    text = json.dumps(scene, separators=(",", ":")).encode()
    text += b" " * (-len(text) % 4)
    return (struct.pack("<III", 0x46546C67, 2, 28 + len(text) + len(glb.blob))
            + struct.pack("<II", len(text), 0x4E4F534A) + text
            + struct.pack("<II", len(glb.blob), 0x004E4942) + bytes(glb.blob))
