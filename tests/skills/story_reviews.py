"""Shared by the tests of the narrative review: exporting a text, reading it cold, scoring it."""

import json
import re
import subprocess
import sys
from pathlib import Path

SKILL = Path(__file__).resolve().parents[2] / "skills" / "narrative-review"
SCRIPT = SKILL / "scripts" / "narrative_review.py"
LINES = Path(__file__).resolve().parents[1] / "fixtures" / "craft" / "line-table.csv"
DIMENSIONS = ("sense", "language", "voice", "subtext", "exposition", "brevity", "flow", "barks",
              "choices", "ludonarrative", "environment", "systems_text", "tone")


def run(*args):
    result = subprocess.run([sys.executable, str(SCRIPT), "--json", *map(str, args)],
                            capture_output=True, text=True, check=False)
    return result.returncode, json.loads(result.stdout)


def scored(review, score=3, **override):
    data = json.loads(review.read_text(encoding="utf-8"))
    for dim in DIMENSIONS:
        data["scores"][dim] = {"score": override.get(dim, score),
                               "evidence": "scene.first.001", "gap": "one more pass"}
    data["comparison"] = {"judge": "judge", "different": {}}
    review.write_text(json.dumps(data), encoding="utf-8")


def answer(page, reader="reader", **lines):
    """A reader's answer to every number of an exported page; `lines` changes some of them, by
    label with an underscore (`l1_2`)."""
    text = page.read_text(encoding="utf-8").split("```\n", 1)[1]
    labels = re.findall(r"^- `(\w+\.\d+)`", text, re.MULTILINE)
    told = {label: {"says": f"plain words for {label}", "refers_to": "nothing", "follows": True,
                    "correction": "", "aloud": ""} for label in labels}
    for key, change in lines.items():
        told[key.removeprefix("l").replace("_", ".")].update(change)
    return {"reader": reader, "language": "English",
            "scenes": {n: "what goes on" for n in re.findall(r"^## Scene (\d+)", text, re.M)},
            "lines": told}


def exported(tmp_path, *tables, writer="writer", language="en"):
    page = tmp_path / "cold-read.md"
    code, env = run("export", *(tables or [LINES]), "--writer", writer, "--language", language,
                    "--out", page)
    return page, code, env


def recorded(page, given):
    file = page.with_name("answer.json")
    file.write_text(json.dumps(given), encoding="utf-8")
    return run("record", page, "--file", file)


def read_cold(tmp_path, *tables):
    page, code, env = exported(tmp_path, *tables)
    assert code == 0, env
    assert recorded(page, answer(page))[0] == 0
    return page


def written(tmp_path, rows, scenes, header="id,speaker,text,meaning"):
    """A line table and its scenes in a folder of their own."""
    folder = tmp_path / "dialogue"
    folder.mkdir(exist_ok=True)
    (folder / "lines.csv").write_text("\n".join([header, *rows]) + "\n", encoding="utf-8")
    (folder / "scenes.csv").write_text(
        "\n".join(["scene,order,on_screen,known,purpose", *scenes]) + "\n", encoding="utf-8")
    return folder
