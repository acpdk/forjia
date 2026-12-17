"""Render each mesh of a collection as a flat black silhouette on a transparent background.

Usage: blender --background file.blend --python silhouettes.py --
       --out-dir DIR [--collection NAME] [--size 512] [--view front|side|top]

One PNG per object (alpha is the silhouette), rendered with Workbench and an orthographic
camera framing that object alone. `forjia review silhouettes` compares them and builds a sheet.
Tested with the bpy 5.0 module; written for Blender 4.2 and later.
"""

import argparse
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import bpy
from forjia_bpy import emit, fail, objects_in, script_args
from mathutils import Vector

MARGIN = 1.1
# (axis looked along, camera rotation): front looks along +Y, side along -X, top along -Z.
VIEWS = {"front": (1, (math.pi / 2, 0.0, 0.0)), "side": (0, (math.pi / 2, 0.0, math.pi / 2)),
         "top": (2, (0.0, 0.0, 0.0))}
PLANE_AXES = {"front": (0, 2), "side": (1, 2), "top": (0, 1)}


def configure_render(scene, size: int) -> None:
    scene.render.engine = "BLENDER_WORKBENCH"
    scene.render.resolution_x = scene.render.resolution_y = size
    scene.render.resolution_percentage = 100
    scene.render.film_transparent = True
    scene.render.image_settings.file_format = "PNG"
    scene.render.image_settings.color_mode = "RGBA"
    scene.view_settings.view_transform = "Standard"
    shading = scene.display.shading
    shading.light = "FLAT"
    shading.color_type = "SINGLE"
    shading.single_color = (0.0, 0.0, 0.0)


def world_bounds(obj):
    corners = [obj.matrix_world @ Vector(corner) for corner in obj.bound_box]
    low = Vector([min(c[i] for c in corners) for i in range(3)])
    high = Vector([max(c[i] for c in corners) for i in range(3)])
    return low, high


def frame_camera(camera, obj, view: str) -> None:
    low, high = world_bounds(obj)
    centre = (low + high) / 2
    axis, rotation = VIEWS[view]
    u, v = PLANE_AXES[view]
    camera.data.type = "ORTHO"
    camera.data.ortho_scale = max(high[u] - low[u], high[v] - low[v], 1e-3) * MARGIN
    distance = (high - low).length + 1.0
    location = centre.copy()
    location[axis] = (low[axis] - distance) if view == "front" else (high[axis] + distance)
    camera.location = location
    camera.rotation_euler = rotation
    camera.data.clip_end = distance * 4


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--out-dir", required=True)
    parser.add_argument("--collection")
    parser.add_argument("--size", type=int, default=512)
    parser.add_argument("--view", choices=sorted(VIEWS), default="front")
    args = script_args(parser)
    scene = bpy.context.scene
    objects = objects_in(args.collection)
    if not objects:
        fail("No mesh objects to render.")
    configure_render(scene, args.size)
    camera = bpy.data.objects.new("forjia_silhouette_camera", bpy.data.cameras.new("forjia_cam"))
    scene.collection.objects.link(camera)
    scene.camera = camera
    hidden = {obj.name: obj.hide_render for obj in scene.objects}
    os.makedirs(args.out_dir, exist_ok=True)
    rendered = []
    for target in objects:
        for obj in scene.objects:
            obj.hide_render = obj is not target and obj.type != "CAMERA"
        frame_camera(camera, target, args.view)
        filename = f"{bpy.path.clean_name(target.name)}.png"
        scene.render.filepath = os.path.join(args.out_dir, filename)
        bpy.ops.render.render(write_still=True)
        rendered.append({"object": target.name, "png": scene.render.filepath})
    for obj in scene.objects:
        obj.hide_render = hidden.get(obj.name, False)
    emit({"summary": f"Rendered {len(rendered)} silhouettes ({args.view} view).",
          "silhouettes": rendered, "view": args.view, "out_dir": args.out_dir, "warnings": []})


main()
