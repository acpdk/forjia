"""The spending cap the person gave this game and what each generation cost.

`.forjia/services.json` never holds a key. An amount is reserved before a paid call and settled
after it, so a call whose end nobody saw still counts.
"""

from __future__ import annotations

import json
import os
import time
from contextlib import contextmanager
from datetime import UTC, datetime
from pathlib import Path

from forjia.envelope import BadInput, Envelope, ForjiaError, ok
from forjia.locations import STATE_DIR_NAME, find_project

FILE = "services.json"
LOCK_TRIES = 50
LOCK_WAIT_S = 0.1


def ledger_path() -> Path:
    return (find_project() or Path.cwd()) / STATE_DIR_NAME / FILE


def read() -> dict:
    path = ledger_path()
    if not path.is_file():
        return {"budget_usd": None, "said": None, "entries": []}
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
        spent(data)
        float(data["budget_usd"] or 0)
    except (ValueError, KeyError, TypeError, AttributeError) as exc:
        raise BadInput(f"{path} is not a valid ledger: {exc}. Repair it; never delete it, "
                       "because it holds what was spent.") from exc
    return data


@contextmanager
def _locked():
    """One writer at a time, so two agents cannot both spend the last dollar."""
    path = ledger_path()
    path.parent.mkdir(parents=True, exist_ok=True)
    lock = path.with_suffix(".lock.tmp")
    for _ in range(LOCK_TRIES):
        try:
            os.close(os.open(lock, os.O_CREAT | os.O_EXCL))
            break
        except (FileExistsError, PermissionError):
            time.sleep(LOCK_WAIT_S)
    else:
        raise ForjiaError(f"Another forjia is writing the ledger. If none is running, delete "
                          f"{lock} and try again.")
    try:
        data = read()
        yield data
        temporary = path.with_suffix(".json.tmp")
        temporary.write_text(json.dumps(data, indent=2) + "\n", encoding="utf-8")
        temporary.replace(path)
    finally:
        lock.unlink(missing_ok=True)


def spent(data: dict) -> float:
    """Settled costs, plus the estimate of every call not settled yet."""
    return round(sum(e["estimate_usd"] if e["spent_usd"] is None else e["spent_usd"]
                     for e in data["entries"]), 4)


def totals(data: dict) -> dict:
    used, budget = spent(data), data["budget_usd"]
    return {"budget_usd": budget, "spent_usd": used,
            "left_usd": None if budget is None else round(budget - used, 4)}


def refusal(data: dict, estimate_usd: float) -> str | None:
    """Why a call of this cost may not run, or None."""
    now = totals(data)
    if now["budget_usd"] is None:
        return "The person has given this game no spending cap."
    if estimate_usd > now["left_usd"] + 1e-9:
        return (f"It would cost {estimate_usd:.2f} USD and {max(now['left_usd'], 0):.2f} are left "
                f"of the {now['budget_usd']:.2f} the person approved.")
    return None


def reserve(service: str, estimate_usd: float, details: dict) -> int:
    with _locked() as data:
        reason = refusal(data, estimate_usd)
        if reason:
            raise ForjiaError(reason + " Nothing was spent.", totals(data),
                              next="Ask the person for a cap, then forjia services budget")
        data["entries"].append({
            "service": service, "date": datetime.now(UTC).isoformat(timespec="seconds"),
            "estimate_usd": estimate_usd, "spent_usd": None, "state": "started", **details})
        return len(data["entries"]) - 1


def settle(index: int, state: str, spent_usd: float | None, details: dict) -> dict:
    with _locked() as data:
        data["entries"][index].update(state=state, spent_usd=spent_usd, **details)
        return totals(data)


def budget(amount: float | None, said: str | None, dry_run: bool = False) -> Envelope:
    if amount is None:
        data = read()
        now = totals(data)
        cap = "no cap yet" if now["budget_usd"] is None else f"cap {now['budget_usd']:.2f} USD"
        return ok(f"{now['spent_usd']:.2f} USD spent or reserved, {cap}.",
                  {**now, "said": data["said"], "entries": data["entries"]})
    if not 0 <= amount < float("inf"):
        raise BadInput("--set must be zero or a positive amount in US dollars.")
    if not (said or "").strip():
        raise BadInput("--set needs --said with the person's own words: only they give the cap.")
    if dry_run:
        return ok(f"Would set the cap of this game to {amount:.2f} USD.", totals(read()))
    with _locked() as data:
        data.update(budget_usd=amount, said=said)
        now = totals(data)
    return ok(f"The cap of this game is {amount:.2f} USD, for every service together.", now)
