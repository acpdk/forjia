"""CLI for forjia services: optional generators that need the person's own account."""

from __future__ import annotations

from forjia.cli_common import group, leaf
from forjia.envelope import BadInput
from forjia.services import (
    catalog,
    elevenlabs,
    keyed,
    ledger,
    retrodiffusion,
    scan,
    sketchfab,
    tripo,
)

WITH_KEY = {"elevenlabs": elevenlabs, "retro-diffusion": retrodiffusion,
            "sketchfab": sketchfab}
BACKENDS = {"tripo": tripo, **WITH_KEY}
CONNECT_WAIT_S = 300
MONEY = "SPENDS MONEY, inside the cap; --dry-run says how much."


def register(sub) -> None:
    services = group(sub, "services", "Recommended services that need the person's own account.")
    listing = leaf(services, "list", "Recommended services: use, price, terms, and the route "
                   "without an account.", lambda args: catalog.listing(args.kind))
    listing.add_argument("--kind", help="3d, voice, sound-effects, music or pixel-art")
    guide = leaf(services, "guide", "The steps of one service, from the account to the first file.",
                 lambda args: catalog.guide(args.service))
    guide.add_argument("service")
    _register_account(services)
    budget = leaf(services, "budget", "Show or set the spending cap of this game.",
                  lambda args: ledger.budget(args.set, args.said, args.dry_run), dry_run=True)
    budget.add_argument("--set", type=float, metavar="USD", help="the cap the person gave")
    budget.add_argument("--said", help="the person's words that gave it")
    make = group(services, "make", f"Make a file with a connected service. {MONEY}")
    _register_tripo(make)
    _register_elevenlabs(make)
    _register_retro_diffusion(make)
    scanner = leaf(services, "scan", "Fail when a service key is inside the game or a build.",
                   lambda args: scan.scan(args.paths))
    scanner.add_argument("paths", nargs="*", help="files or folders (default: this folder)")


def _register_account(services) -> None:
    connect = leaf(services, "connect", "Start or finish the sign-in. Tripo: the person approves "
                   "it in the browser. The others: it opens a page of this computer and waits for "
                   "the key. Uses the network.", _connect, dry_run=True)
    connect.add_argument("service")
    connect.add_argument("--region", choices=("ov", "cn"),
                         help="Tripo: ov (default), or cn for an account of its mainland China "
                         "site")
    connect.add_argument("--wait", type=float, metavar="SECONDS",
                         help=f"how long to wait for the key (default {CONNECT_WAIT_S})")
    disconnect = leaf(services, "disconnect", "Delete the key of a service from this computer.",
                      lambda args: keyed.disconnect(_with_key(args.service)))
    disconnect.add_argument("service")
    status = leaf(services, "status", "Connected or not, and the balance or plan. Uses the "
                  "network.", lambda args: BACKENDS[_known(args.service)].status())
    status.add_argument("service")
    options = leaf(services, "options", "The voices of ElevenLabs or the styles of Retro Diffusion "
                   "that the account can use. Uses the network.",
                   lambda args: WITH_KEY[_with_key(args.service)].options(args.search))
    options.add_argument("service")
    options.add_argument("--search", help="only those with this text")


def _register_tripo(make) -> None:
    parser = leaf(make, "tripo", f"A 3D model. {MONEY}", lambda args: tripo.make(
        args.prompt, args.image, args.model, args.out, not args.no_texture, args.rig, args.faces,
        args.dry_run), dry_run=True)
    parser.add_argument("--prompt", help="the model in words")
    parser.add_argument("--image", action="append", default=[],
                        help="a picture of it; repeat for up to four sides")
    parser.add_argument("--model", choices=tripo.MODELS, default="H3.1")
    parser.add_argument("--faces", type=int, help="most faces of the mesh")
    parser.add_argument("--no-texture", action="store_true")
    parser.add_argument("--rig", action="store_true", help="add an automatic skeleton")
    parser.add_argument("--out", required=True, help="folder for the result")


def _register_elevenlabs(make) -> None:
    parser = leaf(make, "elevenlabs", f"Speech, a sound effect or music. {MONEY}",
                  elevenlabs.make, dry_run=True)
    parser.add_argument("--kind", required=True, choices=("voice", "sound-effects", "music"))
    parser.add_argument("--prompt", required=True,
                        help="the words to say, or the sound or music described")
    parser.add_argument("--voice", help="voice: its id, from forjia services options elevenlabs")
    parser.add_argument("--model", choices=tuple(elevenlabs.VOICE_USD_PER_1000),
                        help="voice (default eleven_v4)")
    parser.add_argument("--language", help="voice: code of the language, such as es")
    parser.add_argument("--seconds", type=float, help="sound-effects and music: the length")
    parser.add_argument("--loop", action="store_true", help="sound-effects: repeats with no seam")
    parser.add_argument("--vocals", action="store_true",
                        help="music: may have singing (default: instruments only)")
    parser.add_argument("--format", choices=elevenlabs.FORMATS, default="mp3_44100_128",
                        help="mp3 at 192 needs the Creator plan and WAV the Pro plan")
    parser.add_argument("--out", required=True, help="the file to write")


def _register_retro_diffusion(make) -> None:
    parser = leaf(make, "retro-diffusion", f"Pixel art. {MONEY}", retrodiffusion.make,
                  dry_run=True)
    parser.add_argument("--prompt", default="", help="the subject in words")
    parser.add_argument("--style", required=True,
                        help="from forjia services options retro-diffusion")
    parser.add_argument("--size", required=True, metavar="WxH", help="in pixels")
    parser.add_argument("--count", type=int, default=1, help="how many pictures")
    parser.add_argument("--reference", action="append", default=[], metavar="PNG",
                        help="a picture to stay consistent with; repeat for more")
    parser.add_argument("--input", metavar="PNG", help="the picture to change or animate")
    parser.add_argument("--strength", type=float, help="0 to 1: how much --input changes")
    parser.add_argument("--extra-prompt", help="advanced tilesets: the second ground")
    parser.add_argument("--extra-input", metavar="PNG",
                        help="advanced tilesets: the picture of the second ground")
    parser.add_argument("--palette", metavar="PNG", help="a picture with the only colours to use")
    parser.add_argument("--transparent", action="store_true", help="no background")
    parser.add_argument("--tile", choices=("x", "y", "xy"), help="repeats with no seam")
    parser.add_argument("--frames", type=int, choices=(4, 6, 8, 10, 12, 16), help="animations")
    parser.add_argument("--sheet", action="store_true",
                        help="animations: a sheet of frames instead of a GIF")
    parser.add_argument("--seed", type=int)
    parser.add_argument("--out", required=True,
                        help="the file to write; more pictures get _2, _3")


def _known(name: str) -> str:
    catalog.get(name)
    return name


def _with_key(name: str) -> str:
    if _known(name) not in WITH_KEY:
        raise BadInput(f"{name} does not work with a key kept by forjia, and has no list of "
                       "options.", {"services": sorted(WITH_KEY)})
    return name


def _connect(args):
    name = _known(args.service)
    if name == "tripo":
        if args.wait is not None:
            raise BadInput("--wait is not for tripo: run connect again after the person approves.")
        return tripo.connect(args.region or "ov", args.dry_run)
    if args.region:
        raise BadInput("--region is only for tripo.")
    return WITH_KEY[name].connect(args.wait if args.wait is not None else CONNECT_WAIT_S,
                                  args.dry_run)
