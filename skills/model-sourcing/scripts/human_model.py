#!/usr/bin/env python3
"""Build a realistic person, or a creature with a human body, as a rigged and animated .glb.

  python human_model.py list                                 the base, hair, clothes, skins, shapes
  python human_model.py recipe adult --out art-source/<id>/<id>.json
  python human_model.py build art-source/kane/kane.json --out characters/kane/kane.glb
  python model_preview.py characters/kane/kane.glb --out kane.png --clips

The body is MakeHuman's: real anatomy, hands and face, about 1,000 shape controls, photographic
skins, 23 hair models, 27 outfits and 6 pairs of shoes, all CC0, downloaded once (131 MB with the
animations) and then used offline. The same body stretched past human limits gives orcs, goblins,
zombies, elves, demons and aliens. The clips are hand-made CC0 animations moved to this skeleton.
Copy the base, set every field from the game's character sheet, build, look at the preview,
repeat. The spec format is in references/people-and-creatures.md.

A character is always dressed: with no outfit it gets trousers, and a shirt unless it is a male
adult. The .glb is glTF 2.0: Y up, front +Z, metres, origin at the feet, no extensions.
Prints one JSON object with --json. --dry-run writes nothing. Exit codes: 0 written, 1 a check
failed (nothing written), 2 bad input. Python 3.10+. The close finish (the default) needs Pillow
and numpy (`uv run --with pillow --with numpy python human_model.py ...`); --finish plain needs only
the standard library and is for crowds and characters seen from far.
"""

from __future__ import annotations

import argparse
import json
import re
import sys
import traceback
from pathlib import Path

import model_packs as packs
from human_person import MOTIONS, Person
from kit_spec import TEXTURES
from model_gltf import finish_gltf
from model_math import InputError

RECIPES = Path(__file__).resolve().parents[1] / "assets" / "people"
MAX_TRIANGLES = 80000  # a realistic hero, as in kit_spec.py
SPEC_KEYS = {"name", "about", "height", "male", "age", "muscle", "weight", "proportions", "origin",
             "shape", "expression", "size", "posture", "skin", "skin_colour", "skin_rough", "eyes",
             "eye_glow", "brows", "brow_colour",
             "lashes", "hair", "hair_colour", "outfit", "outfit_colour",
             "shoes", "shoes_colour", "hat", "covers", "gear", "palette", "materials", "clips",
             "skin_marks", "cloth", "hair_style", "faces"}
DEFAULT_CLIPS = ("idle", "walk", "run", "jump", "attack", "hit", "death")


class CheckError(Exception):
    """The model is valid but breaks a limit; nothing is written."""


def recipes() -> dict[str, dict]:
    return {p.stem: json.loads(p.read_text(encoding="utf-8"))
            for p in sorted(RECIPES.glob("*.json"))}


def read_spec(path: Path) -> dict:
    try:
        spec = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError) as exc:
        raise InputError(f"cannot read the spec {path}: {exc}") from exc
    if not isinstance(spec, dict) or set(spec) - SPEC_KEYS:
        raise InputError(f"{path}: a spec is an object with only {', '.join(sorted(SPEC_KEYS))}")
    return spec


def build(args) -> dict:
    if not args.out.lower().endswith(".glb"):
        raise InputError("--out must end in .glb")
    spec = read_spec(Path(args.spec))
    if args.height:
        spec["height"] = args.height
    name = re.sub(r"[^A-Za-z0-9_]", "_", str(spec.get("name") or Path(args.out).stem))
    if args.finish == "close":
        import model_close
        model_close.ready()
        from human_close import ClosePerson
        person = ClosePerson(spec, name, args.texture, args.detail)
    else:
        if isinstance(spec.get("outfit_colour"), dict):
            spec["outfit_colour"] = next(iter(spec["outfit_colour"].values()), None)
        person = Person(spec, name, args.texture)
    person.dress()
    if person.sheet.triangle_count > args.max_triangles:
        raise CheckError(f"{person.sheet.triangle_count} triangles, over {args.max_triangles}")
    clips = person.clips(args.clips.split(",") if args.clips else
                         spec.get("clips", DEFAULT_CLIPS))
    data = finish_gltf(name, person.sheet.tidy(), person.sheet.out, person.sheet.primitives,
                       person.rig, clips, 0.0, person.face_parts())
    if not args.dry_run:
        out = Path(args.out)
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_bytes(data)
    return {"out": args.out, "name": name, "triangles": person.sheet.triangle_count,
            "materials": len(person.sheet.doc["materials"]), "joints": len(person.rig.names),
            "animations": list(clips), "height_m": person.height, "bytes": len(data),
            "record": [packs.notice("humans"), packs.notice("creatures")],
            "written": not args.dry_run}


def listing() -> dict:
    out = {"recipes": {k: v.get("about", "") for k, v in recipes().items()},
           "clips": [*MOTIONS, "jump"]}
    folder = packs.pack_folder("humans")
    if not (folder / packs.PACKS["humans"]["check"]).is_file():
        out["more"] = "build once to download the packs; list then shows hair, clothes and shapes"
        return out
    catalog = json.loads((folder / "assets" / "catalog.json").read_text(encoding="utf-8"))
    for kind in ("hair", "outfits", "shoes", "hats", "skins", "eyes", "eyebrows"):
        out[kind] = [i["id"] for i in catalog[kind]]
    out["shapes"] = [s["id"] for g in catalog["sliders"] for s in g["sliders"]
                     if "|" not in s["id"]]
    return out


def parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(description=__doc__.split("\n\n")[0], epilog=__doc__.split(
        "\n\n", 1)[1], formatter_class=argparse.RawDescriptionHelpFormatter)
    common = argparse.ArgumentParser(add_help=False)
    common.add_argument("--json", action="store_true")
    sub_parsers = p.add_subparsers(dest="command", required=True)
    sub_parsers.add_parser("list", parents=[common])
    r = sub_parsers.add_parser("recipe", parents=[common])
    r.add_argument("recipe")
    r.add_argument("--out", required=True)
    r.add_argument("--dry-run", action="store_true")
    b = sub_parsers.add_parser("build", parents=[common])
    b.add_argument("spec")
    b.add_argument("--out", required=True)
    b.add_argument("--height", type=float, help="metres; wins over the spec")
    b.add_argument("--clips", help="comma list; wins over the spec")
    b.add_argument("--texture", type=int, choices=TEXTURES, default=512,
                   help="pixels of the generated surfaces (covers and gear)")
    b.add_argument("--finish", choices=("close", "plain"), default="close",
                   help="close: skin, cloth and hair for a camera near the character (needs Pillow "
                        "and numpy); plain: the raw model, for crowds and far away")
    b.add_argument("--detail", type=int, choices=(512, 1024, 2048), default=1024,
                   help="close finish: pixels of the outfit, the skin and the hair")
    b.add_argument("--max-triangles", type=int, default=MAX_TRIANGLES)
    b.add_argument("--dry-run", action="store_true")
    return p


def main(argv: list[str] | None = None) -> int:
    args = parser().parse_args(argv)
    try:
        if args.command == "list":
            data = listing()
            text = "\n".join(f"{k}: " + ("\n  ".join(["", *(f"{a}: {b}" for a, b in v.items())])
                                         if isinstance(v, dict) else
                                         v if isinstance(v, str) else ", ".join(v))
                             for k, v in data.items())
        elif args.command == "recipe":
            found = RECIPES / f"{args.recipe}.json"
            if args.recipe not in recipes():
                raise InputError(f"no recipe {args.recipe!r}; there are {', '.join(recipes())}")
            if not args.dry_run:
                Path(args.out).parent.mkdir(parents=True, exist_ok=True)
                Path(args.out).write_text(found.read_text(encoding="utf-8"), encoding="utf-8")
            data = {"out": args.out, "written": not args.dry_run}
            text = (f"{'Would write' if args.dry_run else 'Wrote'} {args.out}: "
                    "change it to the character sheet, then build it.")
        else:
            data = build(args)
            text = (f"{'Wrote' if data['written'] else 'Would write'} {data['out']}: "
                    f"{data['triangles']} triangles, {data['materials']} materials, "
                    f"{data['joints']} joints, clips {', '.join(data['animations'])}.")
    except (InputError, CheckError) as exc:
        code = 1 if isinstance(exc, CheckError) else 2
        print(json.dumps({"ok": False, "summary": str(exc)}) if args.json else f"error: {exc}",
              file=sys.stdout if args.json else sys.stderr)
        return code
    print(json.dumps({"ok": True, "summary": text, "data": data}, indent=2) if args.json else text)
    return 0


if __name__ == "__main__":
    try:
        sys.exit(main())
    except (ArithmeticError, AttributeError, LookupError, RecursionError, TypeError,
            ValueError) as exc:  # a value of the wrong type, or a file that is not UTF-8
        frame = traceback.extract_tb(exc.__traceback__)[-1]
        where = f"line {frame.lineno} of {Path(frame.filename).name}"
        said = f"bad input: {type(exc).__name__}: {exc} ({where})"
        print(json.dumps({"ok": False, "summary": said}) if "--json" in sys.argv else said)
        sys.exit(2)
