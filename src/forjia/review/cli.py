"""CLI for review gates and the budget report."""

from __future__ import annotations

from forjia.cli_common import leaf
from forjia.review import asset_gates, loudness_gate, palette, silhouettes, visual_target
from forjia.review.budget import budget
from forjia.review.dispatch import GATES, run_gate


def register(sub) -> None:
    parser = leaf(sub, "review", "Run a craft review gate; the artifact decides pass or fail.",
                  _review)
    parser.add_argument("gate", choices=GATES)
    parser.add_argument("paths", nargs="+")
    parser.add_argument("--platform", choices=sorted(loudness_gate.TARGETS),
                        help="loudness: target platform (default from game.yaml targets)")
    parser.add_argument("--budget", help="mesh: game.yaml budget key")
    parser.add_argument("--collection", help="mesh/silhouettes: Blender collection")
    parser.add_argument("--max-px", type=int, default=asset_gates.DEFAULT_MAX_TEXTURE_PX)
    parser.add_argument("--threshold", type=float, default=silhouettes.SIMILAR_IOU,
                        help="silhouettes: IoU at which two shapes count as the same")
    parser.add_argument("--top", type=float, default=1.0, metavar="SHARE",
                        help="silhouettes: compare only this upper share of each figure (0.5 for "
                             "half-length portraits, whose filled torsos are alike)")
    parser.add_argument("--bible", help="palette, visual: style bible (default "
                        "docs/style-bible.md)")
    parser.add_argument("--concept", help="visual: concept art image or folder")
    parser.add_argument("--out", help="visual: folder for sheets and review.json "
                        "(default .forjia/visual)")
    parser.add_argument("--target", choices=list(visual_target.TARGETS),
                        help="visual: also score each capture against this visual target (a "
                        "style family of art-style-profiles, or aaa)")
    parser.add_argument("--references", help="visual: folder of the person's reference "
                        "captures; their measured band replaces the target's default caps")
    parser.add_argument("--near", type=float, default=palette.NEAR_DELTA_E,
                        help="palette: CIELAB distance that still counts as a palette colour")

    parser = leaf(sub, "budget", "Triangles, texture memory and build size against budgets.",
                  lambda a: budget(a.path, a.build))
    parser.add_argument("path", nargs="?", help="project folder (default: game.yaml folder)")
    parser.add_argument("--build", help="build artifact or folder to measure")


def _review(args):
    options = {"platform": args.platform, "budget": args.budget, "collection": args.collection,
               "max_px": args.max_px, "threshold": args.threshold, "top": args.top,
               "bible": args.bible, "near": args.near, "concept": args.concept,
               "out": args.out, "target": args.target, "references": args.references}
    return run_gate(args.gate, args.paths, options)
