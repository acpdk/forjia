"""forjia services: the account guide, the spending cap, Tripo and the key scan. A small stand-in
program answers like Tripo's command, so nothing here uses the network or money."""

import json
import os
import sys
from datetime import date
from pathlib import Path

import pytest

from forjia.services import catalog, ledger, scan

KEY = "tsk_" + "a1B2" * 8
STAND_IN = """#!{python}
import json, os, pathlib, sys
a = sys.argv[1:]
here = pathlib.Path({here!r})
with open(here / "calls", "a") as calls:
    calls.write(json.dumps(a) + "\\n")
answers = json.loads((here / "answers.json").read_text())
kind = "plan" if "--dry-run" in a else a[0]
answer = answers[kind]
if kind == "make" and "--out" in a and answer.get("model_file"):
    pathlib.Path(answer["model_file"]).parent.mkdir(parents=True, exist_ok=True)
    pathlib.Path(answer["model_file"]).write_bytes(b"glTF")
print("progress", file=sys.stderr)
print(json.dumps(answer))
sys.exit(answers.get("exit", {{}}).get(kind, 0))
"""


@pytest.fixture
def tripo(tmp_path, monkeypatch):
    """Install a stand-in `tripo`; returns a function that sets its answers and its exit codes."""
    if os.name == "nt":
        pytest.skip("the stand-in is a script with a shebang line")
    program = tmp_path / "tripo"
    program.write_text(STAND_IN.format(python=sys.executable, here=str(tmp_path)), encoding="utf-8")
    program.chmod(0o755)
    monkeypatch.setenv("FORJIA_TRIPO", str(program))
    monkeypatch.delenv("TRIPO_API_KEY", raising=False)
    monkeypatch.delenv("TRIPO_HOME", raising=False)
    model = tmp_path / "work" / "art" / "model.glb"

    def answers(estimate=30, credits=30, exits=None, **others):
        done = {"task_id": "t-1", "credits_consumed": credits, "model_file": str(model),
                "preview": "p.png"}
        plan = {"valid": True, "model": "v3.1", "generation_credits_estimate": estimate}
        (tmp_path / "answers.json").write_text(json.dumps(
            {"plan": plan, "make": done, "exit": exits or {}, **others}), encoding="utf-8")
        return lambda: [json.loads(line) for line in
                        (tmp_path / "calls").read_text(encoding="utf-8").splitlines()]

    return answers


def make(forjia, *extra):
    return forjia("services", "make", "tripo", "--prompt", "<object>", "--out", "art", *extra)


def cap(forjia, amount):
    return forjia("services", "budget", "--set", amount, "--said", "<their words>")


def paid(calls):
    return [call for call in calls() if call[0] == "make" and "--dry-run" not in call]


def test_every_service_says_price_terms_and_the_route_without_account(forjia):
    code, envelope = forjia("services", "list")
    services = envelope["data"]["services"]
    assert code == 0 and set(services) == {"tripo", "elevenlabs", "retro-diffusion",
                                           "sketchfab"}
    for entry in services.values():
        assert entry["price"] and entry["free"] and entry["commercial"] and entry["without"]
        assert all(entry[k].startswith("https://") for k in ("account", "pricing", "terms"))
    assert [n for n, e in services.items() if e["state"] == "connected"] == list(services)


def test_the_route_without_account_names_real_skills():
    from forjia.locations import skills_dir
    for entry in catalog.load().values():
        assert all((skills_dir() / name / "SKILL.md").is_file() for name in entry["without"])


def test_a_list_is_filtered_and_a_wrong_kind_is_refused(forjia):
    code, envelope = forjia("services", "list", "--kind", "music")
    assert code == 0 and list(envelope["data"]["services"]) == ["elevenlabs"]
    assert forjia("services", "list", "--kind", "smell")[0] == 2


def test_old_prices_are_said():
    entry = {"checked": "2026-01-01", "pricing": "P", "terms": "T"}
    assert catalog.stale("x", entry, date(2026, 4, 1)) == []
    assert "91 days" in catalog.stale("x", entry, date(2026, 4, 2))[0]


def test_a_service_that_is_only_explained_says_so(forjia, monkeypatch):
    entry = {**catalog.get("tripo"), "state": "guide-only"}
    monkeypatch.setattr(catalog, "load", lambda: {"tripo": entry})
    assert forjia("services", "guide", "tripo")[1]["next"] is None
    assert "directly" in forjia("services", "list")[1]["summary"]
    assert forjia("services", "guide", "nobody")[0] == 2


def test_an_option_of_another_service_is_refused(forjia):
    assert forjia("services", "connect", "elevenlabs", "--region", "cn")[0] == 2
    assert forjia("services", "connect", "tripo", "--wait", "5")[0] == 2
    assert forjia("services", "connect", "nobody")[0] == 2


def test_the_sign_in_gives_a_page_and_never_a_key(forjia, tripo):
    tripo(login={"status": "pending", "user_code": "CODE", "verification_url": "https://page"})
    code, envelope = forjia("services", "connect", "tripo")
    assert code == 0 and envelope["data"]["waiting"]
    assert (envelope["data"]["user_code"], envelope["data"]["verification_url"]) == (
        "CODE", "https://page")
    tripo(login={"status": "logged_in", "key": KEY, "balance": 500})
    code, envelope = forjia("services", "connect", "tripo")
    assert code == 0 and KEY not in json.dumps(envelope)


def test_status_says_signed_out_and_the_balance(forjia, tripo):
    tripo(balance={"error": "no API key configured"}, exits={"balance": 3})
    code, envelope = forjia("services", "status", "tripo")
    assert code == 1 and envelope["next"] == "forjia services connect tripo"
    tripo(balance={"balance": 500, "frozen": 0})
    assert forjia("services", "status", "tripo")[1]["data"]["balance_usd"] == 5


def test_a_dry_run_gives_the_price_and_buys_nothing(forjia, tripo):
    calls = tripo(estimate=30)
    code, envelope = make(forjia, "--rig", "--dry-run")
    assert code == 0 and envelope["data"]["estimate_usd"] == 0.55  # 30 credits and a rig of 25
    assert not paid(calls) and not ledger.ledger_path().exists()


def test_nothing_is_bought_without_a_cap(forjia, tripo):
    calls = tripo()
    code, envelope = make(forjia)
    assert code == 1 and "no spending cap" in envelope["summary"] and not paid(calls)


def test_nothing_is_bought_above_what_is_left(forjia, tripo):
    calls = tripo(estimate=30)
    cap(forjia, "0.5")
    assert make(forjia)[0] == 0
    code, envelope = make(forjia)
    assert code == 1 and "0.20 are left" in envelope["summary"] and len(paid(calls)) == 1


def test_a_cap_needs_the_persons_words(forjia):
    assert forjia("services", "budget", "--set", "5")[0] == 2
    for wrong in ("-1", "nan", "inf"):
        assert forjia("services", "budget", f"--set={wrong}", "--said", "x")[0] == 2
    assert not ledger.ledger_path().exists()


def test_a_model_is_bought_recorded_and_counted(forjia, tripo):
    calls = tripo(estimate=30, credits=28)
    cap(forjia, "1")
    code, envelope = make(forjia)
    assert code == 0, envelope
    assert envelope["data"]["spent_usd"] == 0.28 and envelope["data"]["left_usd"] == 0.72
    record = json.loads(Path(envelope["data"]["record"]).read_text(encoding="utf-8"))
    assert record["source"] == "ai-generated" and record["terms"].startswith("https://")
    bought = paid(calls)[0]
    assert "--yes" in bought and bought[bought.index("--model") + 1] == "H3.1"


def test_a_cost_above_the_cap_is_said(forjia, tripo):
    tripo(estimate=30, credits=200)
    cap(forjia, "1")
    assert "passed the cap" in make(forjia)[1]["warnings"][-1]


@pytest.mark.parametrize("exit_code, error, state, counted", [
    (3, "no key", "failed", 0), (4, "insufficient credits", "failed", 0),
    (6, "task failed", "failed", 0), (6, "timeout after 1800s", "unknown", 0.3),
    (7, "network", "unknown", 0.3), (1, "crash", "unknown", 0.3)])
def test_a_refunded_call_costs_nothing_and_a_doubtful_one_counts(forjia, tripo, exit_code, error,
                                                                state, counted):
    tripo(make={"error": error}, exits={"make": exit_code})
    cap(forjia, "1")
    code, envelope = make(forjia)
    assert code == 1 and envelope["data"]["spent_usd"] == counted
    assert ledger.read()["entries"][0]["state"] == state


def test_a_request_without_a_price_is_not_run(forjia, tripo):
    calls = tripo(estimate=None)
    cap(forjia, "5")
    assert make(forjia)[0] == 1 and not paid(calls)
    calls = tripo(plan={"valid": False, "errors": ["bad faces"]}, exits={"plan": 2})
    assert make(forjia)[1]["data"]["problems"] == ["bad faces"] and not paid(calls)


def test_a_wrong_request_is_refused_before_tripo(forjia, tripo, tmp_path):
    tripo()
    base = ("services", "make", "tripo", "--out", "art")
    assert forjia(*base)[0] == 2
    assert forjia(*base, "--prompt", "x", "--image", "y.png")[0] == 2
    assert forjia(*base, "--image", "missing.png")[0] == 2
    assert forjia(*base, "--prompt", "@last")[0] == 2
    assert not (tmp_path / "calls").exists()


def test_a_broken_ledger_is_never_replaced(forjia, tripo):
    tripo()
    path = ledger.ledger_path()
    path.parent.mkdir()
    path.write_text('{"entries": 3}', encoding="utf-8")
    assert make(forjia)[0] == 2 and cap(forjia, "5")[0] == 2
    assert path.read_text(encoding="utf-8") == '{"entries": 3}'


def test_a_key_in_the_game_is_found_and_never_printed(forjia, tmp_path, monkeypatch, isolated_home):
    game = tmp_path / "game"
    game.mkdir()
    (game / "clean.gd").write_text("var task_id = 'tsk_short'\n", encoding="utf-8")
    assert forjia("services", "scan", game)[0] == 0
    (game / "data.bin").write_bytes(b"\0" * 50 + KEY.encode() + b"\0")
    monkeypatch.setenv("FREESOUND_API_KEY", "freesound-key-0123456789")
    (game / "sound.js").write_text("get('freesound-key-0123456789')", encoding="utf-8")
    code, envelope = forjia("services", "scan", game)
    text = json.dumps(envelope)
    assert code == 1 and len(envelope["data"]["problems"]) == 2
    assert "a tripo key" in text and "a freesound key" in text
    assert KEY not in text and "0123456789" not in text


def test_a_key_split_between_two_reads_is_found(tmp_path, monkeypatch):
    monkeypatch.setattr(scan, "CHUNK", 64)
    (tmp_path / "x.txt").write_bytes(b" " * 50 + KEY.encode())
    assert scan.leaks(tmp_path / "x.txt")[0]


def test_a_game_with_a_key_is_not_built(forjia, tmp_path):
    game = tmp_path / "game"
    game.mkdir()
    (game / "config.js").write_text(f"const key = '{KEY}'", encoding="utf-8")
    code, envelope = forjia("engine", "build", "--engine", "threejs", "--project", game)
    assert code == 1 and "Not built" in envelope["summary"] and KEY not in json.dumps(envelope)
