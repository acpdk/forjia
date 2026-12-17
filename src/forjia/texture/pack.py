"""`forjia texture pack`: pack grayscale maps into the channels of one texture (ORM, mask maps)."""

from __future__ import annotations

from pathlib import Path

from forjia.envelope import BadInput, Envelope, ToolMissing, ok

PILLOW_HINT = "uv tool install --force 'forjia[images]'  (or: pip install Pillow)"
CHANNEL_DEFAULTS = {"r": 0, "g": 0, "b": 0, "a": 255}


def _pillow():
    try:
        from PIL import Image
    except ImportError as exc:
        raise ToolMissing("Pillow", PILLOW_HINT, "pack textures") from exc
    return Image


def _channel(image_module, source: str | None, size, default: int):
    if source is None:
        return image_module.new("L", size, default) if size else None
    path = Path(source)
    if not path.is_file():
        raise BadInput(f"Not found: {source}")
    try:
        return image_module.open(path).convert("L")
    except (OSError, ValueError) as exc:  # Pillow's UnidentifiedImageError is an OSError
        raise BadInput(f"{source} is not an image Pillow can read: {exc}") from exc


def pack(r: str, g: str, b: str, a: str | None, out: str, dry_run: bool = False) -> Envelope:
    image_module = _pillow()
    sources = {"r": r, "g": g, "b": b, "a": a}
    loaded = {k: _channel(image_module, v, None, 0) for k, v in sources.items() if v}
    sizes = {k: img.size for k, img in loaded.items()}
    if len(set(sizes.values())) > 1:
        raise BadInput("All channel images must have the same size.", {"sizes": sizes})
    size = next(iter(sizes.values()))
    channels = [loaded.get(k) or image_module.new("L", size, CHANNEL_DEFAULTS[k])
                for k in ("r", "g", "b", "a")]
    mode = "RGBA" if a else "RGB"
    target = Path(out)
    if not dry_run:
        target.parent.mkdir(parents=True, exist_ok=True)
        image_module.merge(mode, channels[: len(mode)]).save(target)
    verb = "Would pack" if dry_run else "Packed"
    return ok(f"{verb} {len(loaded)} map(s) into {target.name} ({mode}, {size[0]}x{size[1]}).",
              {"out": str(target), "mode": mode, "size": list(size), "dry_run": dry_run},
              next=f"forjia asset check {target}")
