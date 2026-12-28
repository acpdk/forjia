"""Export the scene (or one collection) with the target engine's preset and naming checks.

Usage: blender --background file.blend --python export_for_engine.py --
       --engine godot|o3de|threejs|forjia|unity|unreal --out path [--collection NAME]

glTF (.glb) for Godot and O3DE: +Y up, modifiers applied. FBX for Unity: scale applied to
"FBX All" with the space transform baked so objects import at scale 1 with no -90 X rotation.
FBX for Unreal: metres in, Unreal converts to centimetres on import; no leaf bones.
Tested with the bpy 5.0 module; written for Blender 4.2 and later.
"""

import argparse
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import bpy
from forjia_bpy import emit, fail, has_unapplied_scale, objects_in, script_args

EXPORT_TYPES = ("MESH", "ARMATURE", "EMPTY", "CURVE")
SAFE_NAME_RE = re.compile(r"^[A-Za-z0-9_\-.]+$")
UNREAL_PREFIXES = ("SM_", "SK_", "UCX_", "UBX_", "USP_", "UCP_", "SKEL_")
GODOT_SUFFIXES = ("-col", "-convcol", "-colonly", "-convcolonly", "-noimp", "-navmesh", "-rigid",
                  "-vehicle", "-wheel", "-loop", "-cycle")


def naming_warnings(engine: str, objects: list) -> list:
    warnings = []
    for obj in objects:
        if not SAFE_NAME_RE.match(obj.name):
            warnings.append(f"'{obj.name}': use ASCII letters, digits, _ - . only")
        if has_unapplied_scale(obj):
            warnings.append(f"'{obj.name}': unapplied scale {tuple(round(s, 3) for s in obj.scale)}"
                            " (Ctrl+A > Scale)")
        if engine == "unreal" and obj.type == "MESH" and not obj.name.startswith(UNREAL_PREFIXES):
            warnings.append(f"'{obj.name}': Unreal convention is SM_ (static) or SK_ (skeletal)")
        if engine != "godot" and obj.name.lower().endswith(GODOT_SUFFIXES):
            warnings.append(f"'{obj.name}': Godot import suffix has no meaning in {engine}")
    return warnings


def scene_warnings() -> list:
    units = bpy.context.scene.unit_settings
    warnings = []
    if units.system != "METRIC" or abs(units.scale_length - 1.0) > 1e-6:
        warnings.append(f"scene units are {units.system} x{units.scale_length}; use Metric x1.0")
    return warnings


def select_only(objects: list) -> None:
    for obj in bpy.context.scene.objects:
        obj.select_set(False)
    for obj in objects:
        obj.hide_set(False)
        obj.select_set(True)
    if objects:
        bpy.context.view_layer.objects.active = objects[0]


def export_gltf(path: str) -> None:
    bpy.ops.export_scene.gltf(filepath=path, export_format="GLB", use_selection=True,
                              export_apply=True, export_yup=True, export_animations=True)


def export_fbx(path: str, engine: str) -> None:
    common = dict(filepath=path, use_selection=True, object_types=set(EXPORT_TYPES) - {"CURVE"},
                  use_mesh_modifiers=True, mesh_smooth_type="FACE", add_leaf_bones=False,
                  axis_forward="-Z", axis_up="Y", path_mode="AUTO")
    if engine == "unity":
        bpy.ops.export_scene.fbx(apply_unit_scale=True, apply_scale_options="FBX_SCALE_ALL",
                                 bake_space_transform=True, **common)
    else:
        bpy.ops.export_scene.fbx(apply_unit_scale=True, apply_scale_options="FBX_SCALE_NONE",
                                 use_tspace=True, **common)


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--engine", required=True, choices=(
        "godot", "o3de", "threejs", "forjia", "unity", "unreal"))
    parser.add_argument("--out", required=True)
    parser.add_argument("--collection")
    args = script_args(parser)
    objects = objects_in(args.collection, EXPORT_TYPES)
    if not any(obj.type in ("MESH", "ARMATURE") for obj in objects):
        fail("Nothing to export: no mesh or armature objects found.")
    warnings = scene_warnings() + naming_warnings(args.engine, objects)
    os.makedirs(os.path.dirname(os.path.abspath(args.out)), exist_ok=True)
    select_only(objects)
    if args.engine in ("godot", "o3de", "threejs", "forjia"):
        export_gltf(args.out)
    else:
        export_fbx(args.out, args.engine)
    if not os.path.isfile(args.out):
        fail(f"The exporter did not write {args.out}.")
    emit({"summary": f"Exported {len(objects)} objects for {args.engine} to "
                     f"{os.path.basename(args.out)}.",
          "out": args.out, "bytes": os.path.getsize(args.out),
          "objects": [obj.name for obj in objects], "warnings": warnings})


main()
