"""forjia services with a key: where it is kept, the page that asks for it, ElevenLabs and Retro
Diffusion. A small web server of this computer answers like each service, so nothing here uses the
network, money or the real password store."""

import base64
import json
import re
import subprocess
import sys
import threading
import urllib.error
import urllib.parse
import urllib.request
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from types import SimpleNamespace

import pytest

from forjia.proc import ProcResult
from forjia.services import elevenlabs, keypage, keys, ledger, retrodiffusion, sketchfab, web

KEY = "rdpk-" + "a1B2" * 8
PNG = b"\x89PNG\r\n\x1a\n" + b"\0" * 20
PLAN = {"tier": "starter", "character_limit": 1000, "character_count": 400,
        "max_credit_limit_extension": 0}
VOICE = ("--kind", "voice", "--voice", "v1", "--prompt", "x" * 1000, "--out", "art/line.mp3")
EFFECT = ("--kind", "sound-effects", "--seconds", "10", "--prompt", "<sound>",
          "--out", "art/hit.mp3")
SPRITE = ("--style", "rd_lite__default", "--size", "64x64", "--prompt", "<subject>",
          "--out", "art/a.png")


@pytest.fixture(autouse=True)
def own_store(monkeypatch):
    """Tests keep keys in a file of their own home, never in the store of the computer."""
    monkeypatch.setattr(keys, "_store", lambda: "file")
    for variable in keys.VARIABLES.values():
        monkeypatch.delenv(variable, raising=False)


@pytest.fixture
def service(monkeypatch):
    """A stand-in service. answers[path] = (status, body, headers), or a list used in order."""
    here = SimpleNamespace(answers={}, calls=[])

    class Handler(BaseHTTPRequestHandler):
        def _answer(self):
            size = int(self.headers.get("Content-Length") or 0)
            body = json.loads(self.rfile.read(size)) if size else None
            path = urllib.parse.urlsplit(self.path).path
            here.calls.append((path, body, dict(self.headers), self.path))
            name = path + (":price" if body and body.get("check_cost") else "")
            answer = here.answers.get(name, (404, {"detail": {"message": "nothing here"}}))
            if isinstance(answer, list):
                answer = answer.pop(0) if len(answer) > 1 else answer[0]
            status, content, headers = (*answer, {})[:3]
            if status == 0:  # the connection breaks with no answer
                self.close_connection = True
                return
            data = content if isinstance(content, bytes) else json.dumps(content).encode()
            self.send_response(status)
            for key, value in {"Content-Length": str(len(data)), **headers}.items():
                self.send_header(key, value)
            self.end_headers()
            self.wfile.write(data)

        do_GET = do_POST = _answer

        def log_message(self, *args):
            pass

    server = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    here.address = f"http://127.0.0.1:{server.server_port}"
    monkeypatch.setattr(elevenlabs, "API", here.address)
    monkeypatch.setattr(retrodiffusion, "API", here.address)
    monkeypatch.setattr(retrodiffusion, "POLL_S", 0)
    yield here
    server.shutdown()
    server.server_close()


@pytest.fixture
def eleven(service):
    keys.save("elevenlabs", KEY)
    service.answers = {
        "/v1/user/subscription": (200, PLAN), "/v1/voices/v1": (200, {"voice_id": "v1"}),
        "/v1/text-to-speech/v1": (200, b"ID3", {"character-cost": "1000", "request-id": "r"}),
        "/v1/sound-generation": (200, b"ID3"), "/v1/music": (200, b"ID3")}
    return service


@pytest.fixture
def retro(service):
    keys.save("retro-diffusion", KEY)
    result = {"balance_cost": 0.05, "model": "rd_lite",
              "base64_images": [base64.b64encode(PNG).decode()]}
    service.answers = {
        "/inferences:price": (200, {"balance_cost": 0.05, "model": "check_cost"}),
        "/inferences": (202, {"status": "accepted", "task_id": "t1"}),
        "/inferences/tasks/t1": [(200, {"status": "pending"}), (503, {}),
                                 (200, {"status": "succeeded", "result": result})]}
    return service


def cap(forjia, amount="1"):
    assert forjia("services", "budget", "--set", amount, "--said", "<their words>")[0] == 0


def paid(service, *paths):
    return [c for c in service.calls if c[0] in paths and not (c[1] or {}).get("check_cost")]


# The key

def test_a_key_is_kept_out_of_the_game_and_only_this_user_reads_it(isolated_home):
    keys.save("elevenlabs", KEY)
    path = isolated_home / ".forjia" / "keys.json"
    assert keys.get("elevenlabs") == KEY and path.is_file()
    if sys.platform != "win32":
        assert path.stat().st_mode & 0o077 == 0
    assert not list(Path.cwd().rglob("*"))
    assert keys.forget("elevenlabs") and keys.get("elevenlabs") is None
    assert not keys.forget("elevenlabs") and KEY not in path.read_text(encoding="utf-8")


@pytest.mark.parametrize("store", ["macos", "secret-tool"])
def test_a_password_store_gets_the_key_by_standard_input(monkeypatch, isolated_home, store):
    kept = {}

    def program(args, timeout=0, input_text=None):
        assert KEY not in " ".join(args)
        if input_text:
            kept["key"] = re.search(r"rdpk-\w+", input_text)[0]
        elif args[1] in ("delete-generic-password", "clear"):
            kept.clear()
        return ProcResult(args, 0 if kept or input_text else 1, kept.get("key", ""), "")

    monkeypatch.setattr(keys, "_store", lambda: store)
    monkeypatch.setattr(keys, "run", program)
    keys.save("retro-diffusion", KEY)
    assert keys.get("retro-diffusion") == KEY
    assert KEY not in (isolated_home / ".forjia" / "keys.json").read_text(encoding="utf-8")
    assert keys.forget("retro-diffusion") and not kept


def test_a_locked_linux_store_falls_back_to_the_private_file(monkeypatch):
    monkeypatch.setattr(keys, "_store", lambda: "secret-tool")
    monkeypatch.setattr(keys, "run", lambda args, **_: ProcResult(args, 1, "", "locked"))
    assert "only this user" in keys.save("elevenlabs", KEY) and keys.get("elevenlabs") == KEY


@pytest.mark.skipif(sys.platform != "win32", reason="the Windows Credential Manager")
def test_the_windows_store_keeps_and_deletes_a_key():
    target = "forjia/test-only"
    try:
        assert keys._windows_put(target, KEY) and keys._windows_take(target) == KEY
    finally:
        keys._windows_drop(target)
    assert keys._windows_take(target) is None


def test_a_stored_key_inside_the_game_is_found(forjia):
    plain = "0123456789abcdef0123456789abcdef"  # a shape no service declares
    keys.save("elevenlabs", plain)
    Path("sound.js").write_text(f"play('{plain}')", encoding="utf-8")
    code, envelope = forjia("services", "scan")
    assert code == 1 and "a elevenlabs key" in str(envelope) and plain not in str(envelope)


# The page

def browse(monkeypatch, visit):
    """Replace the browser with visit(address), in its own thread."""
    failures = []

    def run(address):
        try:
            visit(address)
        except Exception as exc:
            failures.append(exc)

    monkeypatch.setattr(keypage.webbrowser, "open", lambda address: threading.Thread(
        target=run, args=(address,)).start() or True)
    return failures


def send(address, key, **headers):
    data = urllib.parse.urlencode({"key": key}).encode()
    with urllib.request.urlopen(urllib.request.Request(address, data, headers)) as answer:
        return answer.read().decode()


def test_the_page_takes_the_key_and_the_answer_never_shows_it(forjia, service, monkeypatch):
    service.answers = {"/inferences/credits": [
        (401, {"error": {"code": "invalid_token", "message": "Invalid token"}}),
        (200, {"balance": 0.5})]}
    seen = []

    def visit(address):
        with urllib.request.urlopen(address) as answer:
            seen.append(answer.read().decode())
        seen.extend([send(address, "short"), send(address, KEY), send(address, KEY)])

    failures = browse(monkeypatch, visit)
    code, envelope = forjia("services", "connect", "retro-diffusion", "--wait", "20")
    assert code == 0 and envelope["data"]["balance_usd"] == 0.5 and not failures
    assert keys.get("retro-diffusion") == KEY
    assert KEY not in json.dumps(envelope) + "".join(seen)
    assert "does not look like a key" in seen[1] and "Invalid token" in seen[2]


def test_the_page_answers_nobody_else(forjia, monkeypatch):
    codes = []

    def visit(address):
        root = address.rsplit("/", 1)[0]
        for where, headers in ((root + "/", {}), (address, {"Host": "evil.example"}),
                               (address, {"Origin": "https://evil.example"})):
            try:
                send(where, KEY, **headers)
            except urllib.error.HTTPError as exc:
                codes.append(exc.code)

    failures = browse(monkeypatch, visit)
    code, envelope = forjia("services", "connect", "elevenlabs", "--wait", "2")
    assert code == 1 and "Nobody gave a key" in envelope["summary"]
    assert codes == [404, 404, 404] and not failures and keys.get("elevenlabs") is None


def test_a_dry_run_opens_nothing(forjia, monkeypatch):
    monkeypatch.setattr(keypage, "ask", lambda *_: pytest.fail("it opened the page"))
    assert forjia("services", "connect", "elevenlabs", "--dry-run")[0] == 0


def test_a_key_for_elevenlabs_without_the_user_permission_is_accepted(service):
    service.answers = {"/v1/user/subscription": (
        401, {"detail": {"status": "missing_permissions", "message": "no user_read"}})}
    assert elevenlabs._no_permission(elevenlabs._read_account(KEY))
    assert "free plan" in elevenlabs._plan_warnings({})[0]


def test_disconnect_deletes_the_key_and_tripo_has_none(forjia):
    keys.save("elevenlabs", KEY)
    assert forjia("services", "disconnect", "elevenlabs")[0] == 0
    assert keys.get("elevenlabs") is None
    assert forjia("services", "disconnect", "tripo")[0] == 2


def test_a_redirect_never_carries_the_key_away(service):
    service.answers = {"/a": (302, b"", {"Location": f"{service.address}/b"}), "/b": (200, {})}
    assert not web.call(f"{service.address}/a", {"xi-api-key": KEY}).ok
    assert [call[0] for call in service.calls] == ["/a"]


# ElevenLabs

def test_a_voice_line_is_bought_recorded_and_counted(forjia, eleven):
    cap(forjia)
    code, envelope = forjia("services", "make", "elevenlabs", *VOICE, "--language", "es")
    assert code == 0, envelope
    assert envelope["data"]["spent_usd"] == 0.08 and not envelope["warnings"]
    assert Path("art/line.mp3").read_bytes() == b"ID3"
    record = json.loads(Path(envelope["data"]["record"]).read_text(encoding="utf-8"))
    assert record["plan"] == "starter" and record["ai_tool"] == "ElevenLabs eleven_v4"
    _, body, headers, full = paid(eleven, "/v1/text-to-speech/v1")[0]
    assert body["language_code"] == "es" and full.endswith("output_format=mp3_44100_128")
    assert KEY in headers.values() and KEY not in ledger.ledger_path().read_text(encoding="utf-8")


def test_sounds_and_music_are_priced_by_their_length(forjia, eleven):
    make = ("services", "make", "elevenlabs")
    assert forjia(*make, *EFFECT, "--dry-run")[1]["data"]["estimate_usd"] == 0.02
    music = ("--kind", "music", "--seconds", "60", "--prompt", "<music>", "--out", "m.mp3")
    assert forjia(*make, *music, "--dry-run")[1]["data"]["estimate_usd"] == 0.15
    assert not eleven.calls and not ledger.ledger_path().exists()
    cap(forjia)
    code, envelope = forjia(*make, *music)
    assert code == 0 and eleven.calls[-1][1]["force_instrumental"] is True
    assert "music_terms" in Path(envelope["data"]["record"]).read_text(encoding="utf-8")


def test_elevenlabs_needs_a_cap_and_a_key(forjia, eleven):
    code, envelope = forjia("services", "make", "elevenlabs", *EFFECT)
    assert code == 1 and "no spending cap" in envelope["summary"]
    assert not paid(eleven, "/v1/sound-generation")
    keys.forget("elevenlabs")
    cap(forjia)
    code, envelope = forjia("services", "make", "elevenlabs", *EFFECT)
    assert code == 1 and envelope["next"] == "forjia services connect elevenlabs"


@pytest.mark.parametrize("sharing", [{"rate": 2.5}, {"fiat_rate": 0.1}])
def test_a_voice_with_its_own_price_is_refused(forjia, eleven, sharing):
    eleven.answers["/v1/voices/v1"] = (200, {"sharing": sharing})
    cap(forjia)
    code, envelope = forjia("services", "make", "elevenlabs", *VOICE)
    assert code == 2 and "its own price" in envelope["summary"]
    assert not paid(eleven, "/v1/text-to-speech/v1")


def test_the_free_plan_and_extra_charges_are_said(forjia, eleven):
    eleven.answers["/v1/user/subscription"] = (
        200, {**PLAN, "tier": "free", "max_credit_limit_extension": "unlimited"})
    cap(forjia)
    warnings = forjia("services", "make", "elevenlabs", *EFFECT)[1]["warnings"]
    assert "never be used commercially" in warnings[0] and "above its plan" in warnings[1]


@pytest.mark.parametrize("status, state, counted", [
    (401, "failed", 0), (402, "failed", 0), (422, "failed", 0), (500, "unknown", 0.02),
    (0, "unknown", 0.02)])
def test_only_a_sure_refusal_is_free(forjia, eleven, status, state, counted):
    eleven.answers["/v1/sound-generation"] = (status, {"detail": {"message": "why"}})
    cap(forjia)
    code, envelope = forjia("services", "make", "elevenlabs", *EFFECT)
    assert code == 1 and envelope["data"]["spent_usd"] == counted
    assert ledger.read()["entries"][0]["state"] == state and not Path("art/hit.mp3").exists()


@pytest.mark.parametrize("wrong", [
    ("--kind", "sound-effects"), ("--kind", "sound-effects", "--seconds", "31"),
    ("--kind", "music", "--seconds", "nan"), ("--kind", "voice"),
    ("--kind", "voice", "--voice", "v1", "--loop"),
    ("--kind", "music", "--seconds", "9", "--format", "wav_44100")])
def test_a_wrong_sound_is_refused_before_the_service(forjia, eleven, wrong):
    code, _ = forjia("services", "make", "elevenlabs", *wrong, "--prompt", "x", "--out", "a.mp3")
    assert code == 2 and not eleven.calls


def test_a_file_is_never_replaced_nor_paid_for_nothing(forjia, eleven):
    cap(forjia)
    Path("art").mkdir()
    Path("art/hit.mp3").write_bytes(b"mine")
    assert forjia("services", "make", "elevenlabs", *EFFECT)[0] == 2
    assert Path("art/hit.mp3").read_bytes() == b"mine" and not eleven.calls


def test_the_voices_are_listed(forjia, eleven):
    eleven.answers["/v2/voices"] = (200, {"has_more": True, "voices": [
        {"voice_id": "v1", "name": "N", "samples": None}]})
    code, envelope = forjia("services", "options", "elevenlabs", "--search", "calm")
    assert code == 0 and envelope["data"]["voices"] == [{"voice": "v1", "name": "N"}]
    assert "include_custom_rates=false" in eleven.calls[0][3] and envelope["warnings"]
    assert forjia("services", "options", "tripo")[0] == 2


# Retro Diffusion

def test_a_picture_is_bought_recorded_and_counted(forjia, retro):
    cap(forjia)
    code, envelope = forjia("services", "make", "retro-diffusion", *SPRITE, "--transparent")
    assert code == 0, envelope
    assert Path("art/a.png").read_bytes() == PNG and envelope["data"]["left_usd"] == 0.95
    record = json.loads(Path("art/a.png.service.json").read_text(encoding="utf-8"))
    assert record["task_id"] == "t1" and record["spent_usd"] == 0.05
    bought = paid(retro, "/inferences")
    assert len(bought) == 1 and bought[0][1]["remove_bg"] is True
    entry = ledger.read()["entries"][0]
    assert entry["state"] == "done" and entry["idempotency_key"]


def test_the_price_comes_from_the_service_and_buys_nothing(forjia, retro):
    code, envelope = forjia("services", "make", "retro-diffusion", *SPRITE, "--dry-run")
    assert code == 0 and envelope["data"]["estimate_usd"] == 0.05
    assert not paid(retro, "/inferences") and not Path("art").exists()
    retro.answers["/inferences:price"] = (200, {})
    cap(forjia)
    assert forjia("services", "make", "retro-diffusion", *SPRITE)[0] == 1
    assert not paid(retro, "/inferences")


def test_nothing_is_drawn_above_the_cap(forjia, retro):
    cap(forjia, "0.04")
    code, envelope = forjia("services", "make", "retro-diffusion", *SPRITE)
    assert code == 1 and "0.04 are left" in envelope["summary"] and not paid(retro, "/inferences")


def test_a_lost_answer_is_asked_again_with_the_same_key_so_it_is_paid_once(forjia, retro):
    retro.answers["/inferences"] = [(0, b""), (202, {"task_id": "t1"})]
    cap(forjia)
    assert forjia("services", "make", "retro-diffusion", *SPRITE)[0] == 0
    sent = [call[2]["Idempotency-Key"] for call in paid(retro, "/inferences")]
    assert len(sent) == 2 and sent[0] == sent[1]


@pytest.mark.parametrize("task, state, counted", [
    ((200, {"status": "failed", "error": {"detail": "why"}}), "failed", 0),
    ((404, {"error": {"message": "gone"}}), "unknown", 0.05)])
def test_a_failed_picture_is_free_and_a_lost_one_counts(forjia, retro, task, state, counted):
    retro.answers["/inferences/tasks/t1"] = task
    cap(forjia)
    code, envelope = forjia("services", "make", "retro-diffusion", *SPRITE)
    assert code == 1 and envelope["data"]["spent_usd"] == counted
    entry = ledger.read()["entries"][0]
    assert entry["state"] == state and entry["task_id"] == "t1"


def test_a_picture_that_never_ends_counts(forjia, retro, monkeypatch):
    monkeypatch.setattr(retrodiffusion, "WAIT_S", 0)
    retro.answers["/inferences/tasks/t1"] = (200, {"status": "running"})
    cap(forjia)
    code, envelope = forjia("services", "make", "retro-diffusion", *SPRITE)
    assert code == 1 and "in time" in envelope["summary"] and envelope["data"]["spent_usd"] == 0.05


def test_many_pictures_and_animations_get_their_own_names(forjia, retro):
    pictures = [base64.b64encode(data).decode() for data in (PNG, PNG, b"GIF89a")]
    retro.answers["/inferences/tasks/t1"] = (200, {"status": "succeeded", "result": {
        "balance_cost": 0.05, "base64_images": pictures}})
    cap(forjia)
    files = forjia("services", "make", "retro-diffusion", *SPRITE, "--count", "3")[1]["data"]
    assert [Path(name).name for name in files["files"]] == ["a.png", "a_2.png", "a.gif"]


def test_pictures_that_cannot_be_read_are_not_a_success(forjia, retro):
    retro.answers["/inferences/tasks/t1"] = (200, {"status": "succeeded", "result": {
        "balance_cost": 0.05, "output_urls": ["http://insecure.example/x.png"]}})
    cap(forjia)
    code, envelope = forjia("services", "make", "retro-diffusion", *SPRITE)
    assert code == 1 and "do not make them again" in envelope["next"]
    assert envelope["data"]["spent_usd"] == 0.05


def test_a_wrong_picture_request_is_refused_before_the_service(forjia, retro):
    Path("no.png").write_bytes(b"not a picture")
    base = ("services", "make", "retro-diffusion", "--style", "s", "--out", "a.png")
    for wrong in (("--size", "64"), ("--size", "64x64", "--count", "0"),
                  ("--size", "64x64", "--strength", "0.5"),
                  ("--size", "64x64", "--input", "no.png")):
        assert forjia(*base, *wrong)[0] == 2
    assert not retro.calls


def test_the_styles_and_the_balance_are_read(forjia, retro):
    retro.answers |= {"/inferences/credits": (200, {"balance": 2.5}), "/styles/selector": (200, {
        "styles": [{"prompt_style": "a__one", "max_width": 64, "x": 1}, {"prompt_style": "b"}]})}
    assert forjia("services", "status", "retro-diffusion")[1]["data"]["balance_usd"] == 2.5
    styles = forjia("services", "options", "retro-diffusion", "--search", "ONE")[1]["data"]
    assert styles["styles"] == [{"prompt_style": "a__one", "max_width": 64}]


def test_the_command_line_never_offers_an_option_for_the_key():
    shown = subprocess.run([sys.executable, "-m", "forjia", "services", "connect", "--help"],
                           capture_output=True, text=True, check=True).stdout
    assert "--key" not in shown


def test_sketchfab_is_connected_only_with_a_token_it_accepts(forjia, service, monkeypatch):
    monkeypatch.setattr(sketchfab, "ME", f"{service.address}/v3/me")
    monkeypatch.setattr(keypage, "ask", lambda label, page, accept, wait: asked.append(
        accept(KEY)))
    asked = []
    service.answers["/v3/me"] = (401, {"detail": "Invalid token."})
    forjia("services", "connect", "sketchfab")
    assert "did not accept it" in asked[0] and keys.stored("sketchfab") is None
    assert forjia("services", "status", "sketchfab")[0] == 1
    service.answers["/v3/me"] = (200, {"username": "someone"})
    code, envelope = forjia("services", "connect", "sketchfab")
    assert code == 0 and asked[1] is None and keys.get("sketchfab") == KEY
    assert service.calls[-1][2]["Authorization"] == f"Token {KEY}"
    assert KEY not in json.dumps(envelope) and "someone" not in json.dumps(envelope)
    assert forjia("services", "status", "sketchfab")[0] == 0
    assert forjia("services", "options", "sketchfab")[0] == 2
