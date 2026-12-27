"""What a task makes its worker read: every word of a loaded SKILL.md is paid on every task."""

import json
import re
import statistics

import plan_build
import plan_files
import pytest
from test_game_orchestrator import ROOT
from test_plan_fits_together import EVALS, TEMPLATE, tasks_of

SKILLS = ROOT / "skills"
# Words of SKILL.md. Raise a limit only with the reason in the commit message.
MAX_TASK = 27100
MAX_MEDIAN = 9050
OWNERS = {"game-soul": ("references/bible-and-review.md", ("soul-bible", "soul-review")),
          "platform-profile": ("references/plan-and-review.md",
                               ("platform-plan", "platform-review"))}


def words(skill):
    return len((SKILLS / skill / "SKILL.md").read_text(encoding="utf-8").split())


@pytest.mark.parametrize("path", EVALS, ids=lambda p: p.stem)
def test_no_task_loads_more_than_its_budget(path):
    brief = json.loads(path.read_text(encoding="utf-8"))
    load = {tid: sum(map(words, task["skills"])) for tid, task in tasks_of(brief).items()}
    assert {tid: n for tid, n in load.items() if n > MAX_TASK} == {}
    whole = sum(load.values())
    apart = sum(sum(map(words, t["skills"])) for t in plan_build.build_plan(
        brief, TEMPLATE, joined=False)["tasks"])
    joined = any(t.get("parts") for t in tasks_of(brief).values())
    # a joined task reads more at once so that the run reads less: a shared skill is read once
    assert whole < apart if joined else statistics.median(load.values()) <= MAX_MEDIAN


@pytest.mark.parametrize("skill", OWNERS)
def test_the_tasks_that_own_a_plan_are_sent_to_its_full_workflow(skill):
    reference, owners = OWNERS[skill]
    page = (SKILLS / skill / "SKILL.md").read_text(encoding="utf-8")
    row = next(line for line in page.splitlines()
               if line.startswith("|") and f"({reference})" in line)
    titles = {t["id"]: t["title"] for t in json.loads(
        plan_files.TEMPLATE.read_text(encoding="utf-8"))["tasks"]}
    for task in owners:
        assert f"`{task}`" in row
        assert reference.split("/")[1].removesuffix(".md") in titles[task]
    assert re.search(r"^## Workflow$", (SKILLS / skill / reference).read_text(encoding="utf-8"),
                     re.M)
