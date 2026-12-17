"""Report on rigs and clips: bones, deform bones, weights, actions, NLA strips, frame rate.

Run: forjia blender run skills/blender-rigging-anim/scripts/anim_report.py --blend FILE.blend --
     [--max-influences 4] [--armature NAME]

Weights: vertices with no deform weight, more influences than the engine limit, and weights
that do not sum to 1. Clips: every action with frame range and length in seconds, which ones
are pushed to NLA tracks (named clips for export), and names that will not survive export.
Fails (ok false) when a skinned mesh has unweighted vertices. Nothing is saved.
Prints one `FORJIA_RESULT {json}` line. Written for Blender 4.2+; tested with the bpy 5.0 module.
"""

import argparse
import json
import re
import sys

import bpy

RESULT_PREFIX = "FORJIA_RESULT "
SAFE_NAME_RE = re.compile(r"^[A-Za-z0-9_\-]+$")
SUM_TOLERANCE = 0.01


def emit(payload: dict) -> None:
    print(RESULT_PREFIX + json.dumps(payload, default=str), flush=True)


def parse() -> argparse.Namespace:
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    parser = argparse.ArgumentParser(prog="anim_report.py", description=__doc__,
                                     formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--max-influences", type=int, default=4,
                        help="bone influences per vertex the engine keeps (default 4)")
    parser.add_argument("--armature", help="only this armature object")
    return parser.parse_args(argv)


def skinned_meshes(armature) -> list:
    return [o for o in bpy.data.objects if o.type == "MESH" and any(
        m.type == "ARMATURE" and m.object == armature for m in o.modifiers)]


def weight_report(mesh_obj, deform_names: set, max_influences: int) -> dict:
    index_to_name = {g.index: g.name for g in mesh_obj.vertex_groups}
    unweighted = over_limit = bad_sum = 0
    for vertex in mesh_obj.data.vertices:
        weights = [g.weight for g in vertex.groups
                   if index_to_name.get(g.group) in deform_names and g.weight > 0.0]
        if not weights:
            unweighted += 1
            continue
        if len(weights) > max_influences:
            over_limit += 1
        if abs(sum(weights) - 1.0) > SUM_TOLERANCE:
            bad_sum += 1
    groups_without_bone = sorted(n for n in index_to_name.values() if n not in deform_names)
    return {"mesh": mesh_obj.name, "vertices": len(mesh_obj.data.vertices),
            "unweighted_vertices": unweighted, "over_influence_limit": over_limit,
            "not_normalized": bad_sum, "groups_not_matching_deform_bones": groups_without_bone[:20]}


def action_report(action, fps: float) -> dict:
    start, end = action.frame_range
    return {"name": action.name, "start": start, "end": end,
            "seconds": round((end - start) / fps, 3), "users": action.users,
            "fake_user": action.use_fake_user, "safe_name": bool(SAFE_NAME_RE.match(action.name)),
            "loop_hint": bool(re.search(r"(^|[_\-])(loop|cycle)|(loop|cycle)$", action.name,
                                        re.IGNORECASE))}


def nla_report(armature) -> list:
    data = armature.animation_data
    if data is None:
        return []
    return [{"track": t.name, "muted": t.mute,
             "strips": [{"name": s.name, "action": s.action.name if s.action else None,
                         "start": s.frame_start, "end": s.frame_end} for s in t.strips]}
            for t in data.nla_tracks]


def main() -> None:
    args = parse()
    scene = bpy.context.scene
    fps = scene.render.fps / scene.render.fps_base
    armatures = [o for o in bpy.data.objects if o.type == "ARMATURE"
                 and (not args.armature or o.name == args.armature)]
    rigs, problems, warnings = [], [], []
    for arm in armatures:
        bones = arm.data.bones
        deform = {b.name for b in bones if b.use_deform}
        weights = [weight_report(m, deform, args.max_influences) for m in skinned_meshes(arm)]
        for w in weights:
            if w["unweighted_vertices"]:
                problems.append(f"{w['mesh']}: {w['unweighted_vertices']} vertices with no "
                                "deform weight (they stay behind when the rig moves)")
            if w["over_influence_limit"]:
                warnings.append(f"{w['mesh']}: {w['over_influence_limit']} vertices exceed "
                                f"{args.max_influences} influences (Weights > Limit Total)")
            if w["not_normalized"]:
                warnings.append(f"{w['mesh']}: {w['not_normalized']} vertices not normalised "
                                "(Weights > Normalize All)")
        scale_ok = all(abs(s - 1.0) < 1e-4 for s in arm.scale)
        if not scale_ok:
            problems.append(f"{arm.name}: armature scale {tuple(arm.scale)} is not applied")
        rigs.append({"armature": arm.name, "bones": len(bones), "deform_bones": len(deform),
                     "rigify_controls": any(b.name.startswith(("DEF-", "ORG-", "MCH-"))
                                            for b in bones),
                     "skinned_meshes": weights, "nla": nla_report(arm), "scale_applied": scale_ok})
    actions = [action_report(a, fps) for a in bpy.data.actions]
    for action in actions:
        if not action["safe_name"]:
            warnings.append(f"action '{action['name']}': use letters, digits, _ and - only")
        if action["users"] == 0 and not action["fake_user"]:
            warnings.append(f"action '{action['name']}' has no users and is lost on save "
                            "(push it to NLA or set a fake user)")
    if not armatures:
        warnings.append("No armature found.")
    payload = {"summary": f"{len(armatures)} armature(s), {len(actions)} action(s) at "
                          f"{fps:g} fps; {len(problems)} problem(s).",
               "fps": fps, "rigs": rigs, "actions": actions, "problems": problems,
               "warnings": warnings}
    if problems:
        payload["ok"] = False
    emit(payload)


main()
