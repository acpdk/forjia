"""CLI for forjia services: optional generators that need the person's own account."""

from __future__ import annotations

from forjia.cli_common import group, leaf
from forjia.envelope import BadInput
from forjia.services import catalog, ledger, scan, tripo

BACKENDS = {"tripo": tripo}


def register(sub) -> None:
    services = group(sub, "services", "Recommended services that need the person's own account.")
    listing = leaf(services, "list", "Recommended services: use, price, terms, and the route "
                   "without an account.", lambda args: catalog.listing(args.kind))
    listing.add_argument("--kind", help="3d, voice, sound-effects, music or pixel-art")
    guide = leaf(services, "guide", "The steps of one service, from the account to the first file.",
                 lambda args: catalog.guide(args.service))
    guide.add_argument("service")
    connect = leaf(services, "connect", "Start or finish the sign-in; the person approves it in "
                   "the browser. Uses the network.",
                   lambda args: _backend(args.service).connect(args.region, args.dry_run),
                   dry_run=True)
    connect.add_argument("service")
    connect.add_argument("--region", choices=("ov", "cn"), default="ov",
                         help="Tripo: ov, or cn for an account of its mainland China site")
    status = leaf(services, "status", "Signed in or not, and the balance. Uses the network.",
                  lambda args: _backend(args.service).status())
    status.add_argument("service")
    budget = leaf(services, "budget", "Show or set the spending cap of this game.",
                  lambda args: ledger.budget(args.set, args.said, args.dry_run), dry_run=True)
    budget.add_argument("--set", type=float, metavar="USD", help="the cap the person gave")
    budget.add_argument("--said", help="the person's words that gave it")
    _register_make(services)
    scanner = leaf(services, "scan", "Fail when a service key is inside the game or a build.",
                   lambda args: scan.scan(args.paths))
    scanner.add_argument("paths", nargs="*", help="files or folders (default: this folder)")


def _register_make(services) -> None:
    make = leaf(services, "make", "Make a 3D model with a connected service, inside the cap. "
                "SPENDS MONEY; --dry-run says how much.", _make, dry_run=True)
    make.add_argument("service")
    make.add_argument("--prompt", help="the model in words")
    make.add_argument("--image", action="append", default=[],
                      help="a picture of it; repeat for up to four sides")
    make.add_argument("--model", choices=tripo.MODELS, default="H3.1")
    make.add_argument("--faces", type=int, help="most faces of the mesh")
    make.add_argument("--no-texture", action="store_true")
    make.add_argument("--rig", action="store_true", help="add an automatic skeleton")
    make.add_argument("--out", required=True, help="folder for the result")


def _backend(name: str):
    entry = catalog.get(name)
    if name not in BACKENDS:
        raise BadInput(f"forjia cannot use {entry['label']} directly yet: the person makes the "
                       "files on its site.", {"connected": sorted(BACKENDS)},
                       next=f"forjia services guide {name}")
    return BACKENDS[name]


def _make(args):
    return _backend(args.service).make(args.prompt, args.image, args.model, args.out,
                                       not args.no_texture, args.rig, args.faces, args.dry_run)
