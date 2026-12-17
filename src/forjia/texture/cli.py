"""CLI for texture pack and compress."""

from __future__ import annotations

from forjia.cli_common import group, leaf
from forjia.texture.compress import BUILDERS, compress
from forjia.texture.pack import pack


def register(sub) -> None:
    texture = group(sub, "texture", "Pack and compress textures.")
    parser = leaf(texture, "pack", "Pack grayscale maps into one RGB(A) texture.",
                  lambda a: pack(a.r, a.g, a.b, a.a, a.out, a.dry_run), dry_run=True)
    for channel in ("r", "g", "b", "a"):
        parser.add_argument(f"--{channel}", required=channel in ("r", "g"),
                            help=f"grayscale image for the {channel.upper()} channel")
    parser.add_argument("--out", required=True)
    parser = leaf(texture, "compress", "Compress with toktx, basisu or astcenc.",
                  lambda a: compress(a.input, a.format, a.out, a.normal_map, a.dry_run),
                  dry_run=True)
    parser.add_argument("input")
    parser.add_argument("--format", choices=sorted(BUILDERS), required=True)
    parser.add_argument("--out")
    parser.add_argument("--normal-map", action="store_true", help="linear, normal-map mode")
