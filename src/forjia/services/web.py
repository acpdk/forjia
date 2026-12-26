"""One HTTPS request to a service. A key travels only in a header and never to another address."""

from __future__ import annotations

import http.client
import json
from dataclasses import dataclass, field
from urllib.error import HTTPError, URLError
from urllib.request import HTTPRedirectHandler, Request, build_opener

TIMEOUT_S = 60
ERROR_CHARS = 600


@dataclass
class Answer:
    status: int  # 0: no answer arrived, so nobody knows whether the service did the work
    body: bytes = b""
    headers: dict[str, str] = field(default_factory=dict)
    problem: str = ""

    @property
    def ok(self) -> bool:
        return 200 <= self.status < 300

    @property
    def refused(self) -> bool:
        """The service rejected the request before working, so it charged nothing."""
        return 400 <= self.status < 500 and self.status != 408

    def json(self) -> dict:
        try:
            data = json.loads(self.body)
        except ValueError:
            return {}
        return data if isinstance(data, dict) else {}

    def error(self) -> str:
        """The message of the service: `detail` in ElevenLabs, `error` in Retro Diffusion."""
        data = self.json()
        said = data.get("detail") or data.get("error") or self.problem
        if isinstance(said, dict):
            said = said.get("message") or said.get("detail") or said
        return f"HTTP {self.status}: {str(said)[:ERROR_CHARS]}" if self.status else str(said)


class _NoRedirects(HTTPRedirectHandler):
    """urllib repeats the headers, key included, at the address a redirect names."""

    def redirect_request(self, *args, **kwargs):
        return None


_open = build_opener(_NoRedirects).open


def call(url: str, headers: dict[str, str] | None = None, payload: dict | None = None,
         timeout: float = TIMEOUT_S) -> Answer:
    """GET, or POST when there is a payload. Never raises for an error of the network."""
    body = None if payload is None else json.dumps(payload).encode()
    sent = {"User-Agent": "forjia", **({"Content-Type": "application/json"} if body else {}),
            **(headers or {})}
    try:
        with _open(Request(url, data=body, headers=sent), timeout=timeout) as response:
            return Answer(response.status, response.read(), _lower(response.headers))
    except HTTPError as exc:
        with exc:
            try:
                text = exc.read()
            except (OSError, http.client.HTTPException):
                text = b""
            return Answer(exc.code, text, _lower(exc.headers), str(exc.reason))
    except (URLError, OSError, http.client.HTTPException) as exc:
        return Answer(0, problem=f"no answer: {getattr(exc, 'reason', None) or exc}")


def _lower(headers) -> dict[str, str]:
    return {name.lower(): value for name, value in headers.items()}
