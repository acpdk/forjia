"""The person's own account of Sketchfab, whose token is needed to download a model there.

https://docs.sketchfab.com/data-api/v3/index.html . Nothing here costs money.
"""

from __future__ import annotations

from forjia.envelope import BadInput, Envelope, ok
from forjia.services import keyed, keys, web

NAME = "sketchfab"
ME = "https://api.sketchfab.com/v3/me"


def _me(key: str) -> web.Answer:
    return web.call(ME, {"Authorization": f"Token {key}"})


def connect(wait_s: float, dry_run: bool = False) -> Envelope:
    def check(key: str) -> tuple[str | None, dict]:
        answer = _me(key)
        return (None if answer.ok else f"Sketchfab did not accept it. {answer.error()}"), {}

    return keyed.connect(NAME, check, wait_s, dry_run)


def status() -> Envelope:
    answer = _me(keys.need(NAME))
    if not answer.ok:
        return keyed.refused(NAME, "is not ready", answer)
    return ok("Sketchfab is connected.", next="forjia asset search QUERY --source sketchfab")


def options(search: str | None) -> Envelope:
    raise BadInput("Sketchfab has models, not options.",
                   next="forjia asset search QUERY --source sketchfab --type models")
