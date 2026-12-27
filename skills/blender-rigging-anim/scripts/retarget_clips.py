"""Move animation clips from one skeleton to another: a free clip onto the game's own character.

Run: forjia blender run skills/blender-rigging-anim/scripts/retarget_clips.py [--blend HERO.blend]
     -- --source WALK.glb [--source RUN.bvh ...] [--target-file HERO.glb] [--target ARMATURE]
     [--clips Walk,Run] [--prefix Hero_] [--travel keep|strip|root] [--loops Walk,Run]
     [--cut 12:48] [--fps 30] [--map map.json] [--hips BONE] [--show-map]
     [--out HERO_ANIM.blend|.glb]

The target is the armature of --blend, or of --target-file (.glb, .gltf or .fbx). A source is a
.glb, .gltf, .fbx or .bvh file; meshopt-compressed .glb files are unpacked first. Bones are paired
by body part (Unreal, Mixamo, Rigify, Quaternius, SOMA and similar names, read with the shape of
the skeleton); --show-map prints the pairs and changes nothing, --map gives {"target bone":
"source bone"} for the rest. Bones named alike are paired too, so two animals of one family work.

Each bone gets the source bone's turn from its rest pose. Arms and legs are first laid along the
source's, so a T-pose clip fits a character built with its arms down. The hips move in proportion
to the leg length. --travel: keep leaves the walk's way on the hips, strip takes it out (the game
moves the body), root puts it on the bone above the hips (root motion).
--loops names clips that repeat: when a clip ends one frame before its first pose comes back, as
many library clips do, that frame is added. --cut takes only those frames of a long take (counted
at --fps); with --loops the small difference between its ends is spread over the whole clip.

The target needs a plain skeleton: bones driven by constraints (a generated Rigify rig) are
refused, because the constraints would win. Saves the .blend, or writes --out. Prints one
`FORJIA_RESULT {json}` line; ok is false when a limb has no pair or ends up more than 5 degrees
off. Written for Blender 4.2+; run with the bpy 5.0.1 module.

The method (turn from rest, hip height ratio) follows retarget.py of blender-skills by EL4CTEO
(https://github.com/EL4CTEO/blender-skills, MIT licence, notice in ForjIA's NOTICE file).
"""

from __future__ import annotations

import argparse
import json
import re
import sys
import tempfile
from pathlib import Path

import bpy
from mathutils import Matrix

sys.path.insert(0, str(Path(__file__).resolve().parent))
from clip_bones import pairs
from clip_files import Problem, emit, load, only_armature, use_action
from clip_fit import NEXT, Fit, driven, move_clip

MAX_SPREAD_DEG = 15.0  # common practice: more than this bends the whole clip to close its loop
MAX_LIMB_ERROR_DEG = 5.0  # a leg moved by IK already leaves 2 or 3 between shin and foot


def parse() -> argparse.Namespace:
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    parser = argparse.ArgumentParser(prog="retarget_clips.py", description=__doc__,
                                     formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--source", action="append", required=True, help="file with the clips")
    parser.add_argument("--target-file", help="character file, instead of --blend")
    parser.add_argument("--target", help="armature object (default: the only one)")
    parser.add_argument("--clips", default="", help="comma-separated clip names (default: all)")
    parser.add_argument("--prefix", default="", help="put before each clip's name")
    parser.add_argument("--travel", choices=("keep", "strip", "root"), default="keep")
    parser.add_argument("--loops", default="", help="comma-separated clips that repeat")
    parser.add_argument("--cut", help="first:last frame of the only clip to take")
    parser.add_argument("--fps", type=int, help="frame rate of the new clips (default: the scene)")
    parser.add_argument("--map", help='JSON file {"target bone": "source bone"}, over the pairs')
    parser.add_argument("--hips", help="target bone that carries the body")
    parser.add_argument("--show-map", action="store_true")
    parser.add_argument("--out", help=".blend or .glb to write (default: save the open .blend)")
    return parser.parse_args(argv)


def pair_up(source, target, args) -> tuple[dict, dict, dict, str | None, list[str]]:
    found, theirs, ours = pairs(source, target)
    if args.map:
        try:
            extra = json.loads(Path(args.map).read_text(encoding="utf-8"))
        except (OSError, ValueError) as exc:
            raise Problem(f"--map: {exc}") from exc
        bad = [f"{t}: {s}" for t, s in extra.items()
               if t not in target.data.bones or s not in source.data.bones]
        if bad:
            raise Problem(f"--map names bones that are not there: {', '.join(bad)}")
        found.update(extra)
    hips = args.hips or ours.get(("hips", ""))
    if hips and hips not in found:
        raise Problem(f"--hips {hips} has no source bone: add it to --map")
    bones = target.data.bones
    if not hips:  # not two-legged: the paired bone above most of the others carries the body
        def under(name: str) -> int:
            return len([b for b in bones[name].children_recursive if b.name in found])
        best = max(found, key=under, default=None)
        if best and under(best) >= 0.7 * (len(found) - 1) and 2 * len(found) >= len(bones):
            hips = best
    missing = [] if hips else ["hips"]
    missing += sorted(f"{part} {side}".strip() for (part, side), bone in ours.items()
                     if part in (*NEXT, "hips", "hand", "foot", "head") and bone not in found)
    return found, theirs, ours, hips, missing


def span(text: str | None) -> tuple[int, int] | None:
    if not text:
        return None
    found = re.fullmatch(r"(\d+):(\d+)", text)
    if not found or int(found[2]) <= int(found[1]):
        raise Problem("--cut: first:last frame, as in 12:48")
    return int(found[1]), int(found[2])


def main() -> None:
    args = parse()
    cut = span(args.cut)
    scene = bpy.context.scene
    folder = Path(tempfile.mkdtemp(prefix="forjia-retarget-"))
    if args.target_file:
        bpy.ops.wm.read_factory_settings(use_empty=True)
        scene = bpy.context.scene
    if args.fps:
        scene.render.fps, scene.render.fps_base = args.fps, 1.0
    if args.target_file:
        load(Path(args.target_file), folder)
    elif not args.out and not args.show_map and not bpy.data.filepath:
        raise Problem("Open the character with --blend, or pass --target-file and --out.")
    target = only_armature(list(bpy.data.objects), args.target, "target")
    if args.travel == "root" and args.hips and not target.data.bones[args.hips].parent:
        raise Problem("--travel root needs a bone above the hips")
    wanted = [c.strip() for c in args.clips.split(",") if c.strip()]
    loops = [c.strip() for c in args.loops.split(",") if c.strip()]
    clips, names, warnings, shown = [], [], [], {}
    own = {a.name: a for a in bpy.data.actions}
    for name, action in own.items():  # so that a clip of the same name keeps its name
        action.name = f"own {name}"
    for path in args.source:
        before = set(bpy.data.actions)
        objects = load(Path(path), folder)
        source = only_armature(objects, None, f"source {Path(path).name}")
        actions = [a for a in bpy.data.actions if a not in before]
        pair, theirs, ours, hips, missing = pair_up(source, target, args)
        shown[Path(path).name] = {"map": pair, "hips": hips, "unpaired_parts": missing}
        names += [a.name for a in actions]
        if not args.show_map:
            if not pair:
                raise Problem(f"No bone of {path} fits: write the pairs in a --map file")
            if missing:
                raise Problem(f"{Path(path).name}: no pair for {', '.join(missing)}; see "
                              "--show-map and add them with --map")
            held = driven(target, pair)
            if held:
                raise Problem(f"Constraints drive {', '.join(held[:5])}: export the character with "
                              "deform bones only and pass that file as --target-file")
            if args.travel == "root" and not target.data.bones[hips].parent:
                raise Problem("--travel root needs a bone above the hips")
            fit = Fit(source, target, pair, theirs, ours, hips)
            chosen = [a for a in actions if not wanted or a.name in wanted]
            if cut and (len(args.source) > 1 or len(chosen) != 1):
                raise Problem("--cut takes frames of one clip: name it with --clips")
            if cut and cut[1] > chosen[0].frame_range[1]:
                raise Problem(f"--cut: {chosen[0].name} ends at {chosen[0].frame_range[1]:g}")
            for action in actions:
                if action in chosen:
                    label = action.name
                    action.name = f"source {label}"
                    done = move_clip(fit, action, args.prefix + label, args.travel, label in loops,
                                     cut, theirs, ours)
                    clips.append({**done, "from": label, "hips_scale": round(fit.ratio, 3)})
        for item in objects:
            bpy.data.objects.remove(item, do_unlink=True)
        for action in actions:
            bpy.data.actions.remove(action)
    if args.show_map:
        emit({"summary": "Pairs of bones, nothing changed.", "sources": shown, "clips": names})
        return
    absent = [c for c in wanted + loops if c not in [d["from"] for d in clips]]
    if absent or not clips:
        raise Problem(f"Clips not found: {', '.join(absent) or 'none in the files'}; "
                      f"the files have {', '.join(names)}")
    use_action(target, None)
    for posed in target.pose.bones:
        posed.matrix_basis = Matrix()
    made = {c["clip"] for c in clips}
    replaced = sorted(made & set(own))
    for name, action in own.items():
        if name in made:
            bpy.data.actions.remove(action)
        else:
            action.name = name
    if replaced:
        warnings.append(f"Replaced clips of the same name: {', '.join(replaced)}. --prefix "
                        "keeps both.")
    out = save(args.out)
    bad = [c["clip"] for c in clips
           if c["limb_error_deg"] - c["loop_spread_deg"] > MAX_LIMB_ERROR_DEG]
    warnings += [f"{c['clip']}: the ends of --cut differ by {c['loop_spread_deg']} degrees; take "
                 "another stretch (clip_check.py --find-loop)"
                 for c in clips if c["loop_spread_deg"] > MAX_SPREAD_DEG]
    emit({"ok": not bad, "summary": f"{len(clips)} clip(s) on {target.name}"
          + (f"; limbs off in {', '.join(bad)}" if bad else "") + ".",
          "clips": clips, "bones": len(pair), "out": out, "warnings": warnings})


def save(out: str | None) -> str:
    if out and Path(out).suffix.lower() == ".glb":
        Path(out).parent.mkdir(parents=True, exist_ok=True)
        bpy.ops.export_scene.gltf(filepath=str(Path(out).resolve()), export_format="GLB",
                                  export_animation_mode="ACTIONS")
        return out
    if out and Path(out).suffix.lower() != ".blend":
        raise Problem("--out: a .blend or .glb file")
    if out:
        Path(out).parent.mkdir(parents=True, exist_ok=True)
        bpy.ops.wm.save_as_mainfile(filepath=str(Path(out).resolve()))
        return out
    bpy.ops.wm.save_mainfile()
    return bpy.data.filepath


if __name__ == "__main__":
    try:
        main()
    except (Problem, RuntimeError) as problem:  # Blender's importers raise RuntimeError
        emit({"ok": False, "summary": str(problem)})
        sys.exit(1)
