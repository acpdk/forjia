"""Render the scene, or a part of its animation, to pictures.

Usage: blender --background file.blend --python render.py --
       --out DIR [--frames 1 | 1-48] [--resolution 1920x1080] [--samples 128]
       [--engine cycles|eevee] [--device auto|cpu|gpu] [--camera NAME] [--transparent]

Cycles uses the graphics card when it can and says which device it used. EEVEE always draws with the
graphics API of the system. Writes DIR/<file>_0001.png and so on; the .blend is not saved.
Tested with the bpy 5.3 module; written for Blender 4.2 and later.
"""

import argparse
import os
import re
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import bpy
from forjia_bpy import emit, fail, script_args
from forjia_device import use_device

MAX_FRAMES = 2000


def parse():
    parser = argparse.ArgumentParser(prog="render.py")
    parser.add_argument("--out", required=True)
    parser.add_argument("--frames", help="one, or first-last (default: the current one)")
    parser.add_argument("--resolution")
    parser.add_argument("--samples", type=int)
    parser.add_argument("--engine", choices=("cycles", "eevee"), default="cycles")
    parser.add_argument("--device", choices=("auto", "cpu", "gpu"), default="auto")
    parser.add_argument("--camera")
    parser.add_argument("--transparent", action="store_true")
    return script_args(parser)


def frames_of(text, scene) -> range:
    if not text:
        return range(scene.frame_current, scene.frame_current + 1)
    match = re.fullmatch(r"(\d+)(?:-(\d+))?", text)
    if not match:
        fail("--frames must look like 12 or 1-48.")
    first, last = int(match[1]), int(match[2] or match[1])
    if not first <= last < first + MAX_FRAMES:
        fail(f"--frames must go forward and hold at most {MAX_FRAMES}.")
    return range(first, last + 1)


def eevee(scene) -> dict:
    for name in ("BLENDER_EEVEE", "BLENDER_EEVEE_NEXT"):  # 4.2 to 4.5 call it NEXT
        try:
            scene.render.engine = name
        except TypeError:
            continue
        return {"device": "graphics API", "through": None, "names": []}
    fail("This Blender has no EEVEE.")


def main() -> None:
    args, scene = parse(), bpy.context.scene
    if args.camera:
        camera = bpy.data.objects.get(args.camera)
        if camera is None or camera.type != "CAMERA":
            fail(f"No camera '{args.camera}'.",
                 cameras=[it.name for it in scene.objects if it.type == "CAMERA"])
        scene.camera = camera
    if scene.camera is None:
        fail("The scene has no camera.")
    if args.resolution:
        size = re.fullmatch(r"(\d+)x(\d+)", args.resolution)
        if not size:
            fail("--resolution must look like 1920x1080.")
        scene.render.resolution_x, scene.render.resolution_y = int(size[1]), int(size[2])
        scene.render.resolution_percentage = 100
    try:
        used = eevee(scene) if args.engine == "eevee" else use_device(scene, args.device)
    except RuntimeError as error:
        fail(str(error))
    if args.samples and args.engine == "cycles":
        scene.cycles.samples = args.samples
    elif args.samples:
        scene.eevee.taa_render_samples = args.samples
    scene.render.film_transparent = args.transparent or scene.render.film_transparent
    scene.render.image_settings.file_format = "PNG"
    folder = os.path.abspath(args.out)
    os.makedirs(folder, exist_ok=True)
    stem = os.path.splitext(os.path.basename(bpy.data.filepath))[0] or "render"
    written, seconds = [], []
    for frame in frames_of(args.frames, scene):
        scene.frame_set(frame)
        scene.render.filepath = os.path.join(folder, f"{stem}_{frame:04d}.png")
        begun = time.monotonic()
        bpy.ops.render.render(write_still=True)
        seconds.append(round(time.monotonic() - begun, 2))
        written.append(scene.render.filepath)
    missing = [path for path in written if not os.path.isfile(path)]
    if missing:
        fail(f"{len(missing)} picture(s) were not written.", missing=missing)
    names = f" ({', '.join(used['names'])})" if used["names"] else ""
    emit({"summary": f"Rendered {len(written)} picture(s) with {args.engine} on the "
                     f"{used['device']}{names}.",
          "files": written, "seconds": seconds, **used,
          "warnings": ["Cycles found no card it can use: the slower processor rendered"]
          if (args.engine, args.device, used["device"]) == ("cycles", "auto", "cpu") else []})


main()
