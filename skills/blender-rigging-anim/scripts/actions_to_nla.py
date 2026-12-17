"""Push every action of an armature to its own NLA track so each exports as a named clip.

Run: forjia blender run skills/blender-rigging-anim/scripts/actions_to_nla.py --blend FILE.blend --
     [--armature NAME] [--prefix PREFIX] [--loop NAME,NAME] [--no-save]

One muted NLA track per action, named after the action, strip starting at the action's first
frame. Muted tracks are still exported as separate clips by the glTF exporter in NLA-tracks
mode and by FBX "All Actions"/"NLA Strips", and they do not blend together in the viewport.
--loop renames listed actions to end in "_loop" (Godot sets the loop flag on import for names
that start or end with "loop" or "cycle"). Idempotent: tracks are rebuilt each run, the active
action is cleared. Prints one `FORJIA_RESULT {json}` line. Written for Blender 4.2+; tested with
the bpy 5.0 module.
"""

import argparse
import json
import sys

import bpy

RESULT_PREFIX = "FORJIA_RESULT "


def emit(payload: dict) -> None:
    print(RESULT_PREFIX + json.dumps(payload, default=str), flush=True)


def parse() -> argparse.Namespace:
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    parser = argparse.ArgumentParser(prog="actions_to_nla.py", description=__doc__,
                                     formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--armature", help="armature object (default: the only one)")
    parser.add_argument("--prefix", default="",
                        help="only actions whose name starts with this (e.g. Hero_)")
    parser.add_argument("--loop", default="", help="comma-separated actions to mark as loops")
    parser.add_argument("--no-save", action="store_true")
    return parser.parse_args(argv)


def pick_armature(name: str | None):
    armatures = [o for o in bpy.data.objects if o.type == "ARMATURE"]
    if name:
        armatures = [o for o in armatures if o.name == name]
    if len(armatures) != 1:
        found = [o.name for o in bpy.data.objects if o.type == "ARMATURE"]
        emit({"ok": False, "summary": f"Pass --armature NAME (found {found})."})
        sys.exit(1)
    return armatures[0]


def main() -> None:
    args = parse()
    armature = pick_armature(args.armature)
    loops = {n.strip() for n in args.loop.split(",") if n.strip()}
    renamed = []
    for action in bpy.data.actions:
        if action.name in loops and not action.name.lower().endswith(("_loop", "loop", "cycle")):
            old = action.name
            action.name = f"{old}_loop"
            renamed.append([old, action.name])
    data = armature.animation_data or armature.animation_data_create()
    data.action = None
    for track in list(data.nla_tracks):
        data.nla_tracks.remove(track)
    actions = sorted((a for a in bpy.data.actions if a.name.startswith(args.prefix)),
                     key=lambda a: a.name)
    tracks = []
    for action in actions:
        track = data.nla_tracks.new()
        track.name = action.name
        strip = track.strips.new(action.name, int(action.frame_range[0]), action)
        strip.name = action.name
        track.mute = True
        action.use_fake_user = True
        tracks.append({"track": track.name, "start": strip.frame_start, "end": strip.frame_end})
    saved = None
    if not args.no_save and bpy.data.filepath:
        bpy.ops.wm.save_mainfile()
        saved = bpy.data.filepath
    warnings = [] if actions else [f"No action starts with '{args.prefix}'."]
    emit({"summary": f"Pushed {len(tracks)} action(s) to NLA tracks on {armature.name}.",
          "armature": armature.name, "tracks": tracks, "renamed": renamed, "saved": saved,
          "warnings": warnings})


main()
