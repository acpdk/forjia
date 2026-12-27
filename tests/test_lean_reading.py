"""Reading less without losing anything: `forjia skills read` and `forjia project context`."""

import io
import json
from pathlib import Path

import pytest

from forjia.envelope import emit, ok
from forjia.lean.pages import PAGE_CHARS, size, split
from forjia.skills.reading import CHOOSING, DEPTH, lean

ROOT = Path(__file__).resolve().parents[1]
SKILLS = ROOT / "skills"
PAGES = sorted(SKILLS.glob("*/SKILL.md"))


def every_page(forjia, *command):
    """The whole text of a command that answers in pages, and its last envelope."""
    texts, page = [], 1
    while True:
        code, envelope = forjia(*command, "--page", page)
        assert code == 0, envelope
        assert len(json.dumps(envelope["data"]["content"])) <= PAGE_CHARS + 2
        texts.append(envelope["data"]["content"])
        if not envelope["next"]:
            return "".join(texts), envelope
        page += 1
        assert envelope["next"].endswith(f"--page {page}")
        assert "read the rest" in envelope["summary"]


@pytest.mark.parametrize("scope", [None, "jam", "indie", "aa", "aaa"])
def test_a_skill_loses_only_the_sections_it_names(scope):
    for page in PAGES:
        text = page.read_text(encoding="utf-8")
        short, left = lean(text, scope)
        kept, heading, row_scopes = set(short.splitlines()), "", set()
        for name in left:
            if name.startswith(DEPTH):
                row_scopes = set(name.split(": ")[1].split(", "))
        assert scope != "aaa" or not row_scopes
        fence = False
        for line in text.split("\n---\n", 1)[1].splitlines():
            fence ^= line.lstrip().startswith(("```", "~~~"))
            if line.startswith(("# ", "## ")) and not fence:
                heading = line[3:].strip()
            if line in kept or heading in CHOOSING:
                continue
            cell = line.strip("| ").split("|")[0].strip(" *`").lower()
            assert heading == DEPTH and cell in row_scopes, (page.parent.name, line)


def test_the_rows_of_a_smaller_game_stay():
    text = ("---\nname: a\n---\n# A\n\n## Depth by scope\n\n| Scope | Changes |\n|---|---|\n"
            "| jam | little |\n| indie | as aa, less |\n| aa | more |\n| aaa | most |\n")
    short, left = lean(text, "indie")
    assert "| jam |" in short and "| aa |" in short and "| aaa |" not in short
    assert left == ["frontmatter", "Depth by scope: aaa"]


def test_pages_hold_the_whole_text():
    for text in ("", "short", "# A\n" + "x" * 90_000 + "\n## B\nlast", "ñ\"\n" * 30_000,
                 "\n".join(p.read_text(encoding="utf-8") for p in PAGES[:12])):
        pages = split(text)
        assert "".join(pages) == text and all(size(p) <= PAGE_CHARS for p in pages)


def test_several_files_are_read_in_one_call(forjia, monkeypatch):
    monkeypatch.setenv("FORJIA_SKILLS_DIR", str(SKILLS))
    names = ("game-orchestrator", "gamedev-start/assets/interview.md", "game-soul")
    text, envelope = every_page(forjia, "skills", "read", *names)
    interview = (SKILLS / names[1]).read_text(encoding="utf-8")
    assert interview.rstrip() in text and text.count("<!-- file: ") == 3
    assert envelope["data"]["left_out"]["game-soul"]
    whole, envelope = every_page(forjia, "skills", "read", *names, "--full")
    for name in ("game-orchestrator", "game-soul"):
        assert (SKILLS / name / "SKILL.md").read_text(encoding="utf-8").rstrip() in whole
    assert envelope["data"]["left_out"] == {} and len(whole) > len(text)


@pytest.mark.parametrize("words", [("no-such-skill",), ("game-soul/../../README.md",),
                                   ("game-soul", "--page", "99"), ("game-soul", "--page", "0")])
def test_a_wrong_name_or_page_is_bad_input(forjia, monkeypatch, words):
    monkeypatch.setenv("FORJIA_SKILLS_DIR", str(SKILLS))
    assert forjia("skills", "read", *words)[0] == 2


def test_a_folder_of_many_files_is_one_line_of_the_list(monkeypatch):
    from forjia.skills.listing import read_file

    files = read_file("audio-sfx", path=str(SKILLS)).data["files"]
    folded = [f for f in files if f.endswith(" files)")]
    assert folded and len(files) < 60 and "SKILL.md" in files


# ------------------------------------------------------------------ the game


def entry(n, skill, **more):
    return {"date": "2026-01-01", "skill": skill, "question": f"question {n}?",
            "choice": f"choice {n}", "recommended": f"other {n}", "reason": f"reason {n}", **more}


@pytest.fixture
def game():
    root = Path.cwd()
    (root / ".forjia").mkdir()
    (root / "game.yaml").write_text("game:\n  name: g\n  scope: jam\n", encoding="utf-8")
    log = [entry(0, "gamedev-start", kickoff=True, inferred=True),
           entry(1, "game-soul", auto=True, odd_field="kept"),
           entry(2, "audio-mix", auto=True), entry(3, "audio-mix", phase_stop=True)]
    for name, value in (("decisions", log), ("brief", {"pitch": "canción"}), ("plan", {
            "tasks": [{"id": "pillars", "skills": ["game-soul"]}]})):
        (root / f".forjia/{name}.json").write_text(json.dumps(value), encoding="utf-8")
    return root


def test_the_context_keeps_every_decision(forjia, game):
    text, envelope = every_page(forjia, "project", "context", "--task", "pillars")
    for n in range(4):
        assert f"question {n}? -> choice {n}" in text
    assert "reason 0" in text and "reason 1" in text and "reason 3" in text
    assert "odd_field: kept" in text and "inferred" in text and "canción" in text
    assert "scope: jam" in text
    assert "reason 2" not in text and "1 decisions" in envelope["data"]["left_out"]
    for flag in (("--full",), ("--skill", "audio-mix")):
        assert "reason 2" in every_page(forjia, "project", "context", *flag)[0]


def test_a_long_log_is_read_whole_in_pages(forjia, game):
    log = [entry(n, f"skill-{n % 9}", auto=True) for n in range(1200)]
    (game / ".forjia/decisions.json").write_text(json.dumps(log), encoding="utf-8")
    text, _ = every_page(forjia, "project", "context", "--full")
    assert all(f"question {n}? -> choice {n} " in text and f"Why: reason {n}\n" in text
               for n in range(1200))


def test_the_context_refuses_what_it_cannot_read(forjia, game):
    assert forjia("project", "context", "--task", "nobody")[0] == 2
    (game / ".forjia/decisions.json").write_text("{", encoding="utf-8")
    code, envelope = forjia("project", "context")
    assert code == 2 and "decisions.json" in envelope["summary"]
    (game / ".forjia/decisions.json").unlink()
    (game / ".forjia/brief.json").unlink()
    code, envelope = forjia("project", "context")
    assert code == 0 and len(envelope["data"]["missing"]) == 2


# ------------------------------------------------------------------ the envelope


class Out(io.TextIOWrapper):
    tty = False

    def isatty(self):
        return self.tty


@pytest.mark.parametrize(("encoding", "tty"), [("utf-8", False), ("cp1252", False),
                                               ("utf-8", True)])
def test_a_program_gets_one_line_and_a_person_an_indented_answer(encoding, tty):
    raw = io.BytesIO()
    out = Out(raw, encoding=encoding)
    out.tty = tty
    emit(ok("canción → 日本"), out)
    out.flush()
    said = raw.getvalue().decode(encoding)
    assert json.loads(said)["summary"] == "canción → 日本"
    assert (said.count("\n") > 1) is tty
    assert ("canción" in said) is (encoding == "utf-8")
