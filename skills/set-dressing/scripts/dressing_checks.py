"""Geometry and rules shared by dress_place.py. Units are metres and degrees; Y is up.

A placement is a dict: id, group, model, variant, tier, pos [x, y, z] of the centre of its base,
yaw, size [width, height, depth], and optional on (id it rests on), wall, grounded, aligned, solid.
"""

from __future__ import annotations

import math
from itertools import pairwise

TIERS = ("large", "medium", "small")
STORY = ("who", "happened", "now")
MIN_WORDS = 4          # a story line shorter than this names a mood, not a fact
COPY_DISTANCE = 4.0    # two equal copies this close are seen together
COPY_YAW = 20.0        # and read as copies when their turn differs by less than this
MAX_SHARE = 0.35       # of the large and medium things that may be one model
EVEN_SPREAD = 1.2      # Clark-Evans ratio: 1 is random, 2.15 a perfect hexagonal grid
BARE_REACH = 6.0       # a walk whose edge is this far from anything placed reads as empty
MIN_WEAR = 3
TOUCH = 0.03           # overlap in metres that still counts as touching


def corners(p: dict, grow: float = 0.0) -> list[tuple[float, float]]:
    a = math.radians(p["yaw"])
    ux, uz = math.cos(a), -math.sin(a)
    w, d = p["size"][0] / 2 + grow, p["size"][2] / 2 + grow
    x, z = p["pos"][0], p["pos"][2]
    return [(x + sx * w * ux - sz * d * uz, z + sx * w * uz + sz * d * ux)
            for sx, sz in ((-1, -1), (1, -1), (1, 1), (-1, 1))]


def overlap(a: dict, b: dict) -> bool:
    """True when two boxes share more than a touch of space."""
    if (a["pos"][1] + a["size"][1] <= b["pos"][1] + TOUCH
            or b["pos"][1] + b["size"][1] <= a["pos"][1] + TOUCH):
        return False
    ca, cb = corners(a, -TOUCH / 2), corners(b, -TOUCH / 2)
    for box in (a, b):
        r = math.radians(box["yaw"])
        for ax, az in ((math.cos(r), -math.sin(r)), (math.sin(r), math.cos(r))):
            pa = [x * ax + z * az for x, z in ca]
            pb = [x * ax + z * az for x, z in cb]
            if max(pa) <= min(pb) or max(pb) <= min(pa):
                return False
    return True


def footprint_distance(p: dict, x: float, z: float) -> float:
    a = math.radians(p["yaw"])
    dx, dz = x - p["pos"][0], z - p["pos"][2]
    along = abs(dx * math.cos(a) - dz * math.sin(a)) - p["size"][0] / 2
    across = abs(dx * math.sin(a) + dz * math.cos(a)) - p["size"][2] / 2
    return math.hypot(max(along, 0), max(across, 0))


def walk_points(path: dict, step: float = 0.1) -> list[tuple[float, float]]:
    points = path["points"]
    out = []
    for (x0, z0), (x1, z1) in pairwise(points):
        n = max(1, math.ceil(math.hypot(x1 - x0, z1 - z0) / step))
        out += [(x0 + (x1 - x0) * i / n, z0 + (z1 - z0) * i / n) for i in range(n + 1)]
    return out


def blocks(p: dict, path: dict) -> bool:
    """True when a thing below head height stands inside the walking width of a path."""
    if p["pos"][1] > 2.2 or not p.get("solid", p["tier"] != "small"):
        return False
    return any(footprint_distance(p, x, z) < path["width"] / 2 for x, z in walk_points(path))


def even_spread(points: list[tuple[float, float]], area: float) -> float:
    """Clark and Evans (1954): mean nearest distance over the one a random scatter would have."""
    near = [min(math.dist(a, b) for j, b in enumerate(points) if j != i)
            for i, a in enumerate(points)]
    return (sum(near) / len(near)) / (0.5 / math.sqrt(len(points) / area))


def turn_between(a: dict, b: dict) -> float:
    diff = abs(a["yaw"] - b["yaw"]) % 360
    return min(diff, 360 - diff)


def spec_problems(spec: dict) -> list[str]:
    found = []
    story = spec.get("story", {})
    for key in STORY:
        if len(str(story.get(key, "")).split()) < MIN_WORDS:
            found.append(f"story.{key} must be a fact of at least {MIN_WORDS} words")
    groups = spec["groups"]
    for group in groups:
        if len(str(group.get("why", "")).split()) < MIN_WORDS:
            found.append(f"group {group['id']}: 'why' must say who left these things here and why")
    if not any(g.get("trace") for g in groups):
        found.append("no group has 'trace': true: nothing shows what happened (story.happened)")
    wear = [w for w in spec.get("wear", []) if w.get("where") and w.get("cause")]
    if len(wear) < MIN_WEAR:
        found.append(f"{len(wear)} wear mark(s) with 'where' and 'cause' (min {MIN_WEAR})")
    return found


def copy_problems(items: list[dict]) -> list[str]:
    found = []
    for i, a in enumerate(items):
        for b in items[i + 1:]:
            same = a["model"] == b["model"] and a.get("variant", 0) == b.get("variant", 0)
            if (same and a["tier"] != "small" and not (a.get("aligned") and b.get("aligned"))
                    and math.dist(a["pos"], b["pos"]) < COPY_DISTANCE
                    and turn_between(a, b) < COPY_YAW):
                found.append(f"{a['id']} and {b['id']} are the same {a['model']} with the same "
                             "turn, seen together: use another variant, turn it, or open, break "
                             "or cover one ('aligned': true for things people do line up)")
    big = [p for p in items if p["tier"] != "small" and not p.get("aligned")]
    for model in sorted({p["model"] for p in big}):
        share = sum(p["model"] == model for p in big) / len(big)
        if len(big) >= 6 and share > MAX_SHARE:
            found.append(f"{share:.0%} of the large and medium things are {model} "
                         f"(max {MAX_SHARE:.0%}): add other things the same person would leave")
    return found


def standing_problems(items: list[dict]) -> list[str]:
    found = []
    by_id = {p["id"]: p for p in items}
    for p in items:
        if p.get("wall") or p.get("grounded"):
            continue
        host = by_id.get(p.get("on") or "")
        if host is None:
            if abs(p["pos"][1]) > TOUCH:
                found.append(f"{p['id']} floats at {p['pos'][1]:.2f} m: rest it on the ground or "
                             "on another thing ('on'), or export 'grounded': true on terrain")
        elif (footprint_distance(host, p["pos"][0], p["pos"][2]) > 0
              or abs(host["pos"][1] + host["size"][1] - p["pos"][1]) > TOUCH):
            found.append(f"{p['id']} does not rest on {host['id']}")
    for i, a in enumerate(items):
        found += [f"{a['id']} goes through {b['id']}" for b in items[i + 1:]
                  if "small" not in (a["tier"], b["tier"]) and overlap(a, b)]
    return found


def layout_problems(spec: dict, items: list[dict]) -> tuple[list[str], dict]:
    found = []
    counts = {tier: sum(p["tier"] == tier for p in items) for tier in TIERS}
    for tier in TIERS:
        if not counts[tier]:
            found.append(f"no {tier} things: a lived-in place has all three sizes")
    if counts["small"] < counts["medium"]:
        found.append(f"{counts['small']} small things for {counts['medium']} medium ones: small "
                     "things (tins, papers, tools) are what makes it look used")
    (x0, z0), (x1, z1) = spec["bounds"]
    floor = [(p["pos"][0], p["pos"][2]) for p in items if not p.get("on") and not p.get("wall")]
    spread = None
    if len(floor) >= 8:
        spread = round(even_spread(floor, abs((x1 - x0) * (z1 - z0))), 2)
        if spread > EVEN_SPREAD:
            found.append(f"things are spread evenly (ratio {spread}, max {EVEN_SPREAD}): people "
                         "leave things in groups with empty floor between them")
    for path in spec.get("paths", []):
        found += [f"{p['id']} blocks the path {path['id']}" for p in items if blocks(p, path)]
        reach = path["width"] / 2 + path.get("reach", BARE_REACH)
        bare = [(x, z) for x, z in walk_points(path, 1.0)
                if all(footprint_distance(p, x, z) > reach for p in items)
                and not any(math.dist((x, z), r["at"]) <= r["radius"]
                            for r in spec.get("rest", []))]
        if bare:
            found.append(f"path {path['id']} is bare around {bare[0][0]:.1f}, {bare[0][1]:.1f}: "
                         "dress it, or list it in 'rest' with its reason")
    return found, {"counts": counts, "even_spread": spread}


def all_problems(spec: dict, items: list[dict]) -> tuple[list[str], dict]:
    layout, numbers = layout_problems(spec, items)
    return (spec_problems(spec) + copy_problems(items) + standing_problems(items) + layout,
            {"things": len(items), "models": len({p["model"] for p in items}), **numbers})
