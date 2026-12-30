"""The asset banks: is each one reachable, search, download, and the licences of the game's list.

The work is in the script of the `free-assets` skill, which also runs alone. Here it gets what the
person denied and the key of their account, and its files stay inside the game.
"""

from __future__ import annotations

import csv
import json
import os
import re
import sys
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from urllib.error import HTTPError, URLError
from urllib.request import Request, build_opener, getproxies

from forjia.access import policy
from forjia.envelope import BadInput, Envelope, ForjiaError, checked, failed, ok
from forjia.locations import find_project
from forjia.proc import run
from forjia.services import keys
from forjia.skills.running import find_script

SCRIPT = "free-assets/fetch_free_assets.py"
CHECKER = "asset-production-plan/check_asset_list.py"
PROBE = "forjia network test"
SEARCH_TIMEOUT_S = 180
DOWNLOAD_TIMEOUT_S = 1800
PROBE_TIMEOUT_S = 15
# An address of each site that answers with a small page and needs no key.
PROBES = {
    "polyhaven": "https://api.polyhaven.com/types",
    "ambientcg": "https://ambientcg.com/api/v3/assets?limit=1",
    "sketchfab": "https://api.sketchfab.com/v3/categories?count=1",
    "freesound": "https://freesound.org/apiv2/",
    "github": "https://raw.githubusercontent.com/zuujis-cc0/cc0-catalog/main/README.md",
}
SERVES = {"github": "registry, kaykit, mesh2motion and opengameart"}
ANSWERED = (401, 403, 404, 429)  # with a body of the site itself: it is there


def environment(project: str | Path | None = None) -> dict[str, str]:
    """What the script cannot know: the sites the person denied, and the token of their account."""
    given = {"FORJIA_DENIED_SITES": " ".join(policy.denied_sites(project)), "PYTHONUTF8": "1"}
    token = keys.get("sketchfab")
    return {**given, keys.VARIABLES["sketchfab"]: token} if token else given


def _script(name: str, args: list[str], project: Path | None, timeout: float,
            what: str) -> tuple[dict, int]:
    """What the script printed, and its exit code."""
    said = run([sys.executable, str(find_script(name)), *args], timeout=timeout, cwd=project,
               env=environment(project))
    if said.timed_out:
        raise ForjiaError(f"{what} did not finish in {timeout:g} s.", next=PROBE)
    try:
        answer = json.loads(said.stdout)
        return dict(answer), max(1, said.returncode) if said.returncode else 0
    except (ValueError, TypeError) as exc:
        raise ForjiaError(f"{what} failed: {said.output.strip()[-500:] or 'it said nothing'}",
                          next=PROBE) from exc


def _bank(args: list[str], project: Path | None, timeout: float, what: str) -> Envelope:
    answer, code = _script(SCRIPT, args, project, timeout, what)
    unreached = code == 1 and re.search(r"urlopen|HTTP Error|timed out", answer["summary"])
    after = answer.get("next") or (PROBE if unreached else None)
    return Envelope(bool(answer["ok"]), answer["summary"], answer.get("data") or {},
                    answer.get("warnings") or [], after, code)


def _options(given: dict) -> list[str]:
    return [part for name, value in given.items() if value is not None
            for part in (f"--{name}={value}",)]


def search(query: str, kind: str | None = None, source: str = "all", style: str | None = None,
           max_triangles: int | None = None, min_res: int | None = None, limit: int = 10,
           project: str | None = None) -> Envelope:
    policy.require("network", project)
    folder = find_project(Path(project)) if project else find_project()
    given = {"type": kind, "limit": limit, "style": style, "max-triangles": max_triangles,
             "min-res": min_res}
    found = _bank(["search", *_options(given), "--", source, query], folder,
                  SEARCH_TIMEOUT_S, "The search")
    if found.ok:
        found.next = "forjia asset download SOURCE ID"
    return found


def game_folder(project: str | None) -> Path:
    root = find_project(Path(project)) if project else find_project()
    if not root:
        raise BadInput("No game.yaml here, so there is no game to put the asset in.",
                       next="Name the game's folder in project")
    return root


def download(source: str, asset_id: str, out: str = "art-source/free", res: str = "2k",
             fmt: str | None = None, project: str | None = None, dry_run: bool = False) -> Envelope:
    policy.require("network", project)
    root = game_folder(project).resolve()
    folder = (root / out).resolve()
    if not folder.is_relative_to(root):
        raise BadInput(f"{out} is outside the game.", next="Give a folder inside the game")
    args = ["get", *_options({"res": res, "format": fmt, "out": folder.relative_to(root),
                              "ledger": "docs/assets.csv"}),
            *(["--dry-run"] if dry_run else []), "--", source, asset_id]
    return _bank(args, root, DOWNLOAD_TIMEOUT_S, "The download")


def licences(project: str | None = None, commercial: bool = True) -> Envelope:
    """Every external asset of the game: may it be sold, and who has to be named."""
    root = game_folder(project)
    ledger = root / "docs" / "assets.csv"
    if not ledger.is_file():
        raise BadInput("The game has no docs/assets.csv.",
                       next="skill asset-production-plan writes it")
    notices = root / "THIRD_PARTY_NOTICES.md"
    args = ["docs/assets.csv", "--json", *(["--commercial"] if commercial else []),
            *(["--notices", notices.name] if notices.is_file() else [])]
    said, code = _script(CHECKER, args, root, SEARCH_TIMEOUT_S, "The licence check")
    if "problems" not in said:
        raise BadInput(said.get("summary") or said.get("error") or "docs/assets.csv is not valid.")
    outside = external_rows(ledger)
    credit = [row for row in outside if row["licence"] != "CC0-1.0"]
    envelope = checked(
        said["problems"], f"{len(outside)} external asset(s), {len(credit)} to credit.",
        f"{len(said['problems'])} problem(s) in docs/assets.csv.",
        {"assets": said["assets"], "external": outside, "credit": credit,
         "commercial": commercial}, said.get("warnings") or [])
    if credit and not notices.is_file():
        envelope.warnings.append("There is no THIRD_PARTY_NOTICES.md to name their authors")
    envelope.exit_code = code
    return envelope


def external_rows(ledger: Path) -> list[dict]:
    with ledger.open(encoding="utf-8", newline="") as handle:
        return [{name: (row.get(name) or "").strip()
                 for name in ("id", "name", "licence", "author", "url")}
                for row in csv.DictReader(handle) if (row.get("source") or "") == "external"]


def _cause(error: Exception) -> tuple[str, str]:
    """Why a site did not answer, and what to do about it."""
    text = str(getattr(error, "reason", error))
    proxied = "https" in getproxies()
    if isinstance(error, HTTPError) or "Tunnel connection failed" in text:
        return (f"{'the proxy' if proxied else 'the site'} refused: {text}",
                "Allow the site in the network rules of this environment or sandbox"
                if proxied else "Try later: the site refuses this computer")
    if "Name or service" in text or "getaddrinfo" in text or "nodename" in text \
            or "Temporary failure in name" in text:
        return ("its name cannot be resolved: there is no connection, or a sandbox cuts it",
                "Use the asset tools of the forjia MCP server, which the agent's program starts "
                "outside its sandbox")
    if "CERTIFICATE" in text.upper():
        return (f"its certificate is not trusted: {text}",
                "Name the certificates of the proxy in SSL_CERT_FILE")
    return text or type(error).__name__, "Try again, then look at the firewall"


def _probe(item: tuple[str, str]) -> tuple[str, dict]:
    name, url = item
    begun = time.monotonic()
    said = {"serves": SERVES.get(name, name)}
    try:
        request = Request(url, headers={"User-Agent": "forjia-free-assets"})
        with build_opener().open(request, timeout=PROBE_TIMEOUT_S) as reply:
            reply.read(1024)
    except HTTPError as exc:
        if exc.code not in ANSWERED or ("https" in getproxies() and exc.code == 403):
            cause, fix = _cause(exc)
            return name, {**said, "reachable": False, "cause": cause, "fix": fix}
    except (URLError, OSError) as exc:
        cause, fix = _cause(exc)
        return name, {**said, "reachable": False, "cause": cause, "fix": fix}
    return name, {**said, "reachable": True, "ms": round(1000 * (time.monotonic() - begun))}


def network_test(project: str | None = None) -> Envelope:
    policy.require("network", project)
    denied = policy.denied_sites(project)
    asked, sites = {}, {}
    for name, url in PROBES.items():
        host = url.split("/")[2]
        if any(host == site or host.endswith("." + site) for site in denied):
            sites[name] = {"serves": SERVES.get(name, name), "reachable": False,
                           "cause": "the person denied it", "fix": "Use another source"}
        else:
            asked[name] = url
    with ThreadPoolExecutor(len(PROBES)) as pool:
        sites.update(pool.map(_probe, asked.items()))
    reached = [name for name, said in sites.items() if said["reachable"]]
    data = {"sites": sites, "proxy": "https" in getproxies(),
            "keys": {"sketchfab": bool(keys.get("sketchfab")),
                     "freesound": bool(os.environ.get("FREESOUND_API_KEY", "").strip())}}
    warnings = [f"{name}: {said['cause']}" for name, said in sites.items()
                if not said["reachable"]]
    if not reached:
        return failed("No asset bank answers from here.", data, warnings)
    return ok(f"{len(reached)} of {len(sites)} asset banks answer: {', '.join(reached)}.", data,
              warnings, next="forjia asset search QUERY --type models")
