"""One search in every source that has a kind of asset, and the filters. Not a command."""

from __future__ import annotations

from concurrent.futures import ThreadPoolExecutor
from functools import partial

from free_packs import kaykit_search, mesh2motion_search, registry_search
from free_sites import (
    MIRROR_TOPICS,
    ambientcg_search,
    freesound_search,
    opengameart_search,
    polyhaven_search,
)
from free_sketchfab import sketchfab_search
from free_web import BadInput, Problem

SEARCH = {"polyhaven": polyhaven_search, "ambientcg": ambientcg_search,
          "freesound": freesound_search, "registry": registry_search,
          "kaykit": kaykit_search, "mesh2motion": mesh2motion_search,
          "opengameart": opengameart_search, "sketchfab": sketchfab_search}
TYPES = {"polyhaven": {"textures", "hdris", "models"},
         "ambientcg": {"material", "hdri", "3d-model", "decal", "terrain", "plain-image"},
         "freesound": {"sound"}, "registry": {"models"}, "kaykit": {"models"},
         "mesh2motion": {"animations"}, "sketchfab": {"models"},
         "opengameart": set(MIRROR_TOPICS)}
# `search all --type`: the name each source gives to that kind.
KINDS = {
    "textures": {"polyhaven": "textures", "ambientcg": "material", "opengameart": "textures"},
    "hdris": {"polyhaven": "hdris", "ambientcg": "hdri"},
    "models": {"kaykit": "models", "polyhaven": "models", "sketchfab": "models",
               "registry": "models", "ambientcg": "3d-model", "opengameart": "models"},
    "animations": {"mesh2motion": "animations"},
    "sound": {"freesound": "sound", "opengameart": "sound"},
    "music": {"opengameart": "music"},
    "sprites": {"opengameart": "sprites"},
}
# What the whole source looks like. The others mix styles, so their results stay to be looked at.
STYLES = {"polyhaven": "realistic", "ambientcg": "realistic", "kaykit": "low-poly"}


def one(source: str, query: str, kind: str | None, limit: int, opener,
        max_triangles: int | None) -> list[dict]:
    find = SEARCH[source]
    if source == "sketchfab":
        find = partial(find, max_triangles=max_triangles)
    return [{"source": source, "style": STYLES.get(source, "mixed"), **hit}
            for hit in find(query, kind, limit, opener)]


def fits(hit: dict, max_triangles: int | None, min_res: int | None) -> bool:
    """An unknown number stays in: the source does not say it, and the file will."""
    triangles, side = hit.get("triangles"), hit.get("max_resolution")
    return not ((max_triangles and triangles and triangles > max_triangles)
                or (min_res and side and side < min_res))


def search(source: str, query: str, kind: str | None, limit: int, opener, style: str | None = None,
           max_triangles: int | None = None, min_res: int | None = None) -> dict:
    if source != "all":
        kind = KINDS.get(kind, {}).get(source, kind)
        if kind and kind not in TYPES[source]:
            raise BadInput(f"--type for {source}: one of {', '.join(sorted(TYPES[source]))}")
        asked = {source: kind}
    elif kind not in KINDS:
        raise BadInput(f"--type is required for all: one of {', '.join(KINDS)}")
    else:
        asked = {name: its for name, its in KINDS[kind].items()
                 if not style or STYLES.get(name, style) == style}
    wide = limit * 5 if max_triangles or min_res else limit  # the filter drops some

    def ask(item: tuple) -> list[dict] | Problem:
        try:
            return one(item[0], query, item[1], wide, opener, max_triangles)
        except (Problem, OSError, ValueError, KeyError) as exc:
            if source != "all":
                raise
            return Problem(f"{item[0]}: {exc}")

    with ThreadPoolExecutor(len(asked) or 1) as pool:
        answers = list(pool.map(ask, asked.items()))
    lists = [[hit for hit in found if fits(hit, max_triangles, min_res)][:limit]
             for found in answers if not isinstance(found, Problem)]
    # One of each source in turn, so the first source does not fill the list.
    hits = [found[place] for place in range(limit) for found in lists if place < len(found)]
    hits = hits[:limit]
    for hit in hits:
        hit["credit"] = hit["licence"] != "CC0-1.0"
    warnings = [str(found) for found in answers if isinstance(found, Problem)]
    unknown = [hit["id"] for hit in hits
               if (max_triangles and not hit.get("triangles"))
               or (min_res and not hit.get("max_resolution"))]
    if unknown:
        warnings.append(f"{len(unknown)} result(s) come from a source that does not say their "
                        "triangles or resolution: check them after the download")
    if style and any(hit["style"] == "mixed" for hit in hits):
        warnings.append(f"Sources with every style may not be {style}: look at the page or the "
                        "model before using one")
    return {"ok": bool(hits), "summary": f"{len(hits)} free asset(s) for '{query}' on {source}.",
            "data": {"results": hits, "searched": list(asked)}, "warnings": warnings,
            "next": "forjia run free-assets/fetch_free_assets.py get SOURCE ID --out DIR"}
