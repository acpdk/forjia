"""The shapes make_model.py knows: bodies with a rig, and props turned from a profile."""

from __future__ import annotations

import math

from model_math import add, lerp
from model_mesh import Mesh, Rig, blend, one

CHARACTERS = ("humanoid", "quadruped")
TOPS = ("none", "hair", "hood", "hat", "ears")


def humanoid(args, colours, rng) -> tuple[Mesh, Rig]:
    h, b, jitter = args.height, args.build, lambda: 1.0 + (rng.random() - 0.5) * 0.08
    head_h = h / 8 * args.head
    rest = h - head_h
    hip, knee, ankle = rest * 0.55 * jitter(), rest * 0.29, rest * 0.06
    shoulder, chest, spine, neck = rest * 0.93, rest * 0.80, rest * 0.67, rest * 0.97
    sw, hw = 0.115 * h * b * jitter(), 0.085 * h * b * jitter()
    leg_x = hw * 0.6
    rig = Rig()
    rig.joint("hips", (0, hip, 0))
    rig.joint("spine", (0, spine, 0), "hips")
    rig.joint("chest", (0, chest, 0), "spine")
    rig.joint("neck", (0, neck, 0), "chest")
    rig.joint("head", (0, rest, 0), "neck")
    mesh, c = Mesh(), colours
    depth = 0.065 * h * b
    mesh.tube([((0, hip - 0.05 * h, 0), (hw * 0.75, depth * 0.9), one(rig["hips"])),
               ((0, hip, 0), (hw, depth), one(rig["hips"])),
               ((0, spine, 0.004 * h), (hw * 0.92, depth * 0.95), one(rig["spine"])),
               ((0, chest, 0.01 * h), (sw * 0.9, depth * 1.15), one(rig["chest"])),
               ((0, shoulder, 0), (sw * 0.95, depth), one(rig["chest"])),
               ((0, neck, 0), (0.04 * h, 0.04 * h), one(rig["neck"]))], c["main"])
    mesh.tube([((0, hip - 0.02 * h, 0), (hw * 1.04, depth * 1.06), one(rig["hips"])),
               ((0, hip + 0.035 * h, 0), (hw * 1.02, depth * 1.04), one(rig["hips"]))],
              c["accent"])  # belt
    mesh.tube([((0, shoulder, 0), (0.036 * h, 0.036 * h), one(rig["neck"])),
               ((0, rest + head_h * 0.2, 0.004 * h), (0.034 * h, 0.034 * h), one(rig["head"]))],
              c["skin"])
    centre = (0, rest + head_h * 0.48, 0.01 * h)
    mesh.blob(centre, (head_h * 0.42, head_h * 0.52, head_h * 0.45), c["skin"], one(rig["head"]),
              rng, rough=0.02, rows=6)
    for side in (1, -1):
        mesh.blob((side * head_h * 0.17, centre[1] + head_h * 0.04, centre[2] + head_h * 0.4),
                  (head_h * 0.07, head_h * 0.09, head_h * 0.04), c["dark"], one(rig["head"]), rng)
    mesh.blob((0, centre[1] - head_h * 0.08, centre[2] + head_h * 0.46),
              (head_h * 0.06, head_h * 0.07, head_h * 0.06), c["skin"], one(rig["head"]), rng)
    head_top(mesh, rig, args.top, centre, head_h, c, rng)
    for side, tag in ((1, "L"), (-1, "R")):
        upper = rig.joint(f"upperarm_{tag}", (side * sw, shoulder, 0), "chest")
        elbow_at = (side * (sw + 0.025 * h), shoulder - rest * 0.19, -0.01 * h)
        fore = rig.joint(f"forearm_{tag}", elbow_at, f"upperarm_{tag}")
        wrist_at = (side * (sw + 0.04 * h), shoulder - rest * 0.36, 0.01 * h)
        hand = rig.joint(f"hand_{tag}", wrist_at, f"forearm_{tag}")
        arm_r = 0.034 * h * b
        mesh.tube([((side * sw * 0.92, shoulder + 0.01 * h, 0), (arm_r * 1.2, arm_r * 1.2),
                    one(rig["chest"])),
                   (lerp(rig.world[upper], elbow_at, 0.5), (arm_r, arm_r), one(upper)),
                   (elbow_at, (arm_r * 0.9, arm_r * 0.9), blend(upper, fore, 0.5))], c["main"])
        mesh.tube([(lerp(rig.world[upper], elbow_at, 0.85), (arm_r * 0.85, arm_r * 0.85),
                    blend(upper, fore, 0.3)),
                   (lerp(elbow_at, wrist_at, 0.5), (arm_r * 0.8, arm_r * 0.75), one(fore)),
                   (wrist_at, (arm_r * 0.65, arm_r * 0.6), one(fore))], c["skin"])
        mesh.blob(add(wrist_at, (0, -0.035 * h, 0)), (arm_r * 0.75, 0.045 * h, arm_r * 0.9),
                  c["skin"], one(hand), rng, rows=4)
        thigh = rig.joint(f"thigh_{tag}", (side * leg_x, hip - 0.03 * h, 0), "hips")
        shin = rig.joint(f"shin_{tag}", (side * leg_x, knee, 0.005 * h), f"thigh_{tag}")
        foot = rig.joint(f"foot_{tag}", (side * leg_x, ankle, 0), f"shin_{tag}")
        leg_r = 0.05 * h * b
        mesh.tube([(rig.world[thigh], (leg_r * 1.1, leg_r * 1.1), one(thigh)),
                   ((side * leg_x, (hip + knee) / 2, 0), (leg_r, leg_r), one(thigh)),
                   (rig.world[shin], (leg_r * 0.8, leg_r * 0.8), blend(thigh, shin, 0.5)),
                   ((side * leg_x, (knee + ankle) / 2, 0), (leg_r * 0.75, leg_r * 0.72),
                    one(shin)),
                   ((side * leg_x, ankle + 0.02 * h, 0), (leg_r * 0.7, leg_r * 0.68), one(shin))],
                  c["accent"])
        mesh.tube([((side * leg_x, ankle + 0.035 * h, -0.025 * h), (leg_r * 0.85, leg_r * 0.7),
                    one(foot)),
                   ((side * leg_x, 0.035 * h, 0.03 * h), (leg_r * 0.8, 0.035 * h), one(foot)),
                   ((side * leg_x, 0.03 * h, 0.1 * h), (leg_r * 0.65, 0.025 * h), one(foot))],
                  c["dark"])
    return mesh, rig


def head_top(mesh, rig, top, centre, head_h, c, rng) -> None:
    head = one(rig["head"])
    if top == "hair":
        mesh.blob(add(centre, (0, head_h * 0.12, -head_h * 0.05)),
                  (head_h * 0.47, head_h * 0.45, head_h * 0.5), c["hair"], head, rng, rough=0.1)
    elif top == "hood":
        mesh.blob(add(centre, (0, head_h * 0.08, -head_h * 0.1)),
                  (head_h * 0.52, head_h * 0.6, head_h * 0.5), c["main"], head, rng, rough=0.04)
    elif top == "hat":
        y = centre[1] + head_h * 0.3
        mesh.tube([((0, y, 0), (head_h * 0.8, head_h * 0.8), head),
                   ((0, y + head_h * 0.05, 0), (head_h * 0.78, head_h * 0.78), head),
                   ((0, y + head_h * 0.07, 0), (head_h * 0.42, head_h * 0.42), head),
                   ((0, y + head_h * 0.5, -head_h * 0.05), (head_h * 0.25, head_h * 0.25), head),
                   ((0, y + head_h * 0.85, -head_h * 0.2), (head_h * 0.05, head_h * 0.05), head)],
                  c["accent"])
    elif top == "ears":
        for side in (1, -1):
            base = add(centre, (side * head_h * 0.28, head_h * 0.35, -head_h * 0.05))
            mesh.tube([(base, (head_h * 0.14, head_h * 0.07), head),
                       (add(base, (side * head_h * 0.08, head_h * 0.25, 0)),
                        (head_h * 0.08, head_h * 0.04), head),
                       (add(base, (side * head_h * 0.12, head_h * 0.42, 0)),
                        (head_h * 0.01, head_h * 0.01), head)], c["hair"])


def quadruped(args, colours, rng) -> tuple[Mesh, Rig]:
    h, b, c = args.height, args.build, colours
    leg = 0.55 * h
    rig = Rig()
    rig.joint("hips", (0, leg, -0.4 * h))
    rig.joint("spine", (0, leg + 0.02 * h, 0), "hips")
    rig.joint("chest", (0, leg + 0.03 * h, 0.4 * h), "spine")
    rig.joint("neck", (0, leg + 0.12 * h, 0.55 * h), "chest")
    rig.joint("head", (0, leg + 0.3 * h, 0.66 * h), "neck")
    rig.joint("tail1", (0, leg + 0.06 * h, -0.6 * h), "hips")
    rig.joint("tail2", (0, leg + 0.2 * h, -0.85 * h), "tail1")
    mesh = Mesh()
    body = 0.17 * h * b
    mesh.tube([((0, leg, -0.62 * h), (body * 0.6, body * 0.6), one(rig["hips"])),
               ((0, leg, -0.4 * h), (body * 0.95, body), one(rig["hips"])),
               ((0, leg + 0.02 * h, 0), (body * 0.9, body * 0.95), one(rig["spine"])),
               ((0, leg + 0.04 * h, 0.4 * h), (body, body * 1.1), one(rig["chest"])),
               ((0, leg + 0.12 * h, 0.58 * h), (body * 0.55, body * 0.6), one(rig["neck"]))],
              c["main"])
    head_at = add(rig.world[rig["head"]], (0, 0.04 * h, 0.02 * h))
    mesh.blob(head_at, (0.13 * h, 0.12 * h, 0.14 * h), c["main"], one(rig["head"]), rng,
              rough=0.03)
    mesh.tube([(add(head_at, (0, -0.02 * h, 0.08 * h)), (0.08 * h, 0.07 * h), one(rig["head"])),
               (add(head_at, (0, -0.04 * h, 0.22 * h)), (0.04 * h, 0.035 * h),
                one(rig["head"]))], c["light"])
    mesh.blob(add(head_at, (0, -0.035 * h, 0.235 * h)), (0.025 * h, 0.02 * h, 0.02 * h),
              c["dark"], one(rig["head"]), rng)
    for side in (1, -1):
        mesh.blob(add(head_at, (side * 0.07 * h, 0.03 * h, 0.11 * h)),
                  (0.022 * h, 0.026 * h, 0.012 * h), c["dark"], one(rig["head"]), rng)
        ear = add(head_at, (side * 0.07 * h, 0.09 * h, -0.02 * h))
        mesh.tube([(ear, (0.05 * h, 0.025 * h), one(rig["head"])),
                   (add(ear, (side * 0.02 * h, 0.1 * h, -0.01 * h)), (0.01 * h, 0.006 * h),
                    one(rig["head"]))], c["accent"])
    mesh.tube([(add(rig.world[rig["tail1"]], (0, 0, 0.03 * h)), (0.05 * h, 0.05 * h),
                one(rig["tail1"])),
               (rig.world[rig["tail2"]], (0.07 * h, 0.07 * h), blend(rig["tail1"], rig["tail2"],
                                                                    0.5)),
               (add(rig.world[rig["tail2"]], (0, 0.05 * h, -0.15 * h)), (0.02 * h, 0.02 * h),
                one(rig["tail2"]))], c["accent"])
    for z, parent, tag in ((0.4 * h, "chest", "front"), (-0.4 * h, "hips", "hind")):
        for side, s in ((1, "L"), (-1, "R")):
            x = side * body * 0.6
            upper = rig.joint(f"{tag}_upper_{s}", (x, leg - 0.04 * h, z), parent)
            lower = rig.joint(f"{tag}_lower_{s}", (x, leg * 0.48, z + 0.01 * h),
                              f"{tag}_upper_{s}")
            paw = rig.joint(f"{tag}_paw_{s}", (x, 0.05 * h, z), f"{tag}_lower_{s}")
            r = 0.055 * h * b
            mesh.tube([(add(rig.world[upper], (0, 0.06 * h, 0)), (r * 1.3, r * 1.4), one(upper)),
                       (rig.world[lower], (r * 0.8, r * 0.8), blend(upper, lower, 0.5)),
                       (add(rig.world[paw], (0, 0.03 * h, 0)), (r * 0.65, r * 0.65),
                        one(lower))], c["main"])
            mesh.tube([(add(rig.world[paw], (0, 0.04 * h, -0.01 * h)), (r * 0.7, r * 0.7),
                        one(paw)),
                       (add(rig.world[paw], (0, 0.0, 0.05 * h)), (r * 0.8, 0.025 * h),
                        one(paw))], c["dark"])
    return mesh, rig


def lathe(mesh, profile, height, radius, colour, base=(0.0, 0.0, 0.0), wobble=None) -> None:
    rings = []
    for index, (y, r) in enumerate(profile):
        shift = wobble[index] if wobble else (0.0, 0.0)
        rings.append(((base[0] + shift[0], base[1] + y * height, base[2] + shift[1]),
                      (r * radius, r * radius), one(0)))
    mesh.tube(rings, colour)


def prop(kind, args, c, rng) -> Mesh:
    mesh, h = Mesh(), args.height
    if kind == "barrel":
        lathe(mesh, [(0, .8), (.06, .86), (.5, 1), (.94, .86), (1, .8)], h, 0.32 * h, c["hair"])
        for y in (0.15, 0.85):
            lathe(mesh, [(y - .03, .95), (y + .03, .95)], h, 0.33 * h * 1.0, c["dark"])
    elif kind == "bottle":
        lathe(mesh, [(0, .85), (.05, 1), (.5, 1), (.62, .62), (.75, .3), (.93, .3), (.95, .36)],
              h, 0.18 * h, c["main"])
        lathe(mesh, [(.93, .26), (1, .24)], h, 0.18 * h, c["hair"])
    elif kind == "lantern":
        lathe(mesh, [(0, .9), (.08, 1), (.14, .75)], h, 0.3 * h, c["dark"])
        lathe(mesh, [(.12, .62), (.4, .72), (.65, .62)], h, 0.3 * h, c["light"])
        lathe(mesh, [(.63, .82), (.7, .9), (.85, .35), (.92, .12)], h, 0.3 * h, c["dark"])
        mesh.tube([((-.12 * h, .9 * h, 0), (.02 * h, .02 * h), one(0)),
                   ((0, 1.0 * h, 0), (.02 * h, .02 * h), one(0)),
                   ((.12 * h, .9 * h, 0), (.02 * h, .02 * h), one(0))], c["dark"])
    elif kind == "mushroom":
        lathe(mesh, [(0, .9), (.1, .7), (.55, .55), (.65, .65)], h, 0.22 * h, c["light"])
        mesh.blob((0, .72 * h, 0), (.5 * h, .3 * h, .5 * h), c["accent"], one(0), rng,
                  rough=0.06, rows=5)
        for _ in range(5):
            a = rng.random() * 2 * math.pi
            mesh.blob((math.cos(a) * .3 * h, .93 * h, math.sin(a) * .3 * h),
                      (.06 * h, .03 * h, .06 * h), c["light"], one(0), rng)
    elif kind == "tree":
        wobble = [((rng.random() - .5) * .1 * h, (rng.random() - .5) * .1 * h) for _ in range(5)]
        lathe(mesh, [(0, 1.4), (.08, 1), (.3, .85), (.5, .7), (.62, .6)], h, 0.07 * h,
              c["hair"], wobble=wobble)
        for i in range(4):
            a = i * 2.1 + rng.random()
            mesh.blob((math.cos(a) * .17 * h * (i > 0), (.62 + .06 * i) * h,
                       math.sin(a) * .17 * h * (i > 0)),
                      ((.3 - .03 * i) * h, (.2 - .02 * i) * h, (.3 - .03 * i) * h),
                      c["main"], one(0), rng, rough=0.15, rows=5)
    elif kind == "rock":
        mesh.blob((0, .45 * h, 0), (.75 * h, .5 * h, .65 * h), c["dark"], one(0), rng,
                  rough=0.22, rows=6)
    return mesh
