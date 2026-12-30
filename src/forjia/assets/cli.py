"""CLI for the assets of a game: check files, and find, download and credit free ones."""

from __future__ import annotations

from forjia.assets import bank
from forjia.assets.check import check
from forjia.cli_common import group, leaf

GAME = "folder of the game (default: this one)"


def register(sub) -> None:
    asset = group(sub, "asset", "Validate asset files; search, download and credit free ones.")
    parser = leaf(asset, "check", "Check glTF/GLB, PNG, WAV (and more through ffprobe).",
                  lambda a: check(a.paths, a.budget, a.strict))
    parser.add_argument("paths", nargs="+", help="files or folders")
    parser.add_argument("--budget", help="game.yaml budget key, e.g. triangles_hero_character")
    parser.add_argument("--strict", action="store_true", help="treat warnings as problems")
    parser = leaf(asset, "search", "Search the free asset banks. Uses the network.",
                  lambda a: bank.search(a.query, a.type, a.source, a.style, a.max_triangles,
                                        a.min_res, a.limit, a.project))
    parser.add_argument("query")
    parser.add_argument("--type", help="textures, hdris, models, animations, sound, music or "
                        "sprites")
    parser.add_argument("--source", default="all", help="one bank (default: every one)")
    parser.add_argument("--style", choices=("realistic", "low-poly"))
    parser.add_argument("--max-triangles", type=int)
    parser.add_argument("--min-res", type=int, help="longest side of the textures, in pixels")
    parser.add_argument("--limit", type=int, default=10)
    parser.add_argument("--project", help=GAME)
    parser = leaf(asset, "download", "Download one result into the game, with its row in "
                  "docs/assets.csv. Uses the network.",
                  lambda a: bank.download(a.source, a.id, a.out, a.res, a.format, a.project,
                                          a.dry_run), dry_run=True)
    parser.add_argument("source")
    parser.add_argument("id")
    parser.add_argument("--out", default="art-source/free", help="folder inside the game")
    parser.add_argument("--res", default="2k")
    parser.add_argument("--format")
    parser.add_argument("--project", help=GAME)
    parser = leaf(asset, "licences", "Licences and credits of the external assets of the game.",
                  lambda a: bank.licences(a.project, not a.non_commercial))
    parser.add_argument("--non-commercial", action="store_true", help="the game is not sold")
    parser.add_argument("--project", help=GAME)
    network = group(sub, "network", "Can this computer reach the asset banks?")
    parser = leaf(network, "test", "Ask each bank, and say why one does not answer. Uses the "
                  "network.", lambda a: bank.network_test(a.project))
    parser.add_argument("--project", help=GAME)
