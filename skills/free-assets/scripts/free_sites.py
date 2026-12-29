"""Poly Haven, ambientCG and Freesound, searched on their own sites, and OpenGameArt, read from its
CC0 copies on GitHub. Not a command."""

from __future__ import annotations

import os
import re
from concurrent.futures import ThreadPoolExecutor
from html import unescape
from pathlib import Path, PurePosixPath
from urllib.parse import quote, unquote, urlencode

from free_web import BadInput, NeedsKey, Problem, get_json, safe_name

POLYHAVEN = "https://api.polyhaven.com"
AMBIENTCG = "https://ambientcg.com/api/v3/assets"
FREESOUND = "https://freesound.org/apiv2"
MIRROR = "https://raw.githubusercontent.com/zuujis-cc0"
MIRROR_TOPICS = {"music": "music", "sound": "sounds", "sprites": "art-2d", "models": "art-3d",
                 "textures": "game-textures"}

# The same sound in several formats is saved once; earlier is preferred (small, plays everywhere).
AUDIO = (".ogg", ".mp3", ".flac", ".wav")
MIRROR_FILES = {*AUDIO, ".png", ".jpg", ".jpeg", ".webp", ".tga", ".svg", ".gif", ".glb", ".gltf",
                ".bin", ".fbx", ".obj", ".mtl", ".dae", ".blend", ".mid", ".txt"}
MIRROR_MAX_MB = 200  # a longer download holds up the run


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
                         "licence": "CC0-1.0", "authors": sorted(info.get("authors", {})),
                         "triangles": info.get("polycount"),
                         "max_resolution": max(info.get("max_resolution") or [0]) or None})
    hits.sort(key=lambda h: -found[h["id"]].get("download_count", 0))
    return hits[:limit]


def polyhaven_file(entry: dict, name: str | None = None) -> tuple:
    return entry["url"], name or Path(entry["url"]).name, {"md5": entry.get("md5")}


def polyhaven_files(asset_id: str, res: str, fmt: str, opener) -> tuple[dict, list[tuple]]:
    info = get_json(f"{POLYHAVEN}/info/{quote(asset_id)}", opener)
    files = get_json(f"{POLYHAVEN}/files/{quote(asset_id)}", opener)
    wanted: list[tuple] = []
    if "hdri" in files:
        entry = files["hdri"].get(res, {}).get(fmt if fmt in ("hdr", "exr") else "hdr")
        if entry:
            wanted.append(polyhaven_file(entry))
    elif "gltf" in files and info.get("type") == 2:
        entry = files["gltf"].get(res, {}).get("gltf")
        if entry:
            wanted.append(polyhaven_file(entry))
            wanted += [polyhaven_file(dep, rel) for rel, dep in entry.get("include", {}).items()]
    else:
        for map_name, by_res in files.items():
            if map_name in ("blend", "gltf", "mtlx"):
                continue
            entry = by_res.get(res, {}).get(fmt)
            if entry:
                wanted.append(polyhaven_file(entry))
    meta = {"name": info.get("name", asset_id), "licence": "CC0-1.0",
            "author": ", ".join(sorted(info.get("authors", {}))) or "Poly Haven",
            "url": f"https://polyhaven.com/a/{asset_id}",
            "type": {0: "hdris", 1: "textures", 2: "models"}.get(info.get("type"), "textures")}
    return meta, wanted


def ambientcg_search(query: str, kind: str | None, limit: int, opener) -> list[dict]:
    params = {"q": query, "limit": limit, "sort": "popular"}
    if kind:
        params["type"] = kind
    data = get_json(f"{AMBIENTCG}?{urlencode(params)}", opener)
    assets = data.get("assets", data.get("foundAssets", [])) if isinstance(data, dict) else []
    return [{"id": a.get("id") or a.get("assetId"), "name": a.get("title") or a.get("id"),
             "type": a.get("type") or a.get("dataType") or kind, "licence": "CC0-1.0",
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
