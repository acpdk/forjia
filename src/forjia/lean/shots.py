"""`forjia shot reduce`: small copies of captures, only for the ones that changed.

Images are among the costliest things a model reads: a 1920x1080 PNG is about 2,700 visual
tokens on Claude, a 768x432 copy about 450. This command writes downscaled copies to an output
folder and skips captures that look the same as last time (a perceptual difference hash, so
noise and compression do not count as change). A flat single-colour capture is always kept
and reported, because it usually means a broken camera or renderer. --full copies every
capture at full size. Needs Pillow (`forjia[images]`).
"""

from __future__ import annotations

import json
from pathlib import Path

from forjia.envelope import BadInput, Envelope, ToolMissing, checked
from forjia.lean.estimate import image_tokens
from forjia.texture.pack import PILLOW_HINT

DEFAULT_MAX_SIDE = 768
DEFAULT_THRESHOLD = 6           # of 64 hash bits; common practice for "visibly the same"
HASH_SIZE = 8
INDEX = "index.json"
SUFFIXES = {".png", ".jpg", ".jpeg", ".webp", ".bmp"}


def _pil():
    try:
        from PIL import Image
    except ImportError as exc:
        raise ToolMissing("Pillow", PILLOW_HINT, "reduce captures") from exc
    return Image


def dhash(image) -> str:
    """64-bit difference hash: is each pixel brighter than its right neighbour, at 9x8."""
    small = image.convert("L").resize((HASH_SIZE + 1, HASH_SIZE))
    pixels = small.tobytes()
    bits = 0
    for row in range(HASH_SIZE):
        for col in range(HASH_SIZE):
            left = pixels[row * (HASH_SIZE + 1) + col]
            right = pixels[row * (HASH_SIZE + 1) + col + 1]
            bits = bits << 1 | (left > right)
    return f"{bits:016x}"


def distance(first: str, second: str) -> int:
    return bin(int(first, 16) ^ int(second, 16)).count("1")


def _inputs(paths: list[str]) -> list[Path]:
    found = []
    for raw in paths:
        path = Path(raw)
        if path.is_dir():
            found += sorted(p for p in path.iterdir() if p.suffix.lower() in SUFFIXES)
        elif path.is_file():
            found.append(path)
        else:
            raise BadInput(f"Capture not found: {raw}.", {"missing": raw})
    if not found:
        raise BadInput("No images (.png, .jpg, .webp, .bmp) in the given paths.")
    return found


def _baseline_hashes(baseline: Path | None, Image) -> dict[str, str]:
    if baseline is None:
        return {}
    if not baseline.is_dir():
        raise BadInput(f"Baseline folder not found: {baseline}.")
    hashes = {}
    for path in baseline.iterdir():
        if path.suffix.lower() in SUFFIXES:
            with Image.open(path) as image:
                hashes[path.stem] = dhash(image)
    return hashes


def reduce(paths: list[str], out: str, max_side: int = DEFAULT_MAX_SIDE,
           baseline: str | None = None, threshold: int = DEFAULT_THRESHOLD,
           pixel_art: bool = False, full: bool = False, dry_run: bool = False) -> Envelope:
    Image = _pil()
    if max_side < 64:
        raise BadInput("--max-side must be at least 64 pixels.")
    sources = _inputs(paths)
    folder = Path(out)
    index_path = folder / INDEX
    previous = json.loads(index_path.read_text(encoding="utf-8")) if index_path.is_file() else {}
    reference = {**previous, **_baseline_hashes(Path(baseline) if baseline else None, Image)}
    kept, skipped, flat, before, after = [], [], [], 0, 0
    index = dict(previous)
    for source in sources:
        with Image.open(source) as image:
            image.load()
            width, height = image.size
            digest = dhash(image)
            is_flat = all(low == high for low, high in image.convert("RGB").getextrema())
            before += image_tokens(width, height)
            old = reference.get(source.stem)
            if not full and not is_flat and old and distance(old, digest) <= threshold:
                skipped.append({"name": source.name, "difference": distance(old, digest)})
                continue
            scale = 1.0 if full else min(1.0, max_side / max(width, height))
            size = (max(1, round(width * scale)), max(1, round(height * scale)))
            target = folder / (source.stem + (".png" if pixel_art or full else ".jpg"))
            if not dry_run:
                folder.mkdir(parents=True, exist_ok=True)
                resample = Image.Resampling.NEAREST if pixel_art else Image.Resampling.LANCZOS
                copy = image.convert("RGB").resize(size, resample) if scale < 1 else \
                    image.convert("RGB")
                if target.suffix == ".jpg":
                    copy.save(target, quality=85)
                else:
                    copy.save(target)
            after += image_tokens(*size)
            index[source.stem] = digest
            entry = {"name": source.name, "copy": str(target), "size": list(size),
                     "tokens_est": image_tokens(*size)}
            if old:
                entry["difference"] = distance(old, digest)
            kept.append(entry)
            if is_flat:
                flat.append(source.name)
    if not dry_run and kept:
        index_path.write_text(json.dumps(index, indent=1), encoding="utf-8")
    data = {"out": str(folder), "kept": kept, "skipped_unchanged": skipped,
            "flat": flat, "tokens": {"full_size_est": before, "sent_est": after,
                                     "saved_share": round(1 - after / before, 2) if before else 0}}
    if dry_run:
        data["dry_run"] = True
    problems = [f"{name} is a single flat colour (camera, scene or renderer broken?)"
                for name in flat]
    return checked(problems, f"{len(kept)} captures to look at in {folder}, {len(skipped)} "
                   "unchanged and skipped.",
                   f"{len(flat)} captures are a single flat colour.", data,
                   next=f"Open the files in data.kept; {INDEX} remembers them for next time.")
