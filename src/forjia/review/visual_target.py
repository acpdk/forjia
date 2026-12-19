"""Score captures against a visual target, such as a style family's target or AAA, honestly.

`forjia review visual CAPTURES --target NAME` (a style family of `art-style-profiles`, or `aaa`)
adds to each capture of `review.json` an empty score per target dimension and the measures a
script can take: detail (share of pixels on a strong edge), value spread (5th to 95th
percentile of luminance), mean saturation and, when the target caps them, colour count and the
whole-number pixel grid. With `--references DIR` the person's own reference captures are
measured too, and their band replaces the default thresholds. A reviewer with vision scores
each dimension from 0 to 4 against the written target (`visual-review`'s style rubric), says
what it sees and what is missing. `forjia review visual-verdict` then checks that every
dimension is scored, that every score under 4 names its gap, and that no score claims more
than the measures allow. A low score is not a failure: the target is a goal to aim at, and the
verdict reports how far each capture is from it.
"""

from __future__ import annotations

from pathlib import Path

from forjia.review.style_targets import STYLE_CAPS, STYLE_TARGETS

TARGETS = {
    "aaa": {
        "detail": "Detail density and set dressing: layered props, debris, wear and clutter at "
                  "three distances; no empty floors or bare walls.",
        "materials": "PBR materials with wear: roughness that varies, grime in crevices, "
                     "edges worn by hands and weather, no plastic or uniform surfaces.",
        "atmosphere": "Volumetric light and atmospheric fog: light shafts, height fog, distance "
                      "that fades into haze, a motivated key light.",
        "vegetation": "Dense vegetation: grass, ferns, ivy and trees in layers that move, "
                      "growing into ruins and paths.",
        "sky": "Dynamic sky: volumetric clouds with light through gaps, a sun or glow that "
               "lights the scene, weather that matches the ground.",
        "depth": "Depth and scale: a near frame, a readable middle and a far landmark, with "
                 "people or doors that show how big the world is.",
        "wet-particles": "Wet surfaces and particles: reflections on wet ground, puddles, "
                         "snow, rain, embers, falling leaves or drops on the lens.",
        "composition": "Cinematic composition: a clear subject, leading lines, framing by the "
                       "foreground, a lens that feels like a camera.",
    },
    **STYLE_TARGETS,
}
SCORE_MAX = 4
MAX_NA = 2  # an interior may skip sky and vegetation; more n/a hides the gap
# Caps measured on six reference captures of current realistic games (edge share 0.21 to 0.31,
# value spread 0.58 to 0.89) against a sheet of prototype models made by a run
# (0.12 and 0.33); a score
# of 3 or 4 needs the capture to be inside the reference band, with some margin.
CAPS = {"aaa": {"detail": ("edge_share", "min", 0.18), "atmosphere": ("value_spread", "min", 0.55)},
        **STYLE_CAPS}
EDGE_STEP = 24 / 255  # luminance step that counts as an edge between neighbouring pixels
BAND_MEASURES = ("edge_share", "value_spread", "mean_saturation")  # survive JPEG references
BAND_MARGIN = 0.15  # 0.18 against the AAA references' 0.21: the same margin for any band
MAX_COUNTED = 65536  # colours counted exactly up to this; more reads as MAX_COUNTED + 1
GRID_SCALES = range(12, 1, -1)  # whole-number scales tried, largest first
GRID_SHARE = 0.9  # share of colour edges on the grid (art-style-profiles, common practice)
GRID_LINES = 240  # rows and columns sampled for the grid test


def _grid_scale(image) -> int:
    """Largest whole-number scale whose grid holds GRID_SHARE of colour edges on both axes."""
    rgb = image.convert("RGB")
    width, height = rgb.size
    pixels = rgb.load()
    shares = []
    for horizontal in (True, False):
        lines, length = (height, width) if horizontal else (width, height)
        found = []
        for line in range(0, lines, max(1, lines // GRID_LINES)):
            before = pixels[0, line] if horizontal else pixels[line, 0]
            for pos in range(1, length):
                here = pixels[pos, line] if horizontal else pixels[line, pos]
                if here != before:
                    found.append(pos)
                before = here
        shares.append(found)
    if not all(shares):
        return 1
    for scale in GRID_SCALES:
        if all(max(sum(1 for p in edges if p % scale == r) for r in range(scale)) / len(edges)
               >= GRID_SHARE for edges in shares):
            return scale
    return 1


def measures(path: Path, sample_px: int, wanted: tuple[str, ...] = ()) -> dict:
    """Edge share, value spread and mean saturation; colours and grid_scale when wanted."""
    from PIL import Image  # Pillow is checked by visual.prepare before this is called
    with Image.open(path) as image:
        extra = {}
        if "colours" in wanted:
            counted = image.convert("RGB").getcolors(MAX_COUNTED)
            extra["colours"] = len(counted) if counted else MAX_COUNTED + 1
        if "grid_scale" in wanted:
            extra["grid_scale"] = _grid_scale(image)
        small = image.convert("RGB")
        small.thumbnail((sample_px, sample_px))
        grey = small.convert("L")
        width, height = grey.size
        raw = grey.tobytes()
        hsv = small.convert("HSV").tobytes()
    edges = total = 0
    for y in range(height - 1):
        row, below = y * width, (y + 1) * width
        for x in range(width - 1):
            step = abs(raw[row + x] - raw[row + x + 1]) + abs(raw[row + x] - raw[below + x])
            edges += step >= EDGE_STEP * 255
            total += 1
    values = sorted(raw)
    pick = lambda f: values[int(f * (len(values) - 1))] / 255  # noqa: E731
    saturation = sum(hsv[1::3]) / (255 * (len(hsv) // 3 or 1))
    return {"edge_share": round(edges / (total or 1), 3),
            "value_spread": round(pick(0.95) - pick(0.05), 3),
            "mean_saturation": round(saturation, 3), **extra}


def _wanted(name: str) -> tuple[str, ...]:
    return tuple(measure for measure, _, _ in CAPS.get(name, {}).values())


def band(name: str, references: list[Path], sample_px: int) -> dict:
    """Low and high of each measure over the person's reference captures."""
    found = [measures(path, sample_px, _wanted(name)) for path in references]
    return {key: [min(m[key] for m in found), max(m[key] for m in found)]
            for key in BAND_MEASURES}


def threshold(cap: tuple[str, str, float], band_found: dict | None) -> float:
    """The cap's threshold, or the reference band's edge with a margin when the person gave one."""
    measure, kind, value = cap
    if not band_found or measure not in band_found:
        return value
    low, high = band_found[measure]
    return round(low * (1 - BAND_MARGIN), 3) if kind == "min" \
        else round(high * (1 + BAND_MARGIN), 3)


def empty(name: str, path: Path, sample_px: int, previous: dict | None,
          band_found: dict | None = None) -> dict:
    kept = (previous or {}).get("scores") if (previous or {}).get("name") == name else None
    entry = {"name": name, "measured": measures(path, sample_px, _wanted(name)),
             "scores": kept or {item: None for item in TARGETS[name]}}
    if band_found:
        entry["band"] = band_found
    return entry


def problems(entry: dict) -> list[str]:
    target = entry.get("target")
    if not target:
        return []
    name = Path(entry.get("capture", "?")).name
    dims = TARGETS.get(target.get("name"))
    if dims is None:
        return [f"{name}: unknown visual target {target.get('name')!r}"]
    scores, measured, found, skipped = target.get("scores") or {}, target.get("measured") or {}, \
        [], 0
    for item in dims:
        score = scores.get(item)
        if not isinstance(score, dict):
            found.append(f"{name}: no {item} score against the {target['name']} target")
            continue
        value = score.get("score")
        evidence = str(score.get("evidence") or "").strip()
        gap = str(score.get("gap") or "").strip()
        if value == "n/a":
            skipped += 1
            if not evidence:
                found.append(f"{name}: {item} n/a needs evidence (e.g. interior, no sky)")
            continue
        if isinstance(value, bool) or not isinstance(value, int) or not 0 <= value <= SCORE_MAX:
            found.append(f"{name}: {item} score must be 0 to {SCORE_MAX} or n/a")
            continue
        if not evidence:
            found.append(f"{name}: {item} score {value} needs evidence (what the capture shows)")
        if value < SCORE_MAX and not gap:
            found.append(f"{name}: {item} score {value} needs the gap (what is missing for "
                         f"{SCORE_MAX})")
        cap = CAPS[target["name"]].get(item)
        if cap and value >= 3 and cap[0] in measured:
            limit = threshold(cap, target.get("band"))
            over = measured[cap[0]] < limit if cap[1] == "min" else measured[cap[0]] > limit
            if over:
                side = "under" if cap[1] == "min" else "over"
                found.append(f"{name}: {item} scored {value} but {cap[0]} is "
                             f"{measured[cap[0]]}, {side} the {limit} the target needs; "
                             "score 2 at most")
    if skipped > MAX_NA:
        found.append(f"{name}: {skipped} target dimensions n/a; at most {MAX_NA}")
    return found


def summary(entries: list[dict]) -> dict | None:
    """Percent of the target reached per capture and overall, and the widest gaps."""
    per, totals = {}, {}
    for entry in entries:
        target = entry.get("target") or {}
        values = {k: v.get("score") for k, v in (target.get("scores") or {}).items()
                  if isinstance(v, dict) and isinstance(v.get("score"), int)
                  and not isinstance(v.get("score"), bool)}
        if not values:
            continue
        per[Path(entry["capture"]).name] = round(100 * sum(values.values())
                                                 / (SCORE_MAX * len(values)))
        for key, value in values.items():
            totals.setdefault(key, []).append(value)
    if not per:
        return None
    means = {k: sum(v) / len(v) for k, v in totals.items()}
    return {"percent": round(sum(per.values()) / len(per)), "per_capture": per,
            "widest_gaps": sorted(means, key=means.get)[:3]}
