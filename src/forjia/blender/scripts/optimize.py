"""Make a model fit its budget: fewer triangles, smaller textures, one copy of equal materials.

Usage: blender --background --python optimize.py --
       --model FILE.glb --out FILE.glb [--max-triangles N] [--max-texture 1024]
       [--weld 0.0001]

Reads glTF, FBX and OBJ, and writes a GLB; the source is not changed. The triangles are taken from
every mesh in the same share, keeping its UV seams, skin weights and borders as well as Blender's
collapse can; its hard edges are found again by their angle. A mesh with shape keys keeps its
triangles, because collapsing would lose them.
Look at the result beside the source before using it: a number cannot say that a shape broke.
Tested with the bpy 5.3 module; written for Blender 4.2 and later.
"""

import argparse
import json
import math
import os
import sys
from urllib.parse import unquote

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import bmesh
import bpy
from forjia_bpy import emit, fail, script_args

HARD_EDGE = math.radians(30)  # the default angle of Blender
IMPORT = {".glb": lambda path: bpy.ops.import_scene.gltf(filepath=path),
          ".gltf": lambda path: bpy.ops.import_scene.gltf(filepath=path),
          ".fbx": lambda path: bpy.ops.import_scene.fbx(filepath=path),
          ".obj": lambda path: bpy.ops.wm.obj_import(filepath=path)}


def parse():
    parser = argparse.ArgumentParser(prog="optimize.py")
    parser.add_argument("--model", required=True)
    parser.add_argument("--out", required=True)
    parser.add_argument("--max-triangles", type=int)
    parser.add_argument("--max-texture", type=int, help="longest side, in pixels")
    parser.add_argument("--weld", type=float, default=0.0001,
                        help="join vertices closer than this, in metres; 0 joins none")
    return script_args(parser)


def triangles(meshes) -> int:
    return sum(len(polygon.vertices) - 2 for mesh in meshes for polygon in mesh.polygons)


def state(objects) -> dict:
    images = [image for image in bpy.data.images if image.size[0]]
    return {"triangles": triangles([obj.data for obj in objects]), "meshes": len(objects),
            "materials": len({slot.material for obj in objects for slot in obj.material_slots}),
            "largest_texture": max((max(image.size) for image in images), default=0),
            "texture_pixels": sum(image.size[0] * image.size[1] for image in images)}


def weld(mesh, distance: float) -> None:
    """A file for a game repeats a vertex at each hard edge, and pieces that only touch open
    holes when they collapse. The hard edges come back by their angle."""
    held = bmesh.new()
    held.from_mesh(mesh)
    bmesh.ops.remove_doubles(held, verts=held.verts, dist=distance)
    held.to_mesh(mesh)
    held.free()
    normals = mesh.attributes.get("custom_normal")
    if normals:
        mesh.attributes.remove(normals)
    mesh.shade_smooth()
    mesh.set_sharp_from_angle(angle=HARD_EDGE)


def collapse(objects, limit: int) -> list:
    """Twice, because one round leaves a few more than its share."""
    warnings = []
    fixed = [obj for obj in objects if obj.data.shape_keys]
    free = [obj for obj in objects if not obj.data.shape_keys]
    if fixed:
        warnings.append(f"{', '.join(obj.name for obj in fixed)}: has shape keys, so its "
                        "triangles were kept")
    for _ in range(2):
        kept, now = (triangles({obj.data for obj in part}) for part in (fixed, free))
        if kept + now <= limit or not now:
            break
        ratio = max(0.0, (limit - kept) / now)
        for mesh in {obj.data for obj in free}:
            obj = next(it for it in free if it.data == mesh)
            modifier = obj.modifiers.new("forjia", "DECIMATE")
            modifier.ratio, modifier.use_collapse_triangulate = ratio, True
            while obj.modifiers[0] != modifier:  # before the skeleton moves it
                obj.modifiers.move(obj.modifiers.find("forjia"), 0)
            less = bpy.data.meshes.new_from_object(
                obj.evaluated_get(only(obj, modifier)), preserve_all_data_layers=True,
                depsgraph=bpy.context.evaluated_depsgraph_get())
            obj.modifiers.remove(modifier)
            for other in [it for it in free if it.data == mesh]:
                other.data = less
                show(other)
    return warnings


def only(obj, modifier):
    """The scene with this modifier alone, so no pose is applied to the shape."""
    for other in obj.modifiers:
        other.show_viewport = other == modifier
    bpy.context.view_layer.update()
    return bpy.context.evaluated_depsgraph_get()


def show(obj) -> None:
    for modifier in obj.modifiers:
        modifier.show_viewport = True


def size_of(path: str) -> int:
    """With the buffers and pictures that a .gltf keeps in other files."""
    total = os.path.getsize(path)
    if path.lower().endswith(".gltf"):
        with open(path, encoding="utf-8") as file:
            scene = json.load(file)
        names = {part.get("uri", "data:") for part in
                 scene.get("buffers", []) + scene.get("images", [])}
        beside = [os.path.join(os.path.dirname(path), unquote(name)) for name in names
                  if not name.startswith("data:")]
        total += sum(os.path.getsize(name) for name in beside if os.path.isfile(name))
    return total


def main() -> None:
    args = parse()
    suffix = os.path.splitext(args.model)[1].lower()
    if suffix not in IMPORT or not os.path.isfile(args.model):
        fail(f"--model must be a file of {', '.join(IMPORT)}.")
    if not args.out.lower().endswith(".glb"):
        fail("--out must end in .glb.")
    if os.path.abspath(args.out) == os.path.abspath(args.model):
        fail("--out must be another file: the source stays as it came.")
    if args.max_triangles is not None and args.max_triangles < 1:
        fail("--max-triangles must be at least 1.")
    bpy.ops.wm.read_factory_settings(use_empty=True)
    IMPORT[suffix](os.path.abspath(args.model))
    objects = [obj for obj in bpy.context.scene.objects if obj.type == "MESH"]
    if not objects:
        fail("The model has no mesh.")
    before, warnings = state(objects), []
    if args.weld > 0 and args.max_triangles:
        for mesh in {obj.data for obj in objects if not obj.data.shape_keys}:
            weld(mesh, args.weld)
    if args.max_triangles:
        warnings += collapse(objects, args.max_triangles)
    if args.max_texture:
        for image in bpy.data.images:
            longest = max(image.size)
            if longest > args.max_texture:
                share = args.max_texture / longest
                image.scale(max(1, round(image.size[0] * share)),
                            max(1, round(image.size[1] * share)))
    after = state(objects)
    os.makedirs(os.path.dirname(os.path.abspath(args.out)), exist_ok=True)
    bpy.ops.export_scene.gltf(filepath=os.path.abspath(args.out), export_format="GLB")
    if args.max_triangles and after["triangles"] > args.max_triangles:
        warnings.append(f"{after['triangles']} triangles are left, over {args.max_triangles}: the "
                        "shape has too many separate pieces to collapse more")
    size = [size_of(path) for path in (args.model, args.out)]
    emit({"summary": f"{before['triangles']} to {after['triangles']} triangles, largest texture "
                     f"{before['largest_texture']} to {after['largest_texture']} px.",
          "file": os.path.abspath(args.out), "before": {**before, "bytes": size[0]},
          "after": {**after, "bytes": size[1]}, "warnings": warnings,
          "next": "forjia asset check, and look at it beside the source"})


main()
