"""ElevenLabs: speech, sound effects and music. https://elevenlabs.io/docs/api-reference"""

from __future__ import annotations

import math
from urllib.parse import quote, urlencode

from forjia.envelope import BadInput, Envelope, ok
from forjia.services import keyed, keys, ledger, origin, web

NAME = "elevenlabs"
API = "https://api.elevenlabs.io"
MAKE_TIMEOUT_S = 600
# US dollars, https://elevenlabs.io/pricing/api. A plan pays them with its included credits.
VOICE_USD_PER_1000 = {"eleven_v4": 0.08, "eleven_v3": 0.08, "eleven_multilingual_v2": 0.08,
                      "eleven_flash_v2_5": 0.04}
EFFECT_USD_PER_MIN, MUSIC_USD_PER_MIN = 0.12, 0.15
EFFECT_MODEL, MUSIC_MODEL = "eleven_text_to_sound_v3", "music_v2_5"
SECONDS = {"sound-effects": (0.5, 30), "music": (3, 600)}
FORMATS = ("mp3_44100_128", "mp3_44100_192", "wav_44100", "wav_48000")
MUSIC_TERMS = "https://elevenlabs.io/music-terms"


def _head(key: str) -> dict[str, str]:
    return {"xi-api-key": key}


def _account(answer: web.Answer) -> dict:
    """The plan, the credits left, and if the account may be charged beyond them."""
    data = answer.json()
    if not answer.ok or "tier" not in data:
        return {}
    return {"plan": data["tier"],
            "credits_left": data.get("character_limit", 0) - data.get("character_count", 0),
            "extra_charges": data.get("max_credit_limit_extension") not in (0, None)}


def _plan_warnings(account: dict) -> list[str]:
    if not account:
        return ["The plan could not be read (the key has no User permission): a file made on the "
                "free plan cannot be used commercially"]
    lines = []
    if account["plan"] == "free":
        lines.append("Free plan: what is made now can never be used commercially, also after "
                     "paying later")
    if account["extra_charges"]:
        lines.append("The account allows charges above its plan; the person can turn them off, or "
                     "give the key a credit limit, on the site")
    return lines


def _read_account(key: str) -> web.Answer:
    return web.call(f"{API}/v1/user/subscription", _head(key))


def _no_permission(answer: web.Answer) -> bool:
    """A good key that may not read the account; the service answers 401 for this too."""
    detail = answer.json().get("detail")
    said = {detail.get("status"), detail.get("code")} if isinstance(detail, dict) else set()
    return bool(said & {"missing_permissions", "insufficient_permissions"})


def connect(wait_s: float, dry_run: bool = False) -> Envelope:
    def check(key: str) -> tuple[str | None, dict]:
        answer = _read_account(key)
        if answer.ok or _no_permission(answer):
            account = _account(answer)
            return None, {**account, "notes": _plan_warnings(account)}
        return f"ElevenLabs did not accept it. {answer.error()}", {}

    return keyed.connect(NAME, check, wait_s, dry_run)


def status() -> Envelope:
    answer = _read_account(keys.need(NAME))
    if not answer.ok and not _no_permission(answer):
        return keyed.refused(NAME, "is not ready", answer)
    account = _account(answer)
    plan = account.get("plan", "a plan the key may not read")
    return ok(f"ElevenLabs is connected, on {plan}.", {**account, **ledger.totals(ledger.read())},
              _plan_warnings(account))


def options(search: str | None) -> Envelope:
    """The voices of the account. Those with their own price are left out: it is not published."""
    query = {"page_size": 100, "include_custom_rates": "false", **({"search": search} if search
                                                                   else {})}
    answer = web.call(f"{API}/v2/voices?{urlencode(query)}", _head(keys.need(NAME)))
    if not answer.ok:
        return keyed.refused(NAME, "gave no voices", answer)
    data = answer.json()
    facts = ("name", "category", "labels", "description", "preview_url")
    voices = [{"voice": v["voice_id"], **{k: v[k] for k in facts if v.get(k)}}
              for v in data.get("voices", [])]
    return ok(f"{len(voices)} voice(s) of the account.", {"voices": voices},
              ["There are more: use --search"] if data.get("has_more") else [])


def _usd(kind: str, text: str, seconds: float | None, model: str | None) -> float:
    if kind == "voice":
        usd = len(text) * VOICE_USD_PER_1000[model or "eleven_v4"] / 1000
    else:
        usd = seconds * (EFFECT_USD_PER_MIN if kind == "sound-effects" else MUSIC_USD_PER_MIN) / 60
    return math.ceil(round(usd * 10_000, 6)) / 10_000


def _check(args) -> None:
    """Refuse an option that this kind would ignore, and what the service would refuse."""
    allowed = {"voice": {"voice", "model", "language"}, "sound-effects": {"seconds", "loop"},
               "music": {"seconds", "vocals"}}[args.kind]
    given = {name for name in ("voice", "model", "language", "seconds", "loop", "vocals")
             if getattr(args, name)}
    if given - allowed:
        raise BadInput(f"--kind {args.kind} does not use --{', --'.join(sorted(given - allowed))}.")
    if not args.prompt.strip():
        raise BadInput("--prompt is empty.")
    if args.kind == "voice":
        if not args.voice:
            raise BadInput("--kind voice needs --voice.", next=f"forjia services options {NAME}")
        return
    low, high = SECONDS[args.kind]
    if args.seconds is None or not low <= args.seconds <= high:
        raise BadInput(f"--kind {args.kind} needs --seconds from {low} to {high}: the price "
                       "depends on it.")
    if args.kind == "music" and args.format.startswith("wav"):
        raise BadInput("ElevenLabs gives no WAV for music; use an mp3 format.")


def _request(args) -> tuple[str, dict, str]:
    """Address, body and model."""
    if args.kind == "voice":
        model = args.model or "eleven_v4"
        body = {"text": args.prompt, "model_id": model}
        if args.language:
            body["language_code"] = args.language
        return f"/v1/text-to-speech/{quote(args.voice, safe='')}", body, model
    if args.kind == "sound-effects":
        return "/v1/sound-generation", {"text": args.prompt, "model_id": EFFECT_MODEL,
                                        "duration_seconds": args.seconds,
                                        "loop": args.loop}, EFFECT_MODEL
    return "/v1/music", {"prompt": args.prompt, "model_id": MUSIC_MODEL,
                         "music_length_ms": round(args.seconds * 1000),
                         "force_instrumental": not args.vocals}, MUSIC_MODEL


def _voice_problem(voice: str, key: str) -> str | None:
    answer = web.call(f"{API}/v1/voices/{quote(voice, safe='')}", _head(key))
    if not answer.ok:
        return f"The voice cannot be read, so its price is not sure. {answer.error()}"
    sharing = answer.json().get("sharing") or {}
    if sharing.get("fiat_rate") or sharing.get("rate") not in (None, 0, 1):
        return "This voice has its own price, which forjia cannot work out. Choose another."
    return None


def make(args) -> Envelope:
    _check(args)
    usd = _usd(args.kind, args.prompt, args.seconds, args.model)
    path, body, model = _request(args)
    key = keys.get(NAME) if args.dry_run else keys.need(NAME)
    if args.kind == "voice" and key:
        problem = _voice_problem(args.voice, key)
        if problem:
            raise BadInput(problem, next=f"forjia services options {NAME}")
    if args.dry_run:
        return keyed.price(NAME, usd, {"model": model},
                           [] if key else ["Not connected: the voice and the plan were not looked "
                                           "at"])
    out = origin.free_place(args.out, (f".{args.format[:3]}",))
    account = _account(_read_account(key))
    source = {"kind": args.kind, "prompt": args.prompt, "voice": args.voice}
    index = ledger.reserve(NAME, usd, {"model": model, **source})
    answer = web.call(f"{API}{path}?output_format={args.format}", _head(key), body,
                      MAKE_TIMEOUT_S)
    details = {"request_id": answer.headers.get("request-id")}
    if not answer.ok or not answer.body:
        return keyed.lost(NAME, index, answer, details, free=answer.refused)
    credits = answer.headers.get("character-cost")
    now = ledger.settle(index, "done", usd, {**details, "credits": credits, "file": str(out)})
    origin.write(out, answer.body)
    extra = {"plan": account.get("plan"), **source,
             **({"music_terms": MUSIC_TERMS} if args.kind == "music" else {})}
    note = origin.record(out, NAME, f"ElevenLabs {model}", usd, **extra)
    return ok(f"ElevenLabs made {out}.", {"file": str(out), "record": note, "spent_now_usd": usd,
                                          "credits": credits, **now},
              _plan_warnings(account), next=f"forjia audio report {out}")
