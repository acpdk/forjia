"""CLI for blender run and export."""

from __future__ import annotations

from forjia.blender.export import ENGINES, export
from forjia.blender.runner import DEFAULT_TIMEOUT_S, run_script
from forjia.cli_common import group, leaf


def register(sub) -> None:
    blender = group(sub, "blender", "Run scripts in Blender without a UI.")
    parser = leaf(blender, "run", "Run a bundled script (render, optimize, mesh_report, "
                  "silhouettes, export_for_engine) or a path; returns its "
                  "FORJIA_RESULT JSON.", _run)
    parser.add_argument("script")
    parser.add_argument("--blend", help=".blend file to open first")
    parser.add_argument("--timeout", type=float, default=DEFAULT_TIMEOUT_S)
    parser.add_argument("--user-prefs", action="store_true",
                        help="load the user's preferences and add-ons (default: factory)")
    parser.add_argument("script_args", nargs="*",
                        help="arguments after -- are passed to the script")

    parser = leaf(sub, "export", "Export a .blend with the engine's preset and naming checks.",
                  lambda a: export(a.asset, a.engine, a.out, a.collection, a.dry_run),
                  dry_run=True)
    parser.add_argument("asset")
    parser.add_argument("--engine", choices=ENGINES, required=True)
    parser.add_argument("--out", help="output folder (default: export/<engine> next to the file)")
    parser.add_argument("--collection", help="only export this collection")


def _run(args):
    return run_script(args.script, args.blend, args.script_args, args.timeout,
                      not args.user_prefs)
