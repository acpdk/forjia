"""Asking a site for a page or a file, and the errors a source can give. Not a command."""

from __future__ import annotations

import json
import re
from urllib.request import Request, urlopen

USER_AGENT = "forjia-free-assets"  # Poly Haven asks API users to identify their client
TIMEOUT_S = 300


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
