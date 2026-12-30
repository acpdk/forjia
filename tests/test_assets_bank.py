"""`forjia asset search|download|licences` and `forjia network test`. The script of the skill has
its own tests; here it is asked for what needs no network."""

import csv
import json
from email.message import Message
from pathlib import Path
from urllib.error import HTTPError, URLError

import pytest

from forjia.assets import bank
from forjia.envelope import EXIT_BAD_INPUT, EXIT_FAILED, EXIT_OK
from forjia.proc import ProcResult

FIELDS = ("id", "name", "type", "owner_tool", "state", "milestone", "budget", "source", "licence",
          "author", "url", "ai_tool", "references", "notes")


@pytest.fixture
def game(tmp_path, monkeypatch):
    root = tmp_path / "game"
    (root / "docs").mkdir(parents=True)
    (root / "game.yaml").write_text("name: x\n")
    monkeypatch.chdir(root)
    return root


@pytest.fixture
def script(monkeypatch):
    asked = []

    def run(args, **more):
        asked.append((args, more))
        said = {"ok": True, "summary": "done", "data": {}, "warnings": [], "next": None}
        return ProcResult(args, 0, json.dumps(said), "")
    monkeypatch.setattr(bank, "run", run)
    return asked


def test_a_search_of_the_index_of_the_skill_needs_no_network(forjia):
    code, envelope = forjia("asset", "search", "armchair", "--source", "kaykit", "--limit", "2")
    hits = envelope["data"]["results"]
    assert code == EXIT_OK and hits[0]["id"] == "furniture-bits/armchair"
    assert (hits[0]["licence"], hits[0]["credit"]) == ("CC0-1.0", False)
    assert envelope["next"] == "forjia asset download SOURCE ID"


def test_a_query_is_never_read_as_an_option(forjia, script):
    forjia("asset", "search", "--source", "kaykit", "--", "--out=/x")
    args = script[0][0]
    assert args[args.index("--"):] == ["--", "kaykit", "--out=/x"]


def test_a_download_stays_inside_the_game(forjia, game, script):
    assert forjia("asset", "download", "kaykit", "a/b", "--out", "../x")[0] == EXIT_BAD_INPUT
    assert not script
    assert forjia("asset", "download", "kaykit", "a/b", "--res", "1k")[0] == EXIT_OK
    args, more = script[0]
    assert f"--out={Path('art-source/free')}" in args and "--ledger=docs/assets.csv" in args
    assert "--res=1k" in args and more["cwd"] == game  # so the list holds no path of a person


def test_without_a_game_there_is_nowhere_to_download(forjia, script):
    code, envelope = forjia("asset", "download", "kaykit", "a/b")
    assert code == EXIT_BAD_INPUT and "game.yaml" in envelope["summary"] and not script


def test_the_token_goes_in_the_environment_and_never_in_the_command(forjia, script, monkeypatch):
    monkeypatch.setenv("SKETCHFAB_API_TOKEN", "t" * 32)
    forjia("asset", "search", "x", "--type", "models")
    args, more = script[0]
    assert more["env"]["SKETCHFAB_API_TOKEN"] == "t" * 32
    assert "t" * 32 not in " ".join(args)


def write_list(game, *rows):
    with (game / "docs" / "assets.csv").open("w", newline="") as handle:
        writer = csv.DictWriter(handle, FIELDS)
        writer.writeheader()
        writer.writerows({"type": "mesh", "owner_tool": "free-assets", "state": "blockout",
                          "milestone": "prototype", "source": "external", "url": "https://x.org",
                          **row} for row in rows)


def test_the_licences_say_who_to_name_and_what_cannot_be_sold(forjia, game):
    write_list(game, {"id": "A", "name": "a", "licence": "CC0-1.0", "author": "Ann"},
               {"id": "B", "name": "b", "licence": "CC-BY-4.0", "author": "Bo"})
    code, envelope = forjia("asset", "licences")
    assert code == EXIT_OK and [row["id"] for row in envelope["data"]["credit"]] == ["B"]
    assert "THIRD_PARTY_NOTICES.md" in envelope["warnings"][0]
    (game / "THIRD_PARTY_NOTICES.md").write_text("nothing")
    code, envelope = forjia("asset", "licences")
    assert code == EXIT_FAILED and "Bo" in envelope["data"]["problems"][0]
    write_list(game, {"id": "C", "name": "c", "licence": "CC-BY-NC-4.0", "author": "Cy"})
    (game / "THIRD_PARTY_NOTICES.md").write_text("Cy")
    assert forjia("asset", "licences")[0] == EXIT_FAILED
    assert forjia("asset", "licences", "--non-commercial")[0] == EXIT_OK


def test_the_network_test_says_why_a_site_does_not_answer(forjia, monkeypatch):
    forjia("access", "deny", "domain:sketchfab.com")
    failures = {"polyhaven": URLError("Tunnel connection failed: 403 Forbidden"),
                "freesound": URLError("[Errno -2] Name or service not known"),
                "ambientcg": HTTPError("https://x", 503, "busy", Message(), None)}

    class Opener:
        def open(self, request, timeout):
            for name, failure in failures.items():
                if name in request.full_url:
                    raise failure
            raise HTTPError(request.full_url, 404, "no page", Message(), None)
    monkeypatch.setattr(bank, "build_opener", Opener)
    monkeypatch.setattr(bank, "getproxies", lambda: {"https": "http://proxy"})
    code, envelope = forjia("network", "test")
    sites = envelope["data"]["sites"]
    assert code == EXIT_OK and [n for n, it in sites.items() if it["reachable"]] == ["github"]
    assert "the person denied it" in sites["sketchfab"]["cause"]
    assert "the proxy refused" in sites["polyhaven"]["cause"]
    assert "MCP server" in sites["freesound"]["fix"]
    failures["github"] = URLError("refused")
    assert forjia("network", "test")[0] == EXIT_FAILED
