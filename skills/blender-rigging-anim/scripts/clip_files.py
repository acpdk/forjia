"""Animation files in Blender: opening them, finding the armature and choosing an action.
Not a command."""

from __future__ import annotations

import json
import struct
import sys
from pathlib import Path

import bpy

RESULT_PREFIX = "FORJIA_RESULT "
PACKS = Path(__file__).resolve().parents[2] / "model-sourcing" / "scripts"


class Problem(Exception):
    pass


def emit(payload: dict) -> None:
    print(RESULT_PREFIX + json.dumps(payload, default=str), flush=True)


def unpacked(path: Path, folder: Path) -> Path:
    """A meshopt-compressed .glb as a plain one: Blender before 5.3 does not open them."""
    data = path.read_bytes()
    if data[:4] != b"glTF" or b"EXT_meshopt_compression" not in data[:200_000]:
        return path
    sys.path.insert(0, str(PACKS))
    from model_packs import Glb
    model = Glb(path)
    body = bytearray()
    for index, view in enumerate(model.doc["bufferViews"]):
        raw = model.view(index)
        packed = view.pop("extensions", {}).get("EXT_meshopt_compression")
        if packed and packed["mode"] == "ATTRIBUTES" and "target" in view:
            view["byteStride"] = packed["byteStride"]
        view.update(buffer=0, byteOffset=len(body), byteLength=len(raw))
        body += raw + bytes(-len(raw) % 4)
    model.doc["buffers"] = [{"byteLength": len(body)}]
    for key in ("extensionsUsed", "extensionsRequired"):
        left = [e for e in model.doc.pop(key, []) if e != "EXT_meshopt_compression"]
        if left:
            model.doc[key] = left
    head = json.dumps(model.doc).encode()
    head += b" " * (-len(head) % 4)
    plain = folder / path.name
    plain.write_bytes(struct.pack("<4sII", b"glTF", 2, 28 + len(head) + len(body))
                      + struct.pack("<I4s", len(head), b"JSON") + head
                      + struct.pack("<I4s", len(body), b"BIN\0") + body)
    return plain


def load(path: Path, folder: Path) -> list:
    """Import a file and return its new objects."""
    if not path.is_file():
        raise Problem(f"File not found: {path}")
    before = set(bpy.data.objects)
    kind = path.suffix.lower()
    if kind in (".glb", ".gltf"):
        bpy.ops.import_scene.gltf(filepath=str(unpacked(path, folder)))
    elif kind == ".fbx":
        bpy.ops.import_scene.fbx(filepath=str(path))
    elif kind == ".bvh":
        bpy.ops.import_anim.bvh(filepath=str(path), use_fps_scale=True, axis_forward="-Z",
                                axis_up="Y")
        bpy.context.active_object.animation_data.action.name = path.stem
    else:
        raise Problem(f"{path.name}: use a .glb, .gltf, .fbx or .bvh file")
    return [o for o in bpy.data.objects if o not in before]


def only_armature(objects: list, name: str | None, what: str):
    found = [o for o in objects if o.type == "ARMATURE" and name in (None, o.name)]
    if len(found) != 1:
        names = [o.name for o in objects if o.type == "ARMATURE"]
        raise Problem(f"The {what} needs one armature; found {names or 'none'}"
                      + (", choose with --target" if what == "target" and names else ""))
    return found[0]


def use_action(rig, action) -> None:
    data = rig.animation_data or rig.animation_data_create()
    for track in list(data.nla_tracks):
        track.mute = True
    data.action = action
    if action and getattr(data, "action_slot", False) is None:  # Blender 4.4 and later
        slots = list(data.action_suitable_slots)
        if slots:
            data.action_slot = slots[0]
