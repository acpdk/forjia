"""Asking a site for a page or a file, and the errors a source can give. Not a command.

Only the sites of the sources answer: another address, also one a site sends us to, is refused, and
so is a site that the person denied (`forjia access deny domain:<site>`).
"""

from __future__ import annotations

import json
import os
import re
from urllib.parse import urlsplit
from urllib.request import HTTPRedirectHandler, Request, build_opener

USER_AGENT = "forjia-free-assets"  # Poly Haven asks API users to identify their client
TIMEOUT_S = 300
MAX_MB = 1024
DENIED = "FORJIA_DENIED_SITES"  # forjia writes it: sites with a space between them
# Each source and its sites. A name also covers what is under it: `a.b` covers `files.a.b`.
SITES = {
    "polyhaven": ("polyhaven.com", "polyhaven.org"),
    "ambientcg": ("ambientcg.com", "struffelproductions.com"),
    "freesound": ("freesound.org",),
    "sketchfab": ("sketchfab.com", "sketchfab-prod-media.s3.amazonaws.com"),
    **dict.fromkeys(("registry", "kaykit", "mesh2motion", "opengameart"),
                    ("raw.githubusercontent.com",)),
}
ALLOWED = {site for sites in SITES.values() for site in sites}


class Problem(Exception):
    code = 1


class BadInput(Problem):
    code = 2


class NeedsKey(Problem):
    code = 3


def _covers(sites, host: str) -> bool:
    return any(host == site or host.endswith("." + site) for site in sites)


def check_address(url: str) -> None:
    part = urlsplit(url)
    host = (part.hostname or "").lower()
    if part.scheme != "https" or not _covers(ALLOWED, host):
        raise Problem(f"refusing {part.scheme}://{host}: it is not a site of a known source")
    if _covers(os.environ.get(DENIED, "").split(), host):
        raise Problem(f"the person does not allow {host}; use another source")


class _Checked(HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        check_address(newurl)
        return super().redirect_request(req, fp, code, msg, headers, newurl)


def http_get(url: str, token: str | None = None) -> bytes:
    """`token` goes in a header, so no address, error or log carries it."""
    check_address(url)
    request = Request(url, headers={"User-Agent": USER_AGENT})
    if token:  # unredirected: the site that answers next is another one
        request.add_unredirected_header("Authorization", f"Token {token}")
    with build_opener(_Checked).open(request, timeout=TIMEOUT_S) as reply:
        data = reply.read(MAX_MB * 1024 * 1024 + 1)
    if len(data) > MAX_MB * 1024 * 1024:
        raise Problem(f"a file of {urlsplit(url).hostname} is over {MAX_MB} MB")
    return data


def get_json(url: str, opener) -> object:
    return json.loads(opener(url))


def safe_name(text: str) -> str:
    return re.sub(r"[^A-Za-z0-9._-]+", "_", text).strip("_") or "asset"
