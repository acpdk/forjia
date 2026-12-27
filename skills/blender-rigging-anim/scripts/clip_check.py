"""Check finished clips: does a loop join up, and does the exported file move like the original?

Run: forjia blender run skills/blender-rigging-anim/scripts/clip_check.py --blend HERO.blend --
     [--find-loop Take] [--min-seconds 0.6] [--loops Walk,Run] [--root-motion BONE]
     [--exported export/godot/hero.glb]
     [--armature NAME] [--samples 8] [--tol-deg 0.5] [--tol-m 0.001] [--tol-share 0.005]
A .glb, .fbx or .bvh file is checked with --file instead of --blend, and read at --fps.

--find-loop looks in a long take (motion capture, a generated motion) for the stretches whose last
pose and speed are closest to their first, and prints them as retarget_clips.py --cut wants them;
"gap" is the largest difference, as a share of the body's height.

--loops compares the pose on a clip's last key with the pose on its first (they must be the same;
the way between them would be skipped) and the turning speed on both sides of that seam. "pops"
are bones that jump there; "last_frame_left_out" says that the clip only lacks its last key, equal
to the first, which retarget_clips.py --loops adds. "hitches" are bones that change speed there.
--root-motion takes the way that bone travels over the ground out first.

--exported plays every clip of the .blend and of the exported file and measures how far the skin
of one is from the skin of the other, at --samples moments. It fails when a clip is missing, has
another length, or the skin is further away than --tol-share of the character's height.

Nothing is saved. Prints one `FORJIA_RESULT {json}` line; ok is false with a pop or a clip that
differs. A hitch is a warning: an attack or a hop can want one. Written for Blender 4.2+; run with
the bpy 5.0.1 module.

The seam and two-way distance checks follow loop_check.py and check_export.py of blender-skills by
EL4CTEO (https://github.com/EL4CTEO/blender-skills, MIT licence, notice in ForjIA's NOTICE file).
"""

import argparse
import math
import re
import sys
import tempfile
from itertools import pairwise
from pathlib import Path

import bpy
import numpy as np
from mathutils import Matrix, Vector
from mathutils.kdtree import KDTree

sys.path.insert(0, str(Path(__file__).resolve().parent))
from retarget_clips import Problem, emit, load, only_armature, use_action

SHOWN = 8  # bones listed per clip


def parse() -> argparse.Namespace:
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    parser = argparse.ArgumentParser(prog="clip_check.py", description=__doc__,
                                     formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--file", help="animation file to check, instead of --blend")
    parser.add_argument("--fps", type=int, help="frame rate to read --file at (default 24)")
    parser.add_argument("--armature", help="armature object (default: the only one)")
    parser.add_argument("--loops", default="", help="comma-separated clips that must loop")
    parser.add_argument("--find-loop", metavar="CLIP", help="long take to look for loops in")
    parser.add_argument("--min-seconds", type=float, default=0.6, help="shortest loop to offer")
    parser.add_argument("--root-motion", metavar="BONE", help="bone that carries the walk's way")
    parser.add_argument("--exported", help="exported file to compare with the clips")
    parser.add_argument("--samples", type=int, default=8)
    parser.add_argument("--tol-deg", type=float, default=0.5)
    parser.add_argument("--tol-m", type=float, default=0.001)
    parser.add_argument("--tol-share", type=float, default=0.005)
    return parser.parse_args(argv)


def play(rig, action) -> None:
    """Switch clips; a bone the new one leaves alone must not keep the old one's pose."""
    use_action(rig, action)
    for bone in rig.pose.bones:
        bone.matrix_basis = Matrix()


def go_to(frame: float) -> None:
    bpy.context.scene.frame_set(math.floor(frame), subframe=frame - math.floor(frame))


# ---------------------------------------------------------------- loops

def poses(rig, frame: float, carrier: str | None) -> dict:
    go_to(frame)
    out = {b.name: rig.matrix_world @ b.matrix for b in rig.pose.bones}
    if carrier:
        way = out[carrier].translation.copy()
        way.z = 0.0
        for name in [carrier, *(b.name for b in rig.pose.bones[carrier].children_recursive)]:
            out[name] = Matrix.Translation(-way) @ out[name]
    return out


def spin(a, b) -> Vector:
    """The turn from a to b, as an axis times degrees."""
    change = b.to_quaternion() @ a.to_quaternion().inverted()
    if change.w < 0:
        change.negate()
    return Vector(change.to_exponential_map()) * math.degrees(1)


def seam(rig, action, carrier: str | None, tol_deg: float, tol_m: float) -> dict:
    first, last = action.curve_frame_range
    if last - first < 4:
        raise Problem(f"{action.name}: a loop of {last - first:g} frames is too short to check")
    play(rig, action)
    at = {i: poses(rig, first + i if i >= 0 else last + i + 1, carrier)
          for i in (0, 1, 2, -1, -2, -3)}
    pops, hitches, steps = [], [], []
    for bone in at[0]:
        jump = spin(at[-1][bone], at[0][bone]).length
        gap = (at[-1][bone].translation - at[0][bone].translation).length
        if jump > tol_deg or gap > tol_m:
            pops.append({"bone": bone, "deg": round(jump, 2), "m": round(gap, 4)})
        steps += [(spin(a, b).length, (b.translation - a.translation).length)
                  for a, b in ((at[-3][bone], at[-2][bone]), (at[0][bone], at[1][bone]))]
        speed = [spin(at[a][bone], at[b][bone]) for a, b in ((-3, -2), (-2, -1), (0, 1), (1, 2))]
        change = [(b - a).length for a, b in pairwise(speed)]
        if change[1] > tol_deg and change[1] > 2 * max(change[0], change[2]):
            hitches.append({"bone": bone, "deg_per_frame_before": round(speed[1].length, 2),
                            "deg_per_frame_after": round(speed[2].length, 2)})
        elif all(a.dot(b) > 0 for a, b in pairwise(speed)):
            slow = min(speed[1].length, speed[2].length)
            around = min(speed[0].length, speed[3].length)
            if around - slow > tol_deg and slow < 0.5 * around:  # slows down into the seam
                hitches.append({"bone": bone, "deg_per_frame_around": round(around, 2),
                                "deg_per_frame_at_seam": round(slow, 2)})
    pops.sort(key=lambda p: -p["deg"] - 100 * p["m"])
    # no bone jumps further than the body moves in one frame
    one_frame = all(max(p[key] for p in pops) <= 1.5 * max(s[i] for s in steps)
                    for i, key in enumerate(("deg", "m"))) if pops else False
    return {"clip": action.name, "keys": [first, last],
            "last_frame_left_out": one_frame, "pops": pops[:SHOWN],
            "pop_count": len(pops), "hitches": hitches[:SHOWN], "hitch_count": len(hitches)}


def best_loops(track: np.ndarray, shortest: int, count: int = 3) -> list[tuple[int, int, float]]:
    """(first, last, gap) of the stretches of a [frame, bone, xyz] track that repeat best."""
    speed = np.diff(track, axis=0)
    state = np.concatenate([track[:-1], speed], axis=1)
    pairs = [(a, b, float(np.linalg.norm(state[a] - state[b], axis=1).max()))
             for a in range(len(state)) for b in range(a + shortest, len(state))]
    chosen: list = []
    for a, b, gap in sorted(pairs, key=lambda p: p[2]):
        if all(abs(a - c) + abs(b - d) >= shortest for c, d, _ in chosen):
            chosen.append((a, b, gap))
        if len(chosen) == count:
            break
    return chosen


def find_loops(rig, action, seconds: float) -> dict:
    """Bones are seen from the point of the ground under the first one that moves the body."""
    play(rig, action)
    first, last = (round(f) for f in action.curve_frame_range)
    rate = bpy.context.scene.render.fps / bpy.context.scene.render.fps_base
    carriers = [b for b in rig.pose.bones if len(b.children) > 1]
    centre = min(carriers or rig.pose.bones, key=lambda b: len(b.parent_recursive)).name
    track = []
    for frame in range(first, last + 1):
        go_to(frame)
        at = {b.name: rig.matrix_world @ b.head for b in rig.pose.bones}
        track.append([(p.x - at[centre].x, p.y - at[centre].y, p.z) for p in at.values()])
    tall = float(np.ptp(np.array(track)[:, :, 2], axis=1).max()) or 1.0  # a .bvh is often in cm
    found = best_loops(np.array(track) / tall, max(4, round(seconds * rate)))
    if not found:
        raise Problem(f"{action.name}: shorter than --min-seconds")
    return {"clip": action.name, "keys": [first, last], "fps": rate, "stretches": [
        {"cut": f"{first + a}:{first + b}", "seconds": round((b - a) / rate, 2),
         "gap": round(gap, 4)} for a, b, gap in found]}


# ---------------------------------------------------------------- exported file

def skins(rig, objects) -> list:
    return [o for o in objects if o.type == "MESH" and not o.hide_render and any(
        m.type == "ARMATURE" and m.object == rig for m in o.modifiers)]


def skin_points(meshes: list) -> np.ndarray:
    graph = bpy.context.evaluated_depsgraph_get()
    out = [np.empty((0, 3))]
    for item in meshes:
        ready = item.evaluated_get(graph)
        mesh = ready.to_mesh()
        flat = np.empty(3 * len(mesh.vertices), dtype=np.float32)
        mesh.vertices.foreach_get("co", flat)
        ready.to_mesh_clear()
        world = np.array(ready.matrix_world)
        out.append(flat.reshape(-1, 3) @ world[:3, :3].T + world[:3, 3])
    return np.concatenate(out)


def moments(action, samples: int, length: float) -> list[float]:
    first = action.frame_range[0]
    # whole frames: between two keys an exporter may take another curve
    return [first + round(length * i / max(1, samples - 1)) for i in range(samples)]


def nearest(points, others) -> tuple[np.ndarray, float]:
    """For each point the index of the closest of the others, and the largest distance."""
    tree = KDTree(len(others))
    for i, point in enumerate(others):
        tree.insert(point, i)
    tree.balance()
    found = [tree.find(p) for p in points]
    return np.array([f[1] for f in found]), max(f[2] for f in found)


class Twins:
    """The same vertex in both files: exporters reorder and split them."""

    def __init__(self) -> None:
        self.pairs = None

    def apart(self, mine, theirs, allowed: float) -> float:
        if self.pairs is None:
            self.pairs = nearest(mine, theirs)[0], nearest(theirs, mine)[0]
        there, back = self.pairs
        far = max(np.linalg.norm(mine - theirs[there], axis=1).max(),
                  np.linalg.norm(theirs - mine[back], axis=1).max())
        if far > allowed:  # wrong twins, or another pose: look again, both ways
            there, far_there = nearest(mine, theirs)
            back, far_back = nearest(theirs, mine)
            far = max(far_there, far_back)
            if far <= allowed:
                self.pairs = there, back
        return float(far)


def found(label: str, copies: list, rig: str):
    """The clip in the other file: an FBX calls it 'Armature|Armature|Walk|Base Layer'."""
    def bare(name: str) -> str:
        return re.sub(r"\.\d{3}$", "", name)
    named = [c for c in copies if bare(c.name) == bare(label)]
    inside = [c for c in copies if bare(label) in [bare(p) for p in c.name.split("|") if p != rig]]
    return next(iter(named + inside), None)


def compare(rig, actions: list, path: Path, samples: int, share: float) -> list[dict]:
    meshes = skins(rig, bpy.data.objects)
    if not meshes:
        raise Problem(f"No visible mesh is bound to {rig.name}")
    labels = {a: a.name for a in actions}
    for action in bpy.data.actions:
        action.name = f"own {action.name}"
    speed = bpy.context.scene.render.fps, bpy.context.scene.render.fps_base
    before = set(bpy.data.actions)
    with tempfile.TemporaryDirectory(prefix="forjia-clips-") as folder:
        objects = load(path, Path(folder))
    bpy.context.scene.render.fps, bpy.context.scene.render.fps_base = speed
    other = only_armature(objects, None, "exported file")
    copies = [a for a in bpy.data.actions if a not in before]
    others, twins, out = skins(other, objects), Twins(), []
    for action, label in labels.items():
        copy = found(label, copies, other.name)
        if copy is None:
            out.append({"clip": label, "same": False, "why": "not in the exported file; it has "
                        + (", ".join(sorted(c.name for c in copies)) or "no clips")})
            continue
        long = [a.frame_range[1] - a.frame_range[0] for a in (action, copy)]
        entry = {"clip": label, "frames": round(long[0], 2), "exported_frames": round(long[1], 2)}
        play(rig, action)
        play(other, copy)
        worst, when, tall = 0.0, 0.0, 0.0
        for a, b in zip(*(moments(x, samples, min(long)) for x in (action, copy)), strict=True):
            go_to(a)
            mine = skin_points(meshes)
            go_to(b)
            theirs = skin_points(others)
            if not len(theirs):
                raise Problem(f"{path.name}: no mesh is bound to its skeleton")
            tall = max(tall, float(np.ptp(mine, axis=0).max()))
            away = twins.apart(mine, theirs, share * tall)
            if away > worst:
                worst, when = away, a
            if away > share * tall:
                break
        near = worst <= share * tall
        same_length = abs(long[0] - long[1]) <= 1.01  # a loop may leave out its last frame
        entry.update(same=near and same_length, max_distance_m=round(worst, 5),
                     at_frame=round(when, 2), allowed_m=round(share * tall, 5))
        if not entry["same"]:
            entry["why"] = "another length" if near else "the skin is somewhere else"
        out.append(entry)
    return out


# ---------------------------------------------------------------- command

def main() -> None:
    args = parse()
    if args.samples < 1:
        raise Problem("--samples must be 1 or more")
    if args.file:
        bpy.ops.wm.read_factory_settings(use_empty=True)
        if args.fps:
            bpy.context.scene.render.fps = args.fps
        with tempfile.TemporaryDirectory(prefix="forjia-clips-") as folder:
            load(Path(args.file), Path(folder))
    rig = only_armature(list(bpy.data.objects), args.armature, "scene")
    if args.root_motion and args.root_motion not in rig.data.bones:
        raise Problem(f"--root-motion: no bone {args.root_motion}")
    paths = {f'pose.bones["{b.name}"]' for b in rig.data.bones}
    actions = [a for a in bpy.data.actions if any(
        c.data_path.rpartition(".")[0] in paths for c in curves(a))]
    loops = [c.strip() for c in args.loops.split(",") if c.strip()]
    if args.find_loop:
        loops.append(args.find_loop)
    absent = [c for c in loops if c not in [a.name for a in actions]]
    if absent or not actions:
        raise Problem(f"Clips not found: {', '.join(absent) or 'none for this skeleton'}; "
                      f"there are {', '.join(a.name for a in actions) or 'none'}")
    if args.find_loop:
        take = find_loops(rig, next(a for a in actions if a.name == args.find_loop),
                          args.min_seconds)
        emit({"summary": f"Best loop of {args.find_loop}: {take['stretches'][0]['cut']}.",
              "found": take})
        return
    if not loops and not args.exported:
        raise Problem("Say what to do: --loops, --exported or --find-loop")
    seams = [seam(rig, a, args.root_motion, args.tol_deg, args.tol_m)
             for a in actions if a.name in loops]
    copies = compare(rig, actions, Path(args.exported), args.samples, args.tol_share) \
        if args.exported else []
    problems = [f"{s['clip']}: {s['pop_count']} bone(s) jump where the loop starts again"
                + (" by one frame's move: the clip lacks its last key, equal to the first"
                   if s["last_frame_left_out"] else "")
                for s in seams if s["pop_count"]]
    problems += [f"{c['clip']}: {c['why']}" for c in copies if not c["same"]]
    warnings = [f"{s['clip']}: {s['hitch_count']} bone(s) change speed where the loop starts again"
                for s in seams if s["hitch_count"]]
    emit({"ok": not problems, "summary": f"{len(seams)} loop(s) and {len(copies)} exported clip(s) "
          f"checked; {len(problems)} problem(s).", "loops": seams, "exported": copies,
          "problems": problems, "warnings": warnings})


def curves(action) -> list:
    if not getattr(action, "is_action_layered", False):
        return list(action.fcurves)
    return [c for layer in action.layers for strip in layer.strips
            for bag in strip.channelbags for c in bag.fcurves]


if __name__ == "__main__":
    try:
        main()
    except (Problem, RuntimeError) as exc:
        emit({"ok": False, "summary": str(exc)})
        sys.exit(1)
