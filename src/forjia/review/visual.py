"""Visual review against the concept art and the style bible, in two steps.

`forjia review visual CAPTURES --concept DIR` measures what a script can (exposure, contrast,
colour temperature and palette against the matching concept image), writes one side-by-side
sheet per capture (capture left, concept right, small enough to read cheaply) and a
`review.json` with an empty verdict per rubric item. A reviewer agent with vision looks at the
sheets and fills the verdicts: poses, proportions, lighting, style, how lived-in the place is and
its effects are judged by eye, never by these numbers alone.
`forjia review visual-verdict review.json` then checks that every capture has every verdict, that
each failure says where, that a pass on the place or its effects names what it saw, and that a
measured lighting flag is not waved through without a reason, and that the `reviewer` who signed
is not the `author` of the art. Verdicts of a capture whose file did
not change are kept, so an unchanged shot is not judged (and paid for) twice.
"""

from __future__ import annotations

import hashlib
import json
from pathlib import Path

from forjia.envelope import BadInput, Envelope, ToolMissing, checked
from forjia.lean.estimate import image_tokens
from forjia.locations import STATE_DIR_NAME, find_project
from forjia.review import visual_target
from forjia.review.palette import (
    DEFAULT_BIBLE,
    MIN_SHARE,
    _dominant,
    bible_palette,
    images,
    on_palette_share,
)
from forjia.texture.pack import PILLOW_HINT

RUBRIC = {
    "pose": "No broken joints, limbs through bodies or clothes, T- or A-poses in play, "
            "floating or sliding feet, hands missing what they hold, impossible neck or spine "
            "twists.",
    "proportions": "Head-to-body ratio, limb lengths and scale against doors, props and other "
                   "characters match the character sheet and the concept.",
    "lighting": "Key light direction, contrast, colour temperature and shadows match the "
                "concept; no blown highlights, crushed blacks, light leaks or missing contact "
                "shadows.",
    "style": "Palette, shapes, line weight and materials read as the style bible, not as a "
             "stock or generic look.",
    "world": "The place is in use: groups of things people made, left or use, not only ground, "
             "road, rocks and repeated plants; no large stretch of bare ground without a reason.",
    "effects": "What the player does and touches answers with a visible effect drawn in the "
               "game's style, and something in the place moves by itself unless the style bible "
               "asks for stillness.",
}
# A pass on these must name what the capture shows: "looks fine" is how an empty place got through.
NAMED = {"world": "name three or more things in it that are not ground, rocks or plants",
         "effects": "name the effect on screen and the action or thing that made it"}
RESULTS = ("pass", "fail", "n/a")
SAMPLE_PX = 256
# Landscape and portrait: a phone capture needs the height, or its text cannot be read.
PANEL, TALL_PANEL = (640, 360), (432, 960)
# Common practice thresholds on 0..1 luminance; tune per game in the bible if a look needs it.
CLIPPED_MAX = 0.03       # share of pixels at the top of the range
CRUSHED_MAX = 0.10       # share of pixels at the bottom
MEAN_DIFF_MAX = 0.20
CONTRAST_DIFF_MAX = 0.12
WARMTH_DIFF_MAX = 0.15
REVIEW_FILE = "review.json"
SHEET = "sheet-"


def _pil():
    try:
        from PIL import Image, ImageDraw
    except ImportError as exc:
        raise ToolMissing("Pillow", PILLOW_HINT, "review captures") from exc
    return Image, ImageDraw


def stats(path: Path) -> dict:
    Image, _ = _pil()
    with Image.open(path) as image:
        rgb = image.convert("RGB")
        rgb.thumbnail((SAMPLE_PX, SAMPLE_PX))
        raw = rgb.tobytes()
    count = len(raw) // 3 or 1
    lumas, warmth = [], 0.0
    for i in range(0, len(raw), 3):
        r, g, b = raw[i], raw[i + 1], raw[i + 2]
        lumas.append((0.2126 * r + 0.7152 * g + 0.0722 * b) / 255)
        warmth += (r - b) / 255
    mean = sum(lumas) / count
    std = (sum((v - mean) ** 2 for v in lumas) / count) ** 0.5
    return {"mean": round(mean, 3), "contrast": round(std, 3),
            "clipped": round(sum(v >= 0.98 for v in lumas) / count, 3),
            "crushed": round(sum(v <= 0.02 for v in lumas) / count, 3),
            "warmth": round(warmth / count, 3)}


def _match(capture: Path, concepts: dict[Path, dict], measured: dict) -> Path | None:
    if not concepts:
        return None
    stem = capture.stem.lower()
    named = [c for c in concepts if c.stem.lower() in stem or stem in c.stem.lower()]
    if named:
        return max(named, key=lambda c: len(c.stem))

    def gap(c: Path) -> float:
        other = concepts[c]
        return sum(abs(measured[k] - other[k]) for k in ("mean", "contrast", "warmth"))
    return min(concepts, key=gap)


def flags(measured: dict, concept: dict | None) -> list[str]:
    found = []
    if measured["clipped"] > CLIPPED_MAX:
        found.append(f"blown highlights: {measured['clipped']:.0%} of pixels at full white")
    if measured["crushed"] > CRUSHED_MAX:
        found.append(f"crushed shadows: {measured['crushed']:.0%} of pixels at full black")
    if concept:
        if abs(measured["mean"] - concept["mean"]) > MEAN_DIFF_MAX:
            word = "darker" if measured["mean"] < concept["mean"] else "brighter"
            found.append(f"much {word} than the concept ({measured['mean']:.2f} against "
                         f"{concept['mean']:.2f})")
        if abs(measured["contrast"] - concept["contrast"]) > CONTRAST_DIFF_MAX:
            word = "flatter" if measured["contrast"] < concept["contrast"] else "harsher"
            found.append(f"{word} contrast than the concept")
        if abs(measured["warmth"] - concept["warmth"]) > WARMTH_DIFF_MAX:
            word = "cooler" if measured["warmth"] < concept["warmth"] else "warmer"
            found.append(f"{word} light than the concept")
    return found


def sheet(capture: Path, concept: Path | None, out: Path) -> tuple[int, int]:
    Image, ImageDraw = _pil()
    with Image.open(capture) as image:
        wide, high = TALL_PANEL if image.height > image.width else PANEL
    canvas = Image.new("RGB", (wide * (2 if concept else 1), high + 20), (24, 24, 24))
    draw = ImageDraw.Draw(canvas)
    for index, (path, label) in enumerate([(capture, "capture"), (concept, "concept")]):
        if path is None:
            continue
        with Image.open(path) as image:
            panel = image.convert("RGB")
            panel.thumbnail((wide, high))
        x = index * wide + (wide - panel.width) // 2
        canvas.paste(panel, (x, 20 + (high - panel.height) // 2))
        draw.text((index * wide + 6, 4), f"{label}: {path.name}", fill=(230, 230, 230))
    canvas.save(out, quality=85)
    return canvas.size


def _shown(path: Path, root: Path) -> str:
    """A path as review.json keeps it: from the project's root, because the file is committed."""
    full = path.resolve()
    return full.relative_to(root).as_posix() if full.is_relative_to(root) else str(path)


def _sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _before(entry: dict) -> dict:
    """What a judge wrote about the last picture of this capture, or about the one before it when
    the last one was never judged."""
    scored = {"verdicts": entry.get("verdicts"),
              "scores": (entry.get("target") or {}).get("scores")}
    found = {k: v for k, v in scored.items() if isinstance(v, dict) and any(v.values())}
    return found or entry.get("before") or {}


def prepare(paths: list[str], concept: str | None, bible: str | None, out: str | None,
            target: str | None = None, references: str | None = None) -> Envelope:
    if target and target not in visual_target.TARGETS:
        raise BadInput(f"Unknown visual target '{target}'.",
                       {"targets": list(visual_target.TARGETS)})
    if references and not target:
        raise BadInput("--references needs --target: the references set the target's band.")
    reference_files = images([references]) if references else []
    if references and not reference_files:
        raise BadInput(f"No reference captures (png, jpg, webp) in {references}.")
    root = (find_project() or Path.cwd()).resolve()
    folder = Path(out) if out else root / STATE_DIR_NAME / "visual"
    captures = [c for c in images(paths)  # never a sheet this command wrote
                if not (c.name.startswith(SHEET) and c.resolve().parent == folder.resolve())]
    if not captures:
        raise BadInput("No captures (png, jpg, webp) in the given paths.")
    concept_files = images([concept]) if concept else []
    if concept and not concept_files:
        raise BadInput(f"No concept images in {concept}.")
    palette = []
    bible_path = Path(bible) if bible else (find_project() or Path.cwd()) / DEFAULT_BIBLE
    if bible_path.is_file():
        palette = bible_palette(bible_path.read_text(encoding="utf-8"))
    folder.mkdir(parents=True, exist_ok=True)
    review_path = folder / REVIEW_FILE
    old, signed = {}, {}
    if review_path.is_file():
        try:
            signed = json.loads(review_path.read_text(encoding="utf-8"))
            entries = signed.get("captures", [])
            old = {_shown(root / c["capture"], root): c for c in entries}
        except (ValueError, AttributeError, KeyError, TypeError):
            old, signed = {}, {}
    concepts = {c: stats(c) for c in concept_files}
    band = visual_target.band(target, reference_files, SAMPLE_PX) if reference_files else None
    entries, problems, tokens, kept = [], [], 0, 0
    for capture in captures:
        measured = stats(capture)
        match = _match(capture, concepts, measured)
        found = flags(measured, concepts.get(match) if match else None)
        if palette:
            share, off = on_palette_share(_dominant(capture), palette)
            measured["on_palette"] = round(share, 3)
            if share < MIN_SHARE:
                found.append(f"{share:.0%} on the bible palette; off-palette {', '.join(off)}")
        target_sheet = folder / f"{SHEET}{capture.stem}.jpg"
        size = sheet(capture, match, target_sheet)
        tokens += image_tokens(*size)
        digest = _sha(capture)
        name = _shown(capture, root)
        previous = old.get(name)
        verdicts = {item: None for item in RUBRIC}
        kept_now = bool(previous and previous.get("sha256") == digest
                        and previous.get("verdicts"))
        if kept_now:
            verdicts |= previous["verdicts"]
            kept += 1
        entry = {"capture": name, "sha256": digest,
                 "concept": _shown(match, root) if match else None,
                 "sheet": _shown(target_sheet, root),
                 "measured": measured, "flags": found, "verdicts": verdicts}
        if previous and not kept_now and (before := _before(previous)):
            entry["before"] = before  # an older picture's scores: a start for the judge, never read
        if target:
            same = previous if previous and previous.get("sha256") == digest else {}
            entry["target"] = visual_target.empty(target, capture, SAMPLE_PX,
                                                  same.get("target"), band)
        entries.append(entry)
        problems += [f"{capture.name}: {f}" for f in found]
    # The author stays; a capture without a verdict needs a reviewer who signs again.
    document = {"author": signed.get("author") or "",
                "reviewer": (signed.get("reviewer") or "") if kept == len(entries) else "",
                "rubric": RUBRIC, "palette": palette, "captures": entries}
    if target:
        document["target"] = {"name": target, "scale": "0 absent, 1 prototype, 2 competent "
                              "indie, 3 close to the target, 4 matches the target",
                              "dimensions": visual_target.TARGETS[target]}
        if band:
            document["target"]["references"] = {"folder": _shown(Path(references), root),
                                                "images": len(reference_files), "band": band}
    review_path.write_text(json.dumps(document, indent=1), encoding="utf-8")
    warnings = [] if concept_files else ["no concept art given: lighting is judged by eye only"]
    if again := [Path(e["capture"]).name for e in entries if "before" in e]:
        warnings.append(f"{len(again)} new pictures of judged captures ({', '.join(again[:8])}): "
                        "their verdicts and scores are empty. The last round's are in `before`: "
                        "look at each new sheet, then copy what still holds and score the rest")
    data = {"review": str(review_path), "sheets": [e["sheet"] for e in entries],
            "kept_verdicts": kept, "tokens_est": tokens,
            "flags": {e["capture"]: e["flags"] for e in entries if e["flags"]}}
    return checked(problems, f"{len(entries)} sheets ready in {folder}; no measured lighting or "
                   "palette problem. Fill the verdicts in review.json.",
                   f"{len(problems)} measured problems in {len(entries)} captures; fill the "
                   "verdicts in review.json.", data, warnings,
                   next=f"forjia review visual-verdict {review_path}")


def _verdict_problems(entry: dict) -> list[str]:
    name = Path(entry.get("capture", "?")).name
    found = []
    verdicts = entry.get("verdicts") or {}
    for item in RUBRIC:
        verdict = verdicts.get(item)
        if not isinstance(verdict, dict) or verdict.get("result") not in RESULTS:
            found.append(f"{name}: no {item} verdict (pass, fail or n/a)")
            continue
        note = str(verdict.get("note") or "").strip()
        if verdict["result"] == "fail":
            if not str(verdict.get("where") or "").strip() or not note:
                found.append(f"{name}: the {item} failure needs 'where' and 'note'")
            else:
                found.append(f"{name}: {item} fails at {verdict['where']}: {note}")
        elif verdict["result"] == "pass" and item in NAMED and not note:
            found.append(f"{name}: {item} passed without evidence: {NAMED[item]}")
        elif verdict["result"] == "n/a" and not note:
            found.append(f"{name}: {item} n/a needs a note (e.g. no character in the shot)")
        elif item == "lighting" and verdict["result"] == "pass" and entry.get("flags") \
                and not note:
            found.append(f"{name}: lighting passed over measured flags with no reason")
    return found


def _signature_problems(document: dict) -> list[str]:
    """Whoever made the art always finds it good, so another agent scores it."""
    author, reviewer = (str(document.get(k) or "").strip() for k in ("author", "reviewer"))
    found = [f"'{key}' must name who {did}" for key, name, did in (
        ("author", author, "made the art"),
        ("reviewer", reviewer, "looked at the sheets and wrote these verdicts")) if not name]
    if not found and author.casefold() == reviewer.casefold():
        found = ["'author' and 'reviewer' must name two different agents: whoever made the art "
                 "does not score it"]
    return found


def verdict(path: str) -> Envelope:
    file = Path(path)
    if not file.is_file():
        raise BadInput(f"Review not found: {file}.")
    try:
        document = json.loads(file.read_text(encoding="utf-8"))
    except ValueError as exc:
        raise BadInput(f"{file.name} is not valid JSON: {exc}") from exc
    entries = document.get("captures") if isinstance(document, dict) else None
    if not isinstance(entries, list) or not entries:
        raise BadInput(f"{file.name} has no captures; run forjia review visual first.")
    problems = _signature_problems(document)
    problems += [p for e in entries for p in _verdict_problems(e) + visual_target.problems(e)]
    fails = sum(1 for e in entries for v in (e.get("verdicts") or {}).values()
                if isinstance(v, dict) and v.get("result") == "fail")
    data = {"captures": len(entries), "failed_verdicts": fails}
    warnings = [f"no capture shows {what}: capture {when} before the level is called done"
                for item, what, when in (("world", "a place", "each level from the game's camera"),
                                         ("effects", "an effect", "the main action as it happens"))
                if all((e.get("verdicts") or {}).get(item, {}).get("result") == "n/a"
                       for e in entries)] if not problems else []
    reached = visual_target.summary(entries)
    passed = f"{len(entries)} captures pass every rubric item."
    if reached:
        data["target"] = reached
        passed += (f" {reached['percent']}% of the visual target; widest gaps: "
                   f"{', '.join(reached['widest_gaps'])}.")
    return checked(problems, passed, f"{len(problems)} visual problems ({fails} failed "
                   "verdicts).", data, warnings)
