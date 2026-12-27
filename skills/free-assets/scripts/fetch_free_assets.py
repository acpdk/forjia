#!/usr/bin/env python3
"""Search and download free, clearly licensed game assets with no browser and no account.

Usage:
  python fetch_free_assets.py search SOURCE QUERY [--type T] [--limit N]
  python fetch_free_assets.py get SOURCE ID --out DIR [--res 2k] [--format png]
                              [--ledger docs/assets.csv] [--dry-run]

Sources (all CC0 unless noted):
  polyhaven  textures, hdris, models   https://api.polyhaven.com  (no key)
  ambientcg  materials, hdris, models  https://ambientcg.com/api/v3/assets  (no key)
  freesound  sound effects, CC0 only   https://freesound.org/apiv2  (FREESOUND_API_KEY; the
             high-quality preview is downloaded, which needs no OAuth)
  registry   GLB models               Open Source 3D Assets JSON registry on GitHub (no key;
             licence per collection, only CC0 collections are offered)
  kaykit     low-poly GLB and glTF models, some rigged with clips; ids from the bundled index,
             files from the author's GitHub repositories (no key)
  mesh2motion  animation clips for its own skeletons (human, fox, horse, bird, dragon, kaiju,
             snake, spider, shark), one small GLB each (no key); put them on the game's character
             with retarget_clips.py (blender-rigging-anim)
  opengameart  music, sound effects, 2D art, 3D art and textures uploaded as CC0, from the
             zuujis-cc0 copies on GitHub (no key; --type is required to search)

`get` saves the files under --out/<source>-<id>/ and appends one row per asset to the
asset-production-plan ledger (source=external, licence, author, url), so the release checks
find every credit. Prints one JSON object. Exit codes: 0 ok, 1 nothing found or a download
failed, 2 bad input, 3 the source needs a key that is not set. Python 3.10+, standard library.
"""

from __future__ import annotations

import argparse
import csv
import json
import os
import re
import sys
import traceback
from concurrent.futures import ThreadPoolExecutor
from html import unescape
from pathlib import Path, PurePosixPath
from urllib.parse import quote, unquote, urlencode
from urllib.request import Request, urlopen

for stream in (sys.stdout, sys.stderr):
    if hasattr(stream, "reconfigure"):
        stream.reconfigure(encoding="utf-8")

USER_AGENT = "forjia-free-assets"  # Poly Haven asks API users to identify their client
TIMEOUT_S = 300
POLYHAVEN = "https://api.polyhaven.com"
AMBIENTCG = "https://ambientcg.com/api/v3/assets"
FREESOUND = "https://freesound.org/apiv2"
REGISTRY = "https://raw.githubusercontent.com/ToxSam/open-source-3d-assets/main/data"
KAYKIT = "https://raw.githubusercontent.com/KayKit-Game-Assets"
KAYKIT_INDEX = Path(__file__).resolve().parents[1] / "assets" / "kaykit-index.json"
MESH2MOTION = "https://raw.githubusercontent.com/Mesh2Motion/mesh2motion-app/main/static/assets"
MIRROR = "https://raw.githubusercontent.com/zuujis-cc0"
MIRROR_TOPICS = {"music": "music", "sound": "sounds", "sprites": "art-2d", "models": "art-3d",
                 "textures": "game-textures"}
# The same sound in several formats is saved once; earlier is preferred (small, plays everywhere).
AUDIO = (".ogg", ".mp3", ".flac", ".wav")
MIRROR_FILES = {*AUDIO, ".png", ".jpg", ".jpeg", ".webp", ".tga", ".svg", ".gif", ".glb", ".gltf",
                ".bin", ".fbx", ".obj", ".mtl", ".dae", ".blend", ".mid", ".txt"}
MIRROR_MAX_MB = 200  # a longer download holds up the run
LEDGER_FIELDS = ("id", "name", "type", "owner_tool", "state", "milestone", "budget", "source",
                 "licence", "author", "url", "ai_tool", "references", "notes")
TYPES = {"polyhaven": {"textures", "hdris", "models"},
         "ambientcg": {"material", "hdri", "3d-model", "decal", "terrain", "plain-image"},
         "freesound": {"sound"}, "registry": {"models"}, "kaykit": {"models"},
         "mesh2motion": {"animations"},
         "opengameart": set(MIRROR_TOPICS)}
LEDGER_TYPE = {"textures": "texture", "hdris": "texture", "models": "mesh", "material": "texture",
               "hdri": "texture", "3d-model": "mesh", "decal": "texture", "terrain": "texture",
               "plain-image": "texture", "sound": "sfx", "music": "music", "sprites": "sprite",
               "animations": "animation"}


class Problem(Exception):
    code = 1


class BadInput(Problem):
    code = 2


class NeedsKey(Problem):
    code = 3


def http_get(url: str) -> bytes:
    with urlopen(Request(url, headers={"User-Agent": USER_AGENT}), timeout=TIMEOUT_S) as reply:
        return reply.read()


def get_json(url: str, opener) -> object:
    return json.loads(opener(url))


def safe_name(text: str) -> str:
    return re.sub(r"[^A-Za-z0-9._-]+", "_", text).strip("_") or "asset"


# ---------------------------------------------------------------- Poly Haven


def polyhaven_search(query: str, kind: str | None, limit: int, opener) -> list[dict]:
    kind = kind or "all"
    found = get_json(f"{POLYHAVEN}/assets?{urlencode({'type': kind})}", opener)
    words = [w.lower() for w in query.split()]
    hits = []
    for asset_id, info in found.items():
        text = " ".join([asset_id, info.get("name", ""), *info.get("tags", []),
                         *info.get("categories", [])]).lower()
        if all(w in text for w in words):
            hits.append({"id": asset_id, "name": info.get("name", asset_id),
                         "type": {0: "hdris", 1: "textures", 2: "models"}.get(info.get("type")),
                         "licence": "CC0-1.0", "authors": sorted(info.get("authors", {}))})
    hits.sort(key=lambda h: -found[h["id"]].get("download_count", 0))
    return hits[:limit]


def polyhaven_files(asset_id: str, res: str, fmt: str, opener) -> tuple[dict, list[tuple]]:
    info = get_json(f"{POLYHAVEN}/info/{quote(asset_id)}", opener)
    files = get_json(f"{POLYHAVEN}/files/{quote(asset_id)}", opener)
    wanted: list[tuple[str, str]] = []
    if "hdri" in files:
        entry = files["hdri"].get(res, {}).get(fmt if fmt in ("hdr", "exr") else "hdr")
        if entry:
            wanted.append((entry["url"], Path(entry["url"]).name))
    elif "gltf" in files and info.get("type") == 2:
        entry = files["gltf"].get(res, {}).get("gltf")
        if entry:
            wanted.append((entry["url"], Path(entry["url"]).name))
            wanted += [(dep["url"], rel) for rel, dep in entry.get("include", {}).items()]
    else:
        for map_name, by_res in files.items():
            if map_name in ("blend", "gltf", "mtlx"):
                continue
            entry = by_res.get(res, {}).get(fmt)
            if entry:
                wanted.append((entry["url"], Path(entry["url"]).name))
    meta = {"name": info.get("name", asset_id), "licence": "CC0-1.0",
            "author": ", ".join(sorted(info.get("authors", {}))) or "Poly Haven",
            "url": f"https://polyhaven.com/a/{asset_id}",
            "type": {0: "hdris", 1: "textures", 2: "models"}.get(info.get("type"), "textures")}
    return meta, wanted


# ---------------------------------------------------------------- ambientCG


def ambientcg_search(query: str, kind: str | None, limit: int, opener) -> list[dict]:
    params = {"q": query, "limit": limit, "sort": "popular"}
    if kind:
        params["type"] = kind
    data = get_json(f"{AMBIENTCG}?{urlencode(params)}", opener)
    assets = data.get("assets", data.get("foundAssets", [])) if isinstance(data, dict) else []
    return [{"id": a.get("id") or a.get("assetId"), "name": a.get("title") or a.get("id"),
             "type": a.get("type") or a.get("dataType"), "licence": "CC0-1.0",
             "authors": ["ambientCG"]} for a in assets][:limit]


def urls_in(data: object) -> list[str]:
    """Every string that looks like a URL, anywhere in a JSON value (the download block's exact
    keys are not documented, so links are found by their file name instead)."""
    if isinstance(data, str):
        return [data] if data.startswith("http") else []
    if isinstance(data, dict):
        return [u for v in data.values() for u in urls_in(v)]
    if isinstance(data, list):
        return [u for v in data for u in urls_in(v)]
    return []


def ambientcg_files(asset_id: str, res: str, fmt: str, opener) -> tuple[dict, list[tuple]]:
    params = {"id": asset_id, "include": "downloads", "limit": 1}
    data = get_json(f"{AMBIENTCG}?{urlencode(params)}", opener)
    label = f"{res.upper()}-{fmt.upper()}"
    links = [u for u in urls_in(data) if label in u and asset_id in u]
    meta = {"name": asset_id, "licence": "CC0-1.0", "author": "ambientCG",
            "url": f"https://ambientcg.com/view?id={asset_id}", "type": "material"}
    return meta, [(links[0], f"{asset_id}_{label}.zip")] if links else []


# ---------------------------------------------------------------- Freesound


def freesound_key() -> str:
    key = os.environ.get("FREESOUND_API_KEY", "").strip()
    if not key:
        raise NeedsKey("set FREESOUND_API_KEY (free key from https://freesound.org/apiv2/apply)")
    return key


def freesound_search(query: str, kind: str | None, limit: int, opener) -> list[dict]:
    params = {"query": query, "filter": 'license:"Creative Commons 0"',
              "page_size": min(limit, 150),
              "fields": "id,name,license,username,duration", "token": freesound_key()}
    data = get_json(f"{FREESOUND}/search/?{urlencode(params)}", opener)
    return [{"id": str(r["id"]), "name": r["name"], "type": "sound", "licence": "CC0-1.0",
             "authors": [r.get("username", "")], "duration": r.get("duration")}
            for r in data.get("results", [])][:limit]


def freesound_files(sound_id: str, res: str, fmt: str, opener) -> tuple[dict, list[tuple]]:
    params = {"fields": "id,name,license,username,url,previews", "token": freesound_key()}
    data = get_json(f"{FREESOUND}/sounds/{quote(sound_id)}/?{urlencode(params)}", opener)
    licence = data.get("license", "")
    if "publicdomain/zero" not in licence and licence != "Creative Commons 0":
        raise Problem(f"freesound {sound_id} is not CC0 ({data.get('license')}); pick another")
    key = "preview-hq-ogg" if fmt == "ogg" else "preview-hq-mp3"
    link = data.get("previews", {}).get(key)
    meta = {"name": data.get("name", sound_id), "licence": "CC0-1.0",
            "author": data.get("username", ""), "url": data.get("url", ""), "type": "sound"}
    suffix = ".ogg" if fmt == "ogg" else ".mp3"
    return meta, [(link, safe_name(Path(meta["name"]).stem) + suffix)] if link else []


# ---------------------------------------------------------------- Open Source 3D Assets


def registry_collections(opener) -> list[dict]:
    """The registry's CC0 collections; others are skipped so nothing needs a credit check."""
    projects = get_json(f"{REGISTRY}/projects.json", opener)
    return [p for p in projects if p.get("is_public", True)
            and str(p.get("license", "")).upper().replace("-1.0", "") == "CC0"
            and str(p.get("asset_data_file", "")).startswith("assets/")]


def registry_assets(project: dict, opener) -> list[dict]:
    path = quote(project["asset_data_file"])
    return [a for a in get_json(f"{REGISTRY}/{path}", opener)
            if a.get("is_public", True) and not a.get("is_draft")]


def registry_text(asset: dict, project: dict) -> str:
    traits = [str(t.get("value", "")) for t in asset.get("metadata", {}).get("attributes", [])
              if isinstance(t, dict)]
    return " ".join([asset.get("id", ""), asset.get("name", ""), asset.get("description", ""),
                     project.get("name", ""), project.get("description", ""), *traits]).lower()


def registry_search(query: str, kind: str | None, limit: int, opener) -> list[dict]:
    words = [w.lower() for w in query.split()]
    hits = []
    for project in registry_collections(opener):
        for asset in registry_assets(project, opener):
            if str(asset.get("format", "")).upper() == "GLB" and \
                    all(w in registry_text(asset, project) for w in words):
                hits.append({"id": asset["id"], "name": asset.get("name", asset["id"]),
                             "type": "models", "licence": "CC0-1.0",
                             "authors": [project.get("creator_id", "")],
                             "collection": project.get("name", project["id"]),
                             "thumbnail": asset.get("thumbnail_url", "")})
                if len(hits) >= limit:
                    return hits
    return hits


def registry_files(asset_id: str, res: str, fmt: str, opener) -> tuple[dict, list[tuple]]:
    for project in registry_collections(opener):
        for asset in registry_assets(project, opener):
            if asset.get("id") != asset_id:
                continue
            link = asset.get("model_file_url", "")
            if not link.startswith("https://"):
                raise Problem(f"registry {asset_id} has no https model file")
            meta = {"name": asset.get("name", asset_id), "licence": "CC0-1.0",
                    "author": project.get("creator_id", "") or project.get("name", ""),
                    "url": project.get("github_url", "") or link, "type": "models"}
            return meta, [(link, safe_name(Path(link).name))]
    raise Problem(f"registry {asset_id}: no CC0 asset with that id; run search first")


# ---------------------------------------------------------------- KayKit


def kaykit_models() -> dict[str, tuple[dict, str]]:
    """Every model of the bundled index by id, `<pack>/<model>`."""
    index = json.loads(KAYKIT_INDEX.read_text(encoding="utf-8"))
    return {f"{pack}/{PurePosixPath(path).name.split('.')[0]}": (info, path)
            for pack, info in index["packs"].items() for path in info["models"]}


def kaykit_search(query: str, kind: str | None, limit: int, opener) -> list[dict]:
    words = [w.lower() for w in query.split()]
    return [{"id": model, "name": model.split("/")[1], "type": "models", "licence": "CC0-1.0",
             "authors": ["Kay Lousberg"], "collection": model.split("/")[0]}
            for model, (_, path) in kaykit_models().items()
            if all(w in f"{model} {path}".lower() for w in words)][:limit]


def kaykit_files(asset_id: str, res: str, fmt: str, opener) -> tuple[dict, list[tuple]]:
    found = kaykit_models().get(asset_id)
    if not found:
        raise Problem(f"kaykit {asset_id}: not in the index; run search first")
    info, path = found
    link = f"{KAYKIT}/{info['repo']}/{info['commit']}/{info['folder']}/{quote(path)}"
    wanted = [(link, PurePosixPath(path).name)]
    if path.endswith(".gltf"):  # its buffers and textures are files beside it
        model = get_json(link, opener)
        parts = [p["uri"] for p in [*model.get("buffers", []), *model.get("images", [])]
                 if "uri" in p and not p["uri"].startswith("data:")]
        wanted += [(f"{link.rsplit('/', 1)[0]}/{part}", unquote(part))
                   for part in dict.fromkeys(parts)]
    meta = {"name": asset_id.split("/")[1], "licence": "CC0-1.0", "author": "Kay Lousberg",
            "url": f"https://github.com/KayKit-Game-Assets/{info['repo']}", "type": "models"}
    return meta, wanted


# ---------------------------------------------------------------- Mesh2Motion


def mesh2motion_clips(opener) -> dict[str, tuple[str, dict]]:
    """{'human/walk': (rig, clip)}. The models of the same list are left out: some are CC-BY."""
    rigs = get_json(f"{MESH2MOTION}/manifest.json", opener)["rigs"]
    return {f"{rig}/{PurePosixPath(clip['file']).stem}": (rig, clip)
            for rig, entry in rigs.items() for clip in entry["animations"]}


def mesh2motion_search(query: str, kind: str | None, limit: int, opener) -> list[dict]:
    words = [w.lower() for w in query.split()]
    return [{"id": asset, "name": clip["name"], "type": "animations", "licence": "CC0-1.0",
             "authors": ["Mesh2Motion"], "skeleton": rig, "seconds": clip.get("duration"),
             "loop": clip.get("loop"), "root_motion": clip.get("root_motion")}
            for asset, (rig, clip) in mesh2motion_clips(opener).items()
            if all(w in " ".join([asset, clip["name"], *clip.get("tags", [])]).lower()
                   for w in words)][:limit]


def mesh2motion_files(asset_id: str, res: str, fmt: str, opener) -> tuple[dict, list[tuple]]:
    found = mesh2motion_clips(opener).get(asset_id)
    if not found:
        raise Problem(f"mesh2motion {asset_id}: no such clip; run search first")
    file = found[1]["file"]
    meta = {"name": f"{found[1]['name']} ({found[0]})", "licence": "CC0-1.0",
            "author": "Mesh2Motion", "url": "https://github.com/Mesh2Motion/mesh2motion-app",
            "type": "animations"}
    return meta, [(f"{MESH2MOTION}/{quote(file)}", PurePosixPath(file).name)]


# ---------------------------------------------------------------- OpenGameArt (GitHub copies)


def mirror_entries(topic: str, opener) -> list[tuple[str, str]]:
    """(id, title) of every asset of a topic; the first page names how many pages there are."""
    first = opener(f"{MIRROR}/cc0-catalog/main/topics/{topic}.md").decode("utf-8")
    last = max([1, *map(int, re.findall(rf"\({topic}-(\d+)\.md\)", first))])
    links = [f"{MIRROR}/cc0-catalog/main/topics/{topic}-{n}.md" for n in range(2, last + 1)]
    with ThreadPoolExecutor(8) as pool:
        pages = [first, *(page.decode("utf-8") for page in pool.map(opener, links))]
    row = re.compile(r'<sub><a href="https://github\.com/zuujis-cc0/(opengameart-[\w-]+)'
                     r'/tree/main/([^"]+)">(.*?)</a>')
    return [(f"{repo}/{unquote(folder)}", unescape(title))
            for page in pages for repo, folder, title in row.findall(page)]


def opengameart_search(query: str, kind: str | None, limit: int, opener) -> list[dict]:
    if not kind:
        raise BadInput(f"--type is required for opengameart: one of {', '.join(MIRROR_TOPICS)}")
    words = [w.lower() for w in query.split()]
    return [{"id": asset, "name": title, "type": kind, "licence": "CC0-1.0",
             "page": f"https://opengameart.org/content/{quote(asset.split('/')[1])}"}
            for asset, title in mirror_entries(MIRROR_TOPICS[kind], opener)
            if all(w in f"{asset.split('/')[1]} {title}".lower() for w in words)][:limit]


def opengameart_type(repo: str) -> str:
    for mark, kind in (("music", "music"), ("sound", "sound"), ("3d", "models"),
                       ("texture", "textures")):
        if mark in repo:
            return kind
    return "sprites"


def opengameart_files(asset_id: str, res: str, fmt: str, opener) -> tuple[dict, list[tuple]]:
    repo, _, folder = asset_id.partition("/")
    if not re.fullmatch(r"opengameart-[\w-]+", repo) or not folder or "/" in folder:
        raise BadInput(f"opengameart {asset_id}: use an id that search printed")
    base = f"{MIRROR}/{repo}/main"
    rows = [line.split("\t") for line in
            opener(f"{base}/MANIFEST.tsv").decode("utf-8").splitlines()[1:]]
    size = {row[0]: int(row[1]) for row in rows if row[0].startswith(folder + "/")}
    paths = [p for p in size if PurePosixPath(p).suffix.lower() in MIRROR_FILES]
    if fmt:
        paths = [p for p in paths if PurePosixPath(p).suffix.lower() == f".{fmt.lower()}"]
    best: dict[str, str] = {}
    for path in paths:
        suffix = PurePosixPath(path).suffix.lower()
        key = str(PurePosixPath(path).with_suffix("")) if suffix in AUDIO else path
        if key not in best or AUDIO.index(suffix) < AUDIO.index(
                PurePosixPath(best[key]).suffix.lower()):
            best[key] = path
    megabytes = sum(size[p] for p in best.values()) / 1e6
    if megabytes > MIRROR_MAX_MB:
        raise Problem(f"opengameart {asset_id} is {megabytes:.0f} MB, over {MIRROR_MAX_MB} MB; "
                      "keep one file type with --format or pick another")
    credit = re.search(rf'<a href="{re.escape(folder)}">([^<]+)</a></b><br><sub>by (.*?) · <a',
                       opener(f"{base}/README.md").decode("utf-8"))
    meta = {"name": unescape(credit[1]) if credit else folder, "licence": "CC0-1.0",
            "author": unescape(credit[2]) if credit else "see the page",
            "url": f"https://opengameart.org/content/{quote(folder)}",
            "type": opengameart_type(repo)}
    return meta, [(f"{base}/{quote(p)}", p.split("/", 1)[1]) for p in best.values()]


SEARCH = {"polyhaven": polyhaven_search, "ambientcg": ambientcg_search,
          "freesound": freesound_search, "registry": registry_search,
          "kaykit": kaykit_search, "mesh2motion": mesh2motion_search,
          "opengameart": opengameart_search}
FILES = {"polyhaven": polyhaven_files, "ambientcg": ambientcg_files,
         "freesound": freesound_files, "registry": registry_files,
         "kaykit": kaykit_files, "mesh2motion": mesh2motion_files,
         "opengameart": opengameart_files}


def append_ledger(ledger: Path, source: str, asset_id: str, meta: dict, saved: list[str]) -> str:
    rows = []
    if ledger.is_file():
        with ledger.open(encoding="utf-8", newline="") as handle:
            rows = list(csv.DictReader(handle))
    row_id = f"FREE-{source}-{safe_name(asset_id)}"
    if any(r.get("id") == row_id for r in rows):
        return row_id
    ledger.parent.mkdir(parents=True, exist_ok=True)
    new = not ledger.is_file() or ledger.stat().st_size == 0
    with ledger.open("a", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=LEDGER_FIELDS)
        if new:
            writer.writeheader()
        writer.writerow({"id": row_id, "name": meta["name"],
                         "type": LEDGER_TYPE.get(meta["type"], "texture"),
                         "owner_tool": "free-assets", "state": "blockout", "milestone": "prototype",
                         "budget": "", "source": "external", "licence": meta["licence"],
                         "author": meta["author"], "url": meta["url"], "ai_tool": "",
                         "references": "", "notes": "; ".join(saved[:4])})
    return row_id


def get(args, opener) -> dict:
    fmt = args.format or ("" if args.source == "opengameart" else "png")
    meta, wanted = FILES[args.source](args.id, args.res, fmt, opener)
    if not wanted:
        raise Problem(f"{args.source} {args.id}: no file at {args.res} {fmt}; "
                      "try another --res or --format")
    folder = Path(args.out) / f"{args.source}-{safe_name(args.id)}"
    targets = []
    for url, relative in wanted:  # check every path before downloading anything
        target = (folder / relative).resolve()
        if folder.resolve() not in target.parents:
            raise Problem(f"refusing a file outside {folder}: {relative}")
        targets.append((url, target))
    saved = [str(target) for _, target in targets]
    if not args.dry_run:
        for url, target in targets:
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_bytes(opener(url))
    row = None if args.dry_run else append_ledger(Path(args.ledger), args.source, args.id, meta,
                                                  saved)
    return {"ok": True, "summary": f"{'Would save' if args.dry_run else 'Saved'} {len(saved)} "
            f"file(s) of {meta['name']} ({meta['licence']}).",
            "data": {"files": saved, "licence": meta["licence"], "author": meta["author"],
                     "url": meta["url"], "ledger_row": row, "dry_run": args.dry_run},
            "warnings": [], "next": "python <skills>/asset-production-plan/scripts/"
                                    "check_asset_list.py " + args.ledger}


def parser() -> argparse.ArgumentParser:
    main = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    sub = main.add_subparsers(dest="command", required=True)
    search = sub.add_parser("search")
    search.add_argument("source", choices=sorted(SEARCH))
    search.add_argument("query")
    search.add_argument("--type", dest="kind")
    search.add_argument("--limit", type=int, default=10)
    fetch = sub.add_parser("get")
    fetch.add_argument("source", choices=sorted(FILES))
    fetch.add_argument("id")
    fetch.add_argument("--out", required=True)
    fetch.add_argument("--res", default="2k", help="polyhaven 1k/2k/4k, ambientcg 1K/2K/4K")
    fetch.add_argument("--format",
                       help="polyhaven png/jpg/exr/hdr, ambientcg png/jpg, freesound mp3/ogg "
                            "(default png); opengameart: keep only this file type")
    fetch.add_argument("--ledger", default="docs/assets.csv")
    fetch.add_argument("--dry-run", action="store_true")
    return main


def main(argv: list[str] | None = None, opener=http_get) -> int:
    args = parser().parse_args(argv)
    try:
        if args.command == "search":
            if args.kind and args.kind not in TYPES[args.source]:
                kinds = ", ".join(sorted(TYPES[args.source]))
                raise BadInput(f"--type for {args.source}: one of {kinds}")
            hits = SEARCH[args.source](args.query, args.kind, max(1, args.limit), opener)
            result = {"ok": bool(hits), "summary": f"{len(hits)} free asset(s) for "
                      f"'{args.query}' on {args.source}.", "data": {"results": hits},
                      "warnings": [], "next": "fetch_free_assets.py get SOURCE ID --out DIR"}
        else:
            result = get(args, opener)
    except Problem as exc:
        print(json.dumps({"ok": False, "summary": str(exc), "data": {}, "warnings": [],
                          "next": None}, ensure_ascii=False))
        return exc.code
    except (OSError, ValueError, KeyError) as exc:
        print(json.dumps({"ok": False, "summary": f"{args.source}: {exc}", "data": {},
                          "warnings": [], "next": None}, ensure_ascii=False))
        return 1
    print(json.dumps(result, ensure_ascii=False))
    return 0 if result["ok"] else 1


if __name__ == "__main__":
    try:
        sys.exit(main())
    except (ArithmeticError, AttributeError, LookupError, RecursionError, TypeError,
            ValueError) as exc:  # a value of the wrong type, or a file that is not UTF-8
        line = traceback.extract_tb(exc.__traceback__)[-1].lineno
        said = f"bad input: {type(exc).__name__}: {exc} (line {line} of the script)"
        print(json.dumps({"ok": False, "summary": said}) if "--json" in sys.argv else said)
        sys.exit(2)
