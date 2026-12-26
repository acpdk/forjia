"""Tripo through its official command, run with npx at a pinned version.

The person approves the sign-in in the browser and Tripo's command keeps the key in its own
folder, so forjia never sees it. https://github.com/vast-enterprise/Tripo-API-CLI
"""

from __future__ import annotations

import json
import os
from datetime import UTC, datetime
from pathlib import Path

from forjia.env.tools import BY_NAME
from forjia.envelope import BadInput, Envelope, ToolMissing, failed, ok
from forjia.proc import ProcResult, env_override, run, which
from forjia.services import catalog, ledger

VERSION = "0.11.6"
USD_PER_CREDIT = 0.01  # official pricing page: P2 with texture, 110 credits, 1.10 USD
RIG_CREDITS = 25       # the same page: 0.25 USD; Tripo's own plan does not estimate it
MODELS = ("H3.1", "H3.5", "P2.0")  # the ones Tripo's plan can estimate
PICTURES = (".png", ".jpg", ".jpeg", ".webp")
QUICK_TIMEOUT_S = 180
MAKE_TIMEOUT_S = 2400  # Tripo's command waits 1800 s by default for each task
# Exit codes of Tripo's command where the task was refused or refunded: nothing is charged.
FREE_EXITS = {2, 3, 4, 5}
TASK_FAILED, NOT_SIGNED_IN = 6, 3
WINDOWS_SPECIAL = set('"%^&|<>!\r\n')
ENVIRONMENT = {"TRIPO_ANALYTICS_ENABLED": "0", "TRIPO_NO_UPDATE_CHECK": "1"}


def _command() -> list[str]:
    own = env_override("tripo")
    if own:
        return [own]
    npx = which("npx")
    if not npx:
        raise ToolMissing("node", BY_NAME["node"].install_hint, "run Tripo's command")
    return [npx, "-y", f"tripo-cli@{VERSION}"]


def _call(*args: str, timeout: float = QUICK_TIMEOUT_S) -> tuple[ProcResult, dict]:
    """Run Tripo's command; its answer is the last JSON line of stdout."""
    result = run([*_command(), *args, "--json"], timeout=timeout, env=ENVIRONMENT)
    for line in reversed(result.stdout.splitlines()):
        if line.startswith("{"):
            try:
                return result, json.loads(line)
            except ValueError:
                continue
    return result, {}


def _error(result: ProcResult, answer: dict) -> str:
    return str(answer.get("error") or result.stderr.strip()[-600:]
               or f"exit {result.returncode}, no answer")


def _refused(what: str, result: ProcResult, answer: dict, data: dict | None = None) -> Envelope:
    signed_out = result.returncode == NOT_SIGNED_IN
    return failed(f"Tripo {what}: {_error(result, answer)}", data or {},
                  next="forjia services connect tripo" if signed_out
                  else answer.get("suggestion"))


def connect(region: str, dry_run: bool = False) -> Envelope:
    if dry_run:
        return ok("Would ask Tripo for a page and a one-time code for the person.",
                  {"command": [*_command(), "login", "--region", region, "--no-wait"]})
    result, answer = _call("login", "--region", region, "--no-wait")
    if answer.get("status") == "logged_in":
        return ok("Tripo is connected.", {"balance_credits": answer.get("balance")},
                  next="forjia services budget")
    if answer.get("status") == "pending":
        shown = {k: v for k, v in answer.items() if k not in ("status", "key")}
        return ok("Waiting for the person: give them the page and the code. The key arrives by "
                  "itself.", {"waiting": True, **shown},
                  next="After they approve, run forjia services connect tripo again")
    return _refused("could not start the sign-in", result, answer)


def status() -> Envelope:
    result, answer = _call("balance")
    if not result.ok or "balance" not in answer:
        return _refused("is not ready", result, answer)
    usd = round(answer["balance"] * USD_PER_CREDIT, 2)
    return ok(f"Tripo is connected, with about {usd:.2f} USD of balance.",
              {"balance_credits": answer["balance"], "balance_usd": usd,
               **ledger.totals(ledger.read())})


def _arguments(prompt: str | None, images: list[str], model: str, texture: bool, rig: bool,
               faces: int | None, out: str) -> list[str]:
    if bool(prompt) == bool(images):
        raise BadInput("Give --prompt or --image, one of the two.")
    if len(images) > 4:
        raise BadInput("Tripo takes 1 to 4 pictures of the same object.")
    for image in images:
        if not Path(image).is_file() or Path(image).suffix.lower() not in PICTURES:
            raise BadInput(f"Not a picture ({', '.join(PICTURES)}): {image}")
    if prompt and (prompt.startswith(("-", "@")) or Path(prompt).exists()):
        raise BadInput("--prompt must describe the model in words, not name a file or an option.")
    inputs = [str(Path(image).resolve()) for image in images] or [prompt]
    if os.name == "nt" and WINDOWS_SPECIAL & set("".join([*inputs, out])):
        # npx is a .cmd file there, and cmd.exe would read these characters as commands.
        raise BadInput('On Windows use no line breaks and none of " % ^ & | < > ! in the prompt '
                       "or the paths.")
    args = ["make", *inputs, "--model", model, "-p", f"texture={str(texture).lower()}",
            "-p", f"pbr={str(texture).lower()}", "--out", out]
    if faces:
        args += ["-p", f"face_limit={faces}"]
    return [*args, "--then", "rig"] if rig else args


def _estimate(args: list[str], rig: bool) -> tuple[float, dict] | Envelope:
    result, plan = _call(*args, "--dry-run")
    if not result.ok or not plan.get("valid"):
        problems = plan.get("errors") or [_error(result, plan)]
        return failed("Tripo refuses this request; nothing was spent.", {"problems": problems})
    credits = plan.get("generation_credits_estimate")
    if not isinstance(credits, int | float) or credits <= 0:
        return failed("Tripo gives no price for this request, so forjia does not run it.")
    return round((credits + (RIG_CREDITS if rig else 0)) * USD_PER_CREDIT, 4), plan


def _record(answer: dict, model: str, source: dict, usd: float | None) -> str | None:
    """Write where the model came from beside it; the asset list and the store form need it."""
    if not answer.get("model_file"):
        return None
    entry = catalog.get("tripo")
    target = Path(answer["model_file"] + ".service.json")
    target.write_text(json.dumps({
        "service": "tripo", "source": "ai-generated", "ai_tool": f"Tripo {model}",
        "date": datetime.now(UTC).date().isoformat(), "task_id": answer.get("task_id"),
        "spent_usd": usd, "terms": entry["terms"], **source}, indent=2) + "\n", encoding="utf-8")
    return str(target)


def make(prompt: str | None, images: list[str], model: str, out: str, texture: bool = True,
         rig: bool = False, faces: int | None = None, dry_run: bool = False) -> Envelope:
    args = _arguments(prompt, images, model, texture, rig, faces, out)
    estimate = _estimate(args, rig)
    if isinstance(estimate, Envelope):
        return estimate
    usd, plan = estimate
    warnings = list(plan.get("warnings") or [])
    if dry_run:
        data = ledger.read()
        reason = ledger.refusal(data, usd)
        return ok(f"It would cost about {usd:.2f} USD. Nothing was spent.",
                  {"estimate_usd": usd, "model": plan.get("model"), **ledger.totals(data)},
                  warnings + ([reason] if reason else []))
    source = {"prompt": prompt} if prompt else {"pictures": [Path(i).name for i in images]}
    index = ledger.reserve("tripo", usd, {"model": model, **source})
    result, answer = _call(*args, "--yes", timeout=MAKE_TIMEOUT_S)
    return _finish(index, result, answer, model, source, warnings)


def _finish(index: int, result: ProcResult, answer: dict, model: str, source: dict,
            warnings: list[str]) -> Envelope:
    credits = answer.get("credits_consumed")
    usd = round(credits * USD_PER_CREDIT, 4) if isinstance(credits, int | float) else None
    details = {"task_id": answer.get("task_id")}
    if result.ok and answer.get("model_file"):
        now = ledger.settle(index, "done", usd, {**details, "file": answer["model_file"]})
        if usd is None:
            warnings.append("Tripo did not say the cost; the estimate stays in the ledger")
        if (now["left_usd"] or 0) < 0:
            warnings.append("It cost more than its estimate and passed the cap: tell the person")
        data = {"model": answer["model_file"], "preview": answer.get("preview"),
                "record": _record(answer, model, source, usd), "spent_now_usd": usd, **now}
        return ok(f"Tripo made {answer['model_file']}.", data, warnings,
                  next=f"forjia review mesh {answer['model_file']}")
    refunded = (result.returncode in FREE_EXITS and usd is None) or (
        result.returncode == TASK_FAILED and "timeout" not in _error(result, answer).lower()
        and "timed out" not in _error(result, answer).lower() and usd is None)
    now = ledger.settle(index, "failed" if refunded else "unknown", 0 if refunded else usd,
                        details)
    if not refunded:
        warnings.append("It may have been charged, so it counts in the ledger. Never repeat it "
                        "before looking: the model may be ready on the person's Tripo account")
    envelope = _refused("did not deliver the model", result, answer, {**details, **now})
    envelope.warnings = warnings
    return envelope
