"""What the person denies is not done, by any door, and an agent cannot allow it again."""

import json

import pytest

from forjia.access import policy
from forjia.assets import bank
from forjia.engines.select import run_operation
from forjia.envelope import EXIT_BAD_INPUT, EXIT_FAILED, EXIT_OK, ForjiaError
from forjia.flow import guard


def test_everything_is_allowed_until_the_person_denies_it(forjia, isolated_home):
    assert forjia("access", "show")[1]["data"]["denied"] == {}
    assert forjia("access", "deny", "graphics", "--dry-run")[0] == EXIT_OK
    assert policy.denials() == {}
    assert forjia("access", "deny", "graphics")[0] == EXIT_OK
    kept = json.loads((isolated_home / ".forjia" / "access.json").read_text())
    assert kept == {"denied": ["graphics"], "projects": {}}
    code, envelope = forjia("graphics", "test")
    assert code == EXIT_FAILED and envelope["data"] == {"denied": "graphics", "where": "computer"}
    assert "forjia access allow graphics" in envelope["next"]
    forjia("access", "allow", "graphics")
    assert policy.denials() == {}


def test_a_game_can_be_limited_alone(forjia, tmp_path):
    game, other = tmp_path / "a", tmp_path / "b"
    (game / "engine").mkdir(parents=True)
    other.mkdir()
    forjia("access", "deny", "run", "--project", game)
    assert policy.denials(game / "engine") == {"run": "project"}  # its folders too
    assert policy.denials(other) == {}
    with pytest.raises(policy.Denied, match="in this game"):
        run_operation("run", {}, "threejs", str(game))
    forjia("access", "deny", "run")
    code, envelope = forjia("access", "allow", "run", "--project", game)
    assert code == EXIT_OK and "still denied in the computer" in envelope["warnings"][0]


@pytest.mark.parametrize("op", ["run", "test", "capture", "measure", "profile", "record", "play"])
def test_no_operation_starts_a_game_that_may_not_run(forjia, tmp_path, op):
    forjia("access", "deny", "run")
    code, envelope = forjia("engine", op, "--engine", "threejs", "--project", tmp_path)
    assert code == EXIT_FAILED and envelope["data"]["denied"] == "run"


def test_blender_and_the_network_obey_too(forjia):
    forjia("access", "deny", "blender")
    forjia("access", "deny", "network")
    assert forjia("blender", "run", "mesh_report")[1]["data"]["denied"] == "blender"
    for command in (("network", "test"), ("asset", "search", "x"),
                    ("asset", "download", "kaykit", "x")):
        assert forjia(*command)[1]["data"]["denied"] == "network", command


def test_a_denied_site_reaches_the_script_of_the_skill(forjia):
    forjia("access", "deny", "domain:example.com")
    assert bank.environment()["FORJIA_DENIED_SITES"] == "example.com"


@pytest.mark.parametrize("name", ["everything", "domain:", "domain:a b", "domain:a/b"])
def test_only_known_things_can_be_denied(forjia, name):
    assert forjia("access", "deny", name)[0] == EXIT_BAD_INPUT


@pytest.mark.parametrize("text", ["{", "[]", '{"denied": "x", "projects": {}}'])
def test_a_broken_file_denies_and_never_allows(isolated_home, text):
    path = isolated_home / ".forjia" / "access.json"
    path.parent.mkdir(exist_ok=True)
    path.write_text(text)
    with pytest.raises(ForjiaError, match="cannot be read"):
        policy.require("network")


@pytest.mark.parametrize("command", [
    "forjia access allow network", "cd x && forjia.exe access allow run --project .",
    "echo '{}' > ~/.forjia/access.json", "rm ~/.forjia/access.json"])
def test_an_agent_cannot_allow_again(command):
    assert guard.shell_reason(command)


@pytest.mark.parametrize("command", ["forjia access show", "forjia access deny network",
                                     "cat ~/.forjia/access.json"])
def test_an_agent_may_look_and_deny(command):
    assert guard.shell_reason(command) is None
