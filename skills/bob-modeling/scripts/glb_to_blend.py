"""Open a .glb in Blender and save it as a .blend, so a Bob model can be continued there.

Run: forjia blender run skills/bob-modeling/scripts/glb_to_blend.py --
     --glb FILE.glb --out FILE.blend [--force]

Keeps meshes, plain materials, UVs, pictures, skeleton and clips (one action per clip), and joins
the vertices a .glb splits along hard edges. Drops the lights and camera of the script. Refuses to
replace a .blend without --force: after the hand-off that file holds work made there. Prints one
FORJIA_RESULT line. Tested with the bpy 5.3.1 module.
"""

import argparse
import json
import sys
from pathlib import Path

import bpy


def finish(ok, summary, **data):
    print("FORJIA_RESULT " + json.dumps({"ok": ok, "summary": summary, **data}))
    sys.exit(0)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--glb", required=True)
    parser.add_argument("--out", required=True)
    parser.add_argument("--force", action="store_true")
    args = parser.parse_args(sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else [])
    source, out = Path(args.glb).resolve(), Path(args.out).resolve()
    if not source.is_file():
        finish(False, f"Not found: {args.glb}")
    if out.exists() and not args.force:
        finish(False, f"{args.out} exists; pass --force to replace it")

    bpy.ops.wm.read_factory_settings(use_empty=True)
    before = set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=str(source), merge_vertices=True)
    for obj in [o for o in bpy.data.objects if o not in before and o.type in {"LIGHT", "CAMERA"}]:
        bpy.data.objects.remove(obj, do_unlink=True)
    for action in bpy.data.actions:
        action.use_fake_user = True
    out.parent.mkdir(parents=True, exist_ok=True)
    bpy.ops.wm.save_as_mainfile(filepath=str(out))
    # The importer keeps a helper shape for bones in a collection of its own.
    meshes = sorted(o.name for o in bpy.context.scene.objects
                    if o.type == "MESH" and not o.name.startswith("Icosphere"))
    finish(True, f"{len(meshes)} mesh(es) saved in {out.name}.", out=str(out), meshes=meshes,
           actions=sorted(a.name for a in bpy.data.actions))


main()
