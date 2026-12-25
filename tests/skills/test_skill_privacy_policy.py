"""Tests for skills/privacy-policy/scripts/check_privacy.py."""

import json
import subprocess
import sys
from pathlib import Path

import pytest

SKILL = Path(__file__).resolve().parents[2] / "skills/privacy-policy"
SCRIPT = SKILL / "scripts/check_privacy.py"
FACTS = {"game": "Test Game", "developer": "Test Studio", "contact": "privacy@example.com",
         "policy_date": "2026-01-02", "policy_url": "", "for_children": False,
         "collects": [{"data": "crash reports", "source": "an SDK", "purpose": "to fix crashes",
                       "shared_with": "Crash Company", "kept": "90 days",
                       "deletion": "by writing to the contact"}],
         "signals": {}}
POLICY = """# Privacy policy of Test Game
2026-01-02
## Who is responsible
Test Studio, <privacy@example.com>
## What the game collects
Crash
reports, which Crash Company receives.
"""


def run(*args):
    result = subprocess.run([sys.executable, str(SCRIPT), *map(str, args), "--json"],
                            capture_output=True, text=True, encoding="utf-8", check=False)
    return result.returncode, json.loads(result.stdout)


def facts(tmp_path, **changes):
    path = tmp_path / "privacy.json"
    path.write_text(json.dumps(FACTS | changes), encoding="utf-8")
    return path


def policy(tmp_path, text=POLICY, name="policy.md"):
    path = tmp_path / name
    path.write_text(text, encoding="utf-8")
    return path


def project(tmp_path, files):
    for name, text in files.items():
        path = tmp_path / "game" / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8")
    (tmp_path / "game").mkdir(exist_ok=True)
    return tmp_path / "game"


@pytest.mark.parametrize(("signal", "name", "text"), [
    ("network", "net.gd", "var request := HTTPRequest.new()"),
    ("network", "src/api.js", "await fetch(url)"),
    ("network", "Api.cs", "using UnityEngine.Networking; UnityWebRequest.Get(url);"),
    ("network", "src/store/api.js", "fetch(u)"),
    ("network", "net.gd", "SteamMultiplayerPeer.new()"),
    ("analytics", "package.json", '{"dependencies": {"firebase": "12"}}'),
    ("analytics", "index.html", "https://www.googletagmanager.com/gtag/js"),
    ("ads", "Packages/manifest.json", '{"com.unity.ads": "4.0.0"}'),
    ("analytics", "Packages/manifest.json", '{"com.unity.services.analytics": "6.0.0"}'),
    ("crash-reports", "package.json", '{"dependencies": {"@sentry/browser": "9"}}'),
    ("accounts", "Game.uproject", '{"Plugins": [{"Name": "OnlineSubsystemEOS"}]}'),
    ("purchases", "Packages/manifest.json", '{"com.unity.purchasing": "5.0.0"}'),
    ("permissions", "export_presets.cfg", "permissions/record_audio=true"),
    ("identifiers", "id.gd", "OS.get_unique_id()"),
])
def test_the_scan_names_each_kind_of_signal(signal, name, text, tmp_path):
    code, report = run("scan", project(tmp_path, {name: text}))
    assert code == 0 and report["signals"][signal] == [name]


def test_the_scan_is_silent_on_a_game_that_sends_nothing(tmp_path):
    root = project(tmp_path, {"player.gd": "func jump():\n\tvelocity.y = -400",
                              "export_presets.cfg": "permissions/record_audio=false",
                              "node_modules/x/index.js": "fetch(url)", "art.png": "HTTPRequest"})
    assert run("scan", root) == (0, {"ok": True, "signals": {}, "skipped": []})


def test_a_signal_without_an_explanation_fails(tmp_path):
    root = project(tmp_path, {"src/load.js": "fetch('levels.json')"})
    code, report = run("check", facts(tmp_path), "--project", root)
    assert code == 1 and "signals.network" in report["problems"][0]
    told = facts(tmp_path, signals={"network": "Loads the game's own levels."})
    assert run("check", told, "--project", root)[0] == 0


def test_the_policy_says_every_fact_and_holds_no_blank(tmp_path):
    path = facts(tmp_path)
    assert run("check", path, "--policy", policy(tmp_path))[0] == 0
    for lost in ("Test Game", "Test Studio", "privacy@example.com", "2026-01-02",
                 "Crash Company", "# Privacy policy of "):
        code, report = run("check", path, "--policy", policy(tmp_path, POLICY.replace(lost, "")))
        assert code == 1, (lost, report)
    code, report = run("check", path, "--policy", policy(tmp_path, POLICY + "<how long>\n"))
    assert code == 1 and "still blank" in report["problems"][0]


def test_a_translation_keeps_the_names_and_the_sections(tmp_path):
    path, first = facts(tmp_path), policy(tmp_path)
    same = policy(tmp_path, "# Privacidad de Test Game\n## Responsable\nTest Studio, "
                  "privacy@example.com\n## Datos\nInformes de fallos.\n", "es.md")
    assert run("check", path, "--policy", first, "--translation", same)[0] == 0
    short = policy(tmp_path, "# Test Game\nTest Studio, privacy@example.com\n", "short.md")
    code, report = run("check", path, "--policy", first, "--translation", short)
    assert code == 1 and "sections" in report["problems"][0]
    assert run("check", path, "--translation", same)[0] == 2


@pytest.mark.parametrize(("url", "code"), [
    ("https://studio.test/privacy", 0), ("", 1), ("http://studio.test/privacy", 1),
    ("https://example.com/privacy", 1), ("https://studio.test/privacy.pdf", 1)])
def test_the_published_address_is_a_public_page(url, code, tmp_path):
    path = facts(tmp_path, policy_url=url)
    assert run("check", path)[0] == 0
    assert run("check", path, "--published")[0] == code


def test_the_blank_facts_file_never_passes():
    code, report = run("check", SKILL / "assets/privacy.json")
    assert code == 1 and len(report["problems"]) >= 10


def test_nothing_collected_is_an_empty_list_and_children_need_advice(tmp_path):
    assert run("check", facts(tmp_path, collects=[]))[0] == 0
    assert run("check", facts(tmp_path, collects=None))[0] == 1
    assert run("check", facts(tmp_path, for_children="no"))[0] == 1
    assert run("check", facts(tmp_path, for_children=True))[1]["needs_advice"] is True


@pytest.mark.parametrize("changes", [{"collects": ["crash reports"]}, {"signals": ["network"]}])
def test_a_wrong_shape_is_bad_input(changes, tmp_path):
    assert run("check", facts(tmp_path, **changes), "--project", project(tmp_path, {}))[0] == 2


def test_the_scan_says_which_folders_it_did_not_read(tmp_path):
    root = project(tmp_path, {"dist/app.js": "fetch(u)"})
    assert run("scan", root)[1] == {"ok": True, "signals": {}, "skipped": ["dist"]}


def test_a_draft_leaves_blank_only_what_the_person_must_say(tmp_path):
    theirs = {"developer": "<public name>", "contact": "<contact>", "policy_date": "<date>"}
    path = facts(tmp_path, **theirs)
    text = (POLICY.replace("Test Studio", "<public name>").replace("2026-01-02", "<date>")
            .replace("<privacy@example.com>", "<contact>"))
    assert run("check", path, "--policy", policy(tmp_path, text), "--draft")[0] == 0
    assert run("check", path, "--policy", policy(tmp_path, text))[0] == 1
    assert run("check", path, "--policy", policy(tmp_path, text + "<how long>"), "--draft")[0] == 1
    assert run("check", facts(tmp_path, game="<name>"), "--draft")[0] == 1
