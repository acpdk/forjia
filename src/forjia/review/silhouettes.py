"""Silhouette gate: characters or props must be told apart by shape alone.

Renders (through Blender) or reads one silhouette PNG per object, then compares every pair by
intersection-over-union of their normalised masks. Pairs above the threshold read as the same
shape at a glance (common practice in character design reviews). Half-length figures share a
filled torso that hides how different the heads are: `--top` compares only the upper share.
"""

from __future__ import annotations

from itertools import combinations
from pathlib import Path

from forjia.blender.runner import run_script
from forjia.envelope import BadInput, Envelope, ToolMissing, checked
from forjia.locations import find_project
from forjia.texture.pack import PILLOW_HINT

MASK_SIZE = 64
SIMILAR_IOU = 0.85
SHEET_HEIGHT = 256


def _pillow():
    try:
        from PIL import Image
    except ImportError as exc:
        raise ToolMissing("Pillow", PILLOW_HINT, "compare silhouettes") from exc
    return Image


def _mask(image_module, path: Path, top: float = 1.0) -> list[bool]:
    with image_module.open(path) as image:
        alpha = image.convert("RGBA").getchannel("A")
    box = alpha.getbbox()
    if box is None:
        return [False] * MASK_SIZE * MASK_SIZE
    left, upper, right, lower = box
    cropped = alpha.crop((left, upper, right, upper + max(1, round((lower - upper) * top))))
    cropped = cropped.crop(cropped.getbbox())
    side = max(cropped.size)
    square = image_module.new("L", (side, side), 0)
    square.paste(cropped, ((side - cropped.width) // 2, (side - cropped.height) // 2))
    small = square.resize((MASK_SIZE, MASK_SIZE))
    return [value > 127 for value in small.getdata()]


def iou(a: list[bool], b: list[bool]) -> float:
    union = sum(x or y for x, y in zip(a, b))
    return sum(x and y for x, y in zip(a, b)) / union if union else 1.0


def _sheet(image_module, pngs: list[Path], out: Path) -> None:
    tiles = []
    for path in pngs:
        with image_module.open(path) as image:
            tile = image.convert("RGBA")
            tile.thumbnail((SHEET_HEIGHT, SHEET_HEIGHT))
            tiles.append(tile.copy())
    sheet = image_module.new("RGBA", (SHEET_HEIGHT * len(tiles), SHEET_HEIGHT), "white")
    for index, tile in enumerate(tiles):
        sheet.alpha_composite(tile, (index * SHEET_HEIGHT, SHEET_HEIGHT - tile.height))
    sheet.save(out)


def _render(blend: Path, collection: str | None, out_dir: Path) -> list[Path]:
    args = ["--out-dir", str(out_dir)] + (["--collection", collection] if collection else [])
    envelope = run_script("silhouettes", str(blend), args)
    if not envelope.ok:
        raise BadInput(envelope.summary, envelope.data)
    return [Path(s["png"]) for s in envelope.data["silhouettes"]]


def gate(path: str, collection: str | None = None, threshold: float = SIMILAR_IOU,
         top: float = 1.0) -> Envelope:
    if not 0 < top <= 1:
        raise BadInput("--top must be a share over 0 and at most 1.")
    image_module = _pillow()
    source = Path(path)
    out_dir = (find_project() or Path.cwd()) / ".forjia" / "review" / "silhouettes"
    if source.suffix.lower() == ".blend":
        pngs = _render(source, collection, out_dir / source.stem)
    elif source.is_dir():
        pngs = sorted(source.glob("*.png"))
    else:
        raise BadInput("Pass a .blend file or a folder of silhouette PNGs.")
    if len(pngs) < 2:
        raise BadInput("Need at least two silhouettes to compare.")
    masks = {p.stem: _mask(image_module, p, top) for p in pngs}
    pairs = [{"a": a, "b": b, "iou": round(iou(masks[a], masks[b]), 3)}
             for a, b in combinations(masks, 2)]
    problems = [f"{p['a']} and {p['b']} have nearly the same silhouette (IoU {p['iou']})"
                for p in pairs if p["iou"] >= threshold]
    out_dir.mkdir(parents=True, exist_ok=True)
    sheet = out_dir / f"{source.stem}-sheet.png"
    _sheet(image_module, pngs, sheet)
    return checked(problems, f"{len(pngs)} silhouettes are distinct (IoU < {threshold}).",
                   f"{len(problems)} pair(s) of silhouettes are too similar.",
                   {"sheet": str(sheet), "top": top, "pairs": pairs,
                    "silhouettes": [str(p) for p in pngs]},
                   next=f"Look at {sheet.name} with the user")
