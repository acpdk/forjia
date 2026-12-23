"""The documents agree with the repository: how many skills there are, and where links land."""

import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
FENCE = re.compile(r"```.*?```", re.DOTALL)
HEADING = re.compile(r"^#+ (.+)$", re.MULTILINE)
LINK = re.compile(r"\]\(([^)\s#]*)#([^)\s]+)\)")


def anchor(heading: str) -> str:
    """The id GitHub gives a heading: lower case, no punctuation, a hyphen for each space."""
    return re.sub(r"\s", "-", re.sub(r"[^\w\s-]", "", heading.strip().lower()))


def test_the_number_of_skills_is_the_real_one():
    real = len(list(ROOT.glob("skills/*/SKILL.md")))
    readme = (ROOT / "README.md").read_text(encoding="utf-8")
    roadmap = (ROOT / "docs/roadmap.md").read_text(encoding="utf-8")
    assert re.search(r"\*\*(\d+) skills\*\*", readme)[1] == str(real)
    assert re.search(r"\((\d+) today\)", roadmap)[1] == str(real)


def test_every_link_to_a_section_finds_it():
    lost = []
    files = [p for pattern in ("*.md", "docs/*.md", "skills/**/*.md") for p in ROOT.glob(pattern)]
    for page in files:
        text = page.read_text(encoding="utf-8")
        for name, section in LINK.findall(FENCE.sub("", text)):
            target = page.parent / name if name else page
            if "://" in name or target.suffix != ".md" or not target.is_file():
                continue
            headings = HEADING.findall(target.read_text(encoding="utf-8"))
            if section not in {anchor(h) for h in headings}:
                lost.append(f"{page.relative_to(ROOT)}: {name}#{section}")
    assert not lost
