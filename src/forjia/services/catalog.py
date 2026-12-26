"""The recommended services of env/services.yaml: what each is for, costs and allows."""

from __future__ import annotations

from datetime import date

from forjia import yamlio
from forjia.envelope import BadInput, Envelope, ForjiaError, ok
from forjia.locations import data_path

STALE_DAYS = 90
CONNECTED = "connected"


def load() -> dict[str, dict]:
    path = data_path("env/services.yaml")
    if path is None:
        raise ForjiaError("env/services.yaml not found.", next="forjia doctor")
    return yamlio.load(path)["services"]


def get(name: str) -> dict:
    services = load()
    if name not in services:
        raise BadInput(f"Unknown service '{name}'.", {"services": sorted(services)},
                       next="forjia services list")
    return services[name]


def stale(name: str, entry: dict, today: date | None = None) -> list[str]:
    age = ((today or date.today()) - date.fromisoformat(str(entry["checked"]))).days
    if age <= STALE_DAYS:
        return []
    return [f"{name}: its price and terms were read {age} days ago; read {entry['pricing']} and "
            f"{entry['terms']} again before the person pays"]


def listing(kind: str | None = None) -> Envelope:
    services = load()
    kinds = sorted({k for entry in services.values() for k in entry["kinds"]})
    if kind and kind not in kinds:
        raise BadInput(f"No service for '{kind}'.", {"kinds": kinds})
    shown = {name: {k: v for k, v in entry.items() if k != "steps"}
             for name, entry in services.items() if not kind or kind in entry["kinds"]}
    warnings = [line for name, entry in shown.items() for line in stale(name, entry)]
    ready = [name for name, entry in shown.items() if entry["state"] == CONNECTED]
    return ok(f"{len(shown)} recommended service(s); forjia can use {', '.join(ready) or 'none'} "
              "directly. All are optional and need the person's own account.",
              {"services": shown, "currency": "USD, without tax"}, warnings,
              next="forjia services guide NAME")


def guide(name: str) -> Envelope:
    entry = get(name)
    connected = entry["state"] == CONNECTED
    return ok(f"{entry['label']}: {len(entry['steps'])} steps for the person, one at a time.",
              {"service": name, **entry}, stale(name, entry),
              next=f"forjia services connect {name}" if connected else None)
