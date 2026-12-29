"""Models of Sketchfab that their authors let anyone download: CC0 and CC-BY only. Not a command.

https://docs.sketchfab.com/data-api/v3/index.html . Searching needs nothing. Downloading needs the
token of the person's own account, and the licence of the model asks to name its author.
"""

from __future__ import annotations

import os
import re
from functools import partial
from urllib.parse import urlencode

from free_web import NeedsKey, Problem, get_json

API = "https://api.sketchfab.com/v3"
KEY = "SKETCHFAB_API_TOKEN"
# Its own names of the licences and the SPDX ones. NC, ND, SA and store licences are left out.
LICENCES = {"cc0": "CC0-1.0", "by": "CC-BY-4.0"}
LABELS = {"cc0 public domain": "CC0-1.0", "cc attribution": "CC-BY-4.0"}
PAGE = 24


def token() -> str:
    held = os.environ.get(KEY, "").strip()
    if not held:
        raise NeedsKey("sketchfab needs the token of the person's account to download: they run "
                       "`forjia services connect sketchfab`")
    return held


def sketchfab_search(query: str, kind: str | None, limit: int, opener,
                     max_triangles: int | None = None) -> list[dict]:
    hits: list[dict] = []
    for slug, licence in LICENCES.items():
        params = {"type": "models", "q": query, "downloadable": "true", "license": slug,
                  "count": min(limit, PAGE)}
        if max_triangles:
            params["max_face_count"] = max_triangles
        for model in get_json(f"{API}/search?{urlencode(params)}", opener).get("results", []):
            if model.get("isAgeRestricted"):
                continue
            archive = (model.get("archives") or {}).get("gltf") or {}
            hits.append({"id": model["uid"], "name": model["name"], "type": "models",
                         "licence": licence, "authors": [model["user"]["displayName"]],
                         "triangles": archive.get("faceCount") or model.get("faceCount"),
                         "max_resolution": archive.get("textureMaxResolution"),
                         "bytes": archive.get("size"), "page": model["viewerUrl"]})
    return hits[:limit]


def sketchfab_files(asset_id: str, res: str, fmt: str, opener) -> tuple[dict, list[tuple]]:
    if not re.fullmatch(r"[0-9a-f]{32}", asset_id):
        raise Problem(f"sketchfab {asset_id}: use an id that search printed")
    model = get_json(f"{API}/models/{asset_id}", opener)
    label = ((model.get("license") or {}).get("label") or "").strip()
    if label.lower() not in LABELS:
        raise Problem(f"sketchfab {asset_id}: its licence is '{label or 'none'}'; only CC0 and "
                      "CC-BY are taken")
    answer = get_json(f"{API}/models/{asset_id}/download", partial(opener, token=token()))
    link = (answer.get("gltf") or {}).get("url")
    meta = {"name": model["name"], "licence": LABELS[label.lower()],
            "author": model["user"]["displayName"], "url": model["viewerUrl"], "type": "models"}
    # The address works for five minutes, so the cache knows the file by the model.
    key = f"sketchfab:{asset_id}:{model.get('updatedAt', '')}"
    return meta, [(link, f"{asset_id}.zip", {"key": key})] if link else []
