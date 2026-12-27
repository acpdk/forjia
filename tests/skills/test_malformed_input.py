"""A skill script that reads a file says "bad input" and exits 2 when the file is not UTF-8 (the
`>` of Windows PowerShell 5 writes UTF-16) or holds a value of the wrong type. A traceback exits
1, which means "the game has problems", and a model then repairs a game that has none."""

import re
import subprocess
import sys
from pathlib import Path

import pytest

from forjia.yamlio import load

ROOT = Path(__file__).resolve().parents[2]
SKILLS = ROOT / "skills"
READS = re.compile(r"json\.load|csv\.|read_text|read_bytes|read_json|sibling\(")
GUARD = "TypeError,\n            ValueError) as exc:"
# These answer in their own main().
OWN = {"orchestrate.py", "check_soul.py"}


def ours() -> list[Path]:
    catalog = load(ROOT / "catalog.yaml")["skills"]
    return [p for p in sorted(SKILLS.glob("*/scripts/*.py"))
            if catalog[p.parts[-3]]["source"] == "forjia"]


READERS = [p for p in ours() for text in [p.read_text(encoding="utf-8")]
           if READS.search(text) and "__main__" in text and "sys.exit(main(" in text]


def test_every_script_that_reads_files_answers_bad_input():
    assert len(READERS) > 100
    missing = [f"{p.parts[-3]}/{p.name}" for p in READERS
               if GUARD not in p.read_text(encoding="utf-8") and p.name not in OWN]
    assert not missing, "copy the last lines of another script's __main__ block"


@pytest.mark.parametrize("script", [p for p in READERS if p.name not in OWN],
                         ids=lambda p: f"{p.parts[-3]}/{p.stem}")
def test_no_script_dies_on_a_file_it_cannot_read(script, tmp_path):
    utf16, shape = tmp_path / "utf16.json", tmp_path / "shape.json"
    utf16.write_text('{"levels": []}', encoding="utf-16")
    shape.write_text("[1, null, [[]]]", encoding="utf-8")
    for file in (utf16, shape):
        done = subprocess.run([sys.executable, str(script), str(file)], capture_output=True,
                              text=True, encoding="utf-8", errors="replace", cwd=tmp_path,
                              stdin=subprocess.DEVNULL, timeout=60, check=False)
        assert "Traceback" not in done.stderr, done.stderr
        assert done.returncode in (0, 1, 2)
