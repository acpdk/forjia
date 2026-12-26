"""What the services that work with a key have in common: connect, and pay for one call."""

from __future__ import annotations

from collections.abc import Callable

from forjia.envelope import Envelope, ForjiaError, failed, ok
from forjia.services import catalog, keypage, keys, ledger
from forjia.services.web import Answer

DENIED = (401, 403)
NOT_CONNECTED = "forjia services connect {}"


def connect(service: str, check: Callable[[str], tuple[str | None, dict]], wait_s: float,
            dry_run: bool = False) -> Envelope:
    """Ask for the key on a local page. check(key) gives a problem, or what the account says."""
    entry = catalog.get(service)
    if dry_run:
        return ok(f"Would open a page of this computer where the person pastes the key of "
                  f"{entry['label']}.", {"key_page": entry["key_page"]})
    found: dict = {}

    def accept(key: str) -> str | None:
        if not keys.SHAPE.fullmatch(key):
            return "That does not look like a key. Copy it again, complete."
        problem, account = check(key)
        if problem:
            return problem
        try:
            found.update(account, kept_in=keys.save(service, key))
        except (ForjiaError, OSError) as exc:
            return f"The key works but could not be kept: {exc}"
        return None

    keypage.ask(entry["label"], entry["key_page"], accept, wait_s)
    return ok(f"{entry['label']} is connected.", found, next="forjia services budget")


def disconnect(service: str) -> Envelope:
    entry = catalog.get(service)
    gone = keys.forget(service)
    return ok(f"The key of {entry['label']} is {'deleted from' if gone else 'not kept in'} this "
              "computer.", next=f"To end the key itself, the person deletes it on "
              f"{entry['key_page']}")


def refused(service: str, what: str, answer: Answer, data: dict | None = None) -> Envelope:
    return failed(f"{catalog.get(service)['label']} {what}: {answer.error()}", data or {},
                  next=NOT_CONNECTED.format(service) if answer.status == 401 else None)


def price(service: str, usd: float, data: dict, warnings: list[str]) -> Envelope:
    """The answer of a dry run."""
    book = ledger.read()
    reason = ledger.refusal(book, usd)
    return ok(f"It would cost about {usd:.4g} USD. Nothing was spent.",
              {"estimate_usd": usd, **data, **ledger.totals(book)},
              warnings + ([reason] if reason else []))


def lost(service: str, index: int, answer: Answer, details: dict, free: bool) -> Envelope:
    """A paid call that gave no file. Only a sure refusal costs nothing."""
    now = ledger.settle(index, "failed" if free else "unknown", 0 if free else None, details)
    envelope = refused(service, "did not deliver the file", answer, {**details, **now})
    if not free:
        envelope.warnings.append("It may have been charged, so it counts in the ledger. Never "
                                 "repeat it before the person looks at their account on the site")
    return envelope
