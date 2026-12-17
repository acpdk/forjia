"""CLI for asset check."""

from __future__ import annotations

from forjia.assets.check import check
from forjia.cli_common import group, leaf


def register(sub) -> None:
    asset = group(sub, "asset", "Validate meshes, textures and audio files.")
    parser = leaf(asset, "check", "Check glTF/GLB, PNG, WAV (and more through ffprobe).",
                  lambda a: check(a.paths, a.budget, a.strict))
    parser.add_argument("paths", nargs="+", help="files or folders")
    parser.add_argument("--budget", help="game.yaml budget key, e.g. triangles_hero_character")
    parser.add_argument("--strict", action="store_true", help="treat warnings as problems")
