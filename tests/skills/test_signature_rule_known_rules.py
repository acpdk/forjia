"""Tests for skills/signature-rule/scripts/known_rules.py, with a small catalogue and no network."""

import csv
import importlib.util
import io
import json
import os
import time
from pathlib import Path

import pytest

SKILLS = Path(__file__).resolve().parents[2] / "skills"
spec = importlib.util.spec_from_file_location(
    "known_rules", SKILLS / "signature-rule/scripts/known_rules.py")
known_rules = importlib.util.module_from_spec(spec)
spec.loader.exec_module(known_rules)


def sheet(rows):
    out = io.StringIO()
    writer = csv.DictWriter(out, rows[0])
    writer.writeheader()
    writer.writerows(rows)
    return out.getvalue().encode()


def site(url):
    name = url.rsplit("/", 1)[1].removesuffix(".csv")
    if name in known_rules.FILES:
        return sheet([
            {"id": f"{name}-lift", "name": f"Lift {name}", "status": "verified", "aliases": "",
             "definition": "Heavy things are raised, \"slowly\",\nby two", "url": f"/{name}/lift"},
            {"id": f"{name}-swap", "name": f"Swap {name}", "status": "unverified",
             "aliases": "trade|exchange", "definition": "Two figures trade positions at once",
             "url": f"/{name}/swap"}])
    kind = next(k for k, v in known_rules.FILES.items() if v == name)
    return sheet([{"owner": f"{kind}-swap", "title": f"Title {n}", "year": "", "note": note}
                  for n, note in enumerate(["nothing", "swapped positions with a foe"])])


def offline(url):
    raise OSError("no network")


@pytest.fixture(autouse=True)
def game(tmp_path, monkeypatch):
    (tmp_path / ".forjia").mkdir()
    monkeypatch.chdir(tmp_path)


def ask(capsys, *args, opener=site):
    code = known_rules.main(["search", *args, "--json"], opener)
    return code, json.loads(capsys.readouterr().out)


def test_a_known_rule_is_found_with_its_games(capsys):
    code, out = ask(capsys, "sing to open doors", "swapping positions with a foe")
    rules = out["data"]["rules"]
    assert code == 0 and len(rules) == len(known_rules.FILES)
    assert all(r["name"].startswith("Swap") and r["status"] == "unverified" for r in rules)
    assert rules[0]["page"].startswith("https://compendium.tallmove.com/")
    assert rules[0]["games"][0]["title"] == "Title 1", "the game that shares most comes first"
    assert "CC BY 4.0" in out["data"]["credit"]


def test_nothing_found_does_not_say_the_rule_is_new(capsys):
    code, out = ask(capsys, "sing to open doors")
    assert code == 0 and out["data"]["rules"] == []
    assert "does not hold every rule" in out["next"]


@pytest.mark.parametrize("opener", [offline, lambda url: b"<html>moved</html>",
                                    lambda url: b"\xff\xfe\x00"])
def test_without_the_catalogue_nothing_was_searched(capsys, opener):
    code, out = ask(capsys, "swapping positions", opener=opener)
    assert code == 1 and out["summary"].startswith("Not searched")
    assert "nothing about whether the rule is new" in out["next"]
    assert not known_rules.CACHE.exists()


def test_the_copy_on_disk_saves_the_download_and_serves_offline(capsys):
    ask(capsys, "swapping positions")
    code, out = ask(capsys, "swapping positions", opener=offline)
    assert code == 0 and out["data"]["rules"] and not out["warnings"]
    old = time.time() - 40 * 86400
    os.utime(known_rules.CACHE, (old, old))
    code, out = ask(capsys, "swapping positions", opener=offline)
    assert code == 0 and "40 days" in out["warnings"][0]
    known_rules.CACHE.write_text('{"entries": [1]}', encoding="utf-8")
    assert ask(capsys, "swapping positions", opener=offline)[0] == 1


def test_outside_a_game_nothing_is_written(capsys, tmp_path):
    (tmp_path / ".forjia").rmdir()
    before = sorted(tmp_path.rglob("*"))
    assert ask(capsys, "swapping positions")[0] == 0
    assert sorted(tmp_path.rglob("*")) == before


def test_a_question_that_says_nothing_is_bad_input(capsys):
    assert ask(capsys, "the player")[0] == 2
    assert ask(capsys, "swapping positions", "--limit", "0")[0] == 2


def test_the_catalogue_comes_after_the_ideas():
    ideas = (SKILLS / "game-soul/references/ideas.md").read_text(encoding="utf-8")
    before, after = ideas.split("6. **Look at the market.**")
    assert "known_rules" not in before and "known_rules.py search" in after
    judge = (SKILLS / "signature-rule/references/the-rule-file.md").read_text(encoding="utf-8")
    assert "known_rules.py search" in judge and "not proven new" in judge
