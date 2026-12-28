"""The collections found through a list: the Open Source 3D registry, KayKit and Mesh2Motion.
Not a command."""

from __future__ import annotations

import json
from pathlib import Path, PurePosixPath
from urllib.parse import quote, unquote

from free_web import Problem, get_json, safe_name

REGISTRY = "https://raw.githubusercontent.com/ToxSam/open-source-3d-assets/main/data"
KAYKIT = "https://raw.githubusercontent.com/KayKit-Game-Assets"
KAYKIT_INDEX = Path(__file__).resolve().parents[1] / "assets" / "kaykit-index.json"
MESH2MOTION = "https://raw.githubusercontent.com/Mesh2Motion/mesh2motion-app/main/static/assets"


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
