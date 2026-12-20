"""Tests for skills/decision-cards/scripts/check_card.py and check_decisions.py."""

import json
import subprocess
import sys
from pathlib import Path

SKILL = Path(__file__).resolve().parents[2] / "skills/decision-cards"
CARD = SKILL / "scripts/check_card.py"
LOG = SKILL / "scripts/check_decisions.py"

GOOD_CARD = """**Decision: Which look should the game have?**

1. Pixel art (recommended): small pixels, like *Celeste*. Cheapest alone.
2. Hand-drawn: painted sprites, like *Hollow Knight*.
3. Other: describe what you want in your own words.

Reply with a number, or write what you want.
"""


def run(script, path, *extra):
    result = subprocess.run([sys.executable, str(script), str(path), *extra],
                            capture_output=True, text=True, encoding="utf-8")
    return result.returncode, result.stdout


def write(tmp_path, name, text):
    path = tmp_path / name
    path.write_text(text, encoding="utf-8")
    return path


def test_template_card_passes(tmp_path):
    template = (SKILL / "assets/card-template.md").read_text(encoding="utf-8")
    block = template.split("```text", 1)[1].split("```", 1)[0]
    assert run(CARD, write(tmp_path, "t.md", block))[0] == 0


def test_good_card_passes(tmp_path):
    assert run(CARD, write(tmp_path, "c.md", GOOD_CARD)) == (0, "card ok\n")


def test_translated_free_option_passes(tmp_path):
    card = GOOD_CARD.replace("Other:", "Otra cosa:")
    assert run(CARD, write(tmp_path, "c.md", card))[0] == 0


def test_missing_free_option_fails(tmp_path):
    card = GOOD_CARD.replace("3. Other: describe what you want in your own words.\n", "")
    code, out = run(CARD, write(tmp_path, "c.md", card))
    assert code == 1 and "free answer" in out


def test_recommended_must_be_first_and_unique(tmp_path):
    second = GOOD_CARD.replace("Pixel art (recommended)", "Pixel art").replace(
        "Hand-drawn:", "Hand-drawn (recommended):")
    assert "listed first" in run(CARD, write(tmp_path, "a.md", second))[1]
    none = GOOD_CARD.replace(" (recommended)", "")
    assert "exactly one" in run(CARD, write(tmp_path, "b.md", none))[1]


def test_too_many_options_fail(tmp_path):
    extra = "".join(f"{n}. Choice {n}: text.\n" for n in range(3, 7))
    card = GOOD_CARD.replace("3. Other:", extra + "7. Other:")
    assert "found 6" in run(CARD, write(tmp_path, "c.md", card))[1]


def test_card_without_question_fails(tmp_path):
    code, out = run(CARD, write(tmp_path, "c.md", GOOD_CARD.replace("**Decision:", "**")))
    assert code == 1 and "Decision" in out


def test_numbered_lists_outside_the_card_are_ignored(tmp_path):
    notes = "Steps:\n1. Read the brief.\n2. Draft.\n\n"
    after = "\nAlso:\n1. Record the answer.\n"
    assert run(CARD, write(tmp_path, "c.md", notes + GOOD_CARD + after))[0] == 0


def test_options_must_be_numbered_in_order(tmp_path):
    card = GOOD_CARD.replace("2. Hand-drawn", "5. Hand-drawn")
    assert "in order" in run(CARD, write(tmp_path, "c.md", card))[1]


def test_card_saved_with_a_bom_passes(tmp_path):
    path = tmp_path / "c.md"
    path.write_text(GOOD_CARD, encoding="utf-8-sig")
    assert run(CARD, path)[0] == 0


def test_empty_card_fails(tmp_path):
    code, out = run(CARD, write(tmp_path, "c.md", ""))
    assert code == 1 and "found 0" in out and "no numbered options" in out


def test_unreadable_card_is_bad_input(tmp_path):
    assert run(CARD, tmp_path / "missing.md")[0] == 2


ENTRY = {"date": "2026-12-17", "skill": "art-2d", "question": "Which look?",
         "choice": "Pixel art", "recommended": "Pixel art", "free_text": False}


def test_good_log_passes(tmp_path):
    path = write(tmp_path, "d.json", json.dumps([ENTRY]))
    assert run(LOG, path) == (0, "1 decision(s) ok\n")


def test_repeat_needs_reopen(tmp_path):
    path = write(tmp_path, "d.json", json.dumps([ENTRY, ENTRY]))
    assert "asked again" in run(LOG, path)[1]
    reopened = dict(ENTRY, reopen=True)
    assert run(LOG, write(tmp_path, "e.json", json.dumps([ENTRY, reopened])))[0] == 0


def test_bad_fields_are_reported(tmp_path):
    bad = dict(ENTRY, date="17/12/2026", choice="", free_text="no")
    code, out = run(LOG, write(tmp_path, "d.json", json.dumps([bad, "x"])), "--json")
    result = json.loads(out)
    assert code == 1 and len(result["problems"]) == 4


def test_log_must_be_list_and_json(tmp_path):
    assert run(LOG, write(tmp_path, "d.json", "{}"))[0] == 1
    assert run(LOG, write(tmp_path, "e.json", "not json"))[0] == 2
    assert run(LOG, write(tmp_path, "f.json", ""))[0] == 2


def test_log_saved_with_a_bom_passes(tmp_path):
    path = tmp_path / "d.json"
    path.write_text(json.dumps([ENTRY]), encoding="utf-8-sig")
    assert run(LOG, path)[0] == 0


def test_one_shot_run_asks_nothing_after_the_kickoff(tmp_path):
    kickoff = dict(ENTRY, date="2026-12-17", kickoff=True)
    auto = dict(ENTRY, date="2026-12-18", question="Which mood?", auto=True, reason="pillar P1")
    asked = dict(ENTRY, date="2026-12-19", question="Which font?")
    good = write(tmp_path, "good.json", json.dumps([kickoff, auto]))
    assert run(LOG, good, "--oneshot-since", "2026-12-17")[0] == 0
    bad = write(tmp_path, "bad.json", json.dumps([kickoff, auto, asked]))
    code, out = run(LOG, bad, "--oneshot-since", "2026-12-17", "--json")
    assert code == 1
    assert "not 'auto', 'kickoff'" in json.loads(out)["problems"][0]
    stop = dict(ENTRY, date="2026-12-19", question="Keep this direction?", phase_stop=True)
    again = dict(stop, date="2026-12-20", reopen=True)  # a stop reopened by extend
    phased = write(tmp_path, "phased.json", json.dumps([kickoff, auto, stop, again]))
    assert run(LOG, phased, "--oneshot-since", "2026-12-17", "--phased")[0] == 0
    assert run(LOG, phased, "--oneshot-since", "2026-12-17")[0] == 1  # one shot never asks
    typed = write(tmp_path, "typed.json", json.dumps([dict(stop, phase_stop="yes")]))
    assert run(LOG, typed)[0] == 1
    same_day = dict(ENTRY, date="2026-12-17", question="Which font?")
    late = write(tmp_path, "late.json", json.dumps([kickoff, same_day]))
    assert run(LOG, late, "--oneshot-since", "2026-12-17")[0] == 1
    repeated = write(tmp_path, "rep.json", json.dumps([auto, dict(auto, date="2026-12-19")]))
    assert run(LOG, repeated, "--oneshot-since", "2026-12-17")[0] == 0
    assert run(LOG, good, "--oneshot-since", "17-12-2026")[0] == 2


def test_kickoff_answer_taken_from_the_opening_message(tmp_path):
    taken = dict(ENTRY, date="2026-12-17", kickoff=True, from_prompt=True)
    good = write(tmp_path, "good.json", json.dumps([taken]))
    assert run(LOG, good, "--oneshot-since", "2026-12-17")[0] == 0
    typed = write(tmp_path, "typed.json", json.dumps([dict(taken, from_prompt="yes")]))
    assert run(LOG, typed)[0] == 1


def test_kickoff_answer_inferred_from_the_opening_message(tmp_path):
    inferred = dict(ENTRY, date="2026-12-17", kickoff=True, inferred=True,
                    reason="'to play on the bus' implies a phone")
    good = write(tmp_path, "good.json", json.dumps([inferred]))
    assert run(LOG, good, "--oneshot-since", "2026-12-17")[0] == 0
    no_reason = {k: v for k, v in inferred.items() if k != "reason"}
    code, out = run(LOG, write(tmp_path, "nr.json", json.dumps([no_reason])), "--json")
    assert code == 1 and "needs a 'reason'" in json.loads(out)["problems"][0]
    late = dict(inferred, kickoff=False)
    code, out = run(LOG, write(tmp_path, "late.json", json.dumps([late])), "--json")
    assert code == 1 and "only for kickoff" in json.loads(out)["problems"][0]


def test_auto_fields_are_typed_and_reasons_warned(tmp_path):
    no_reason = dict(ENTRY, auto=True)
    code, out = run(LOG, write(tmp_path, "d.json", json.dumps([no_reason])), "--json")
    assert code == 0
    assert "without a 'reason'" in json.loads(out)["warnings"][0]
    typed = dict(ENTRY, auto="yes", reason=3)
    code, out = run(LOG, write(tmp_path, "e.json", json.dumps([typed])), "--json")
    assert code == 1 and len(json.loads(out)["problems"]) == 2
