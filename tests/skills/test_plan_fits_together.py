"""The plan, the skills, the flow and the command line as one set: what one part asks for, another
part makes, in time, with commands and files that exist."""

import argparse
import json
import re

import pytest
from plan_runs import ROOT, SKILL_NAMES, brief_of, by_part, init

from forjia import cli
from forjia.flow import guard

SKILLS = ROOT / "skills"
import engine_skills  # noqa: E402
import plan_brief  # noqa: E402
import plan_build  # noqa: E402
import plan_check  # noqa: E402
import plan_files  # noqa: E402
import plan_rounds  # noqa: E402
import plan_steps  # noqa: E402
import task_accept  # noqa: E402

TEMPLATE = json.loads(plan_files.TEMPLATE.read_text(encoding="utf-8"))
TABLE = engine_skills.table()
ENGINES = [e for e in plan_brief.ENGINES if e != "other"]
EVALS = sorted((ROOT / "evals/one-shot").glob("*.json"))
LEDGERS = ("docs/assets.csv", "docs/licences/", "art-source/free/", "docs/debt.md",
           "docs/style-references")  # any worker appends, or the person fills it
# Files of these repositories that skills name, not files of the game.
FORJIA_DOCS = ("docs/MODELS.md", "docs/TOOLKIT.md", "docs/ENGINE-CONTRACT.md",
               "docs/ARCHITECTURE.md", "docs/guarantees.md", "docs/guides/")
# Skills no plan loads, and why. A new skill either reaches a plan or gets a reason here.
OUTSIDE_THE_PLAN = {
    "entry points and guided work": {
        "gamedev-start", "gamedev-router", "game-orchestrator", "prototype-fast", "game-docs",
        "game-jam", "create-game-assets", "decision-cards"},
    "techniques a person or a loaded skill asks for by name": {
        "ai-behavior-trees-utility-ai", "bob-modeling", "compute-shaders", "data-driven-design",
        "ecs-architecture", "godot-csharp", "local-ai-runtime", "modding-support",
        "performance-optimization", "raymarching-sdf"},
    "judges what the person asks before there is a plan": {"viability-check"},
    "read by the judge its order names, never by the writer it judges": {"narrative-review"},
    "needs the person's own account and money, given before the run": {"account-services"},
    "stores that need an agreement first": {"epic-publish", "gog-publish"},
}


def briefs():
    """Every eval brief on every engine, and one rich brief per dims, look and deliverable."""
    for path in EVALS:
        for engine in ENGINES:
            yield {**json.loads(path.read_text(encoding="utf-8")), "engine": engine}


def rich(**change):
    base = brief_of()
    content = {**base["content"], "combat": True, "enemies": True, "economy": True,
               "multiplayer": "online", "voice": True, "languages": ["en", "es"],
               "narrative": True, "cinematics": "full", "publish": True}
    return {**base, "scope": "aaa", "content": content,
            "technology": sorted(TECHNOLOGY), **change}


TECHNOLOGY = json.loads((SKILLS / "game-orchestrator/assets/technology.json")
                        .read_text(encoding="utf-8"))["technologies"]
GENRES = json.loads((SKILLS / "game-completion/assets/genre-pieces.json")
                    .read_text(encoding="utf-8"))["genres"]


def tasks_of(brief):
    return {t["id"]: t for t in plan_build.build_plan(brief, TEMPLATE)["tasks"]}


def loaded(brief):
    return {skill for task in tasks_of(brief).values() for skill in task["skills"]}


def before(tasks, tid):
    """Every task that finishes before `tid` starts."""
    found, queue = set(), list(tasks[tid]["depends"])
    while queue:
        name = queue.pop()
        if name not in found:
            found.add(name)
            queue += tasks[name]["depends"]
    return found


def covers(owned, path):
    return path == owned or path.startswith(owned.rstrip("/") + "/")


# ------------------------------------------------------------------ the design unlocks the code


DESIGN_FILES = {"docs/completion.json": plan_brief.DELIVERABLES,
                "docs/core-loop.json": ("full-game", "demo", "prototype"),
                "docs/platform.json": plan_brief.DELIVERABLES,
                "docs/style-bible.md": plan_build.WHOLE,
                "docs/signature-rule.json": (*plan_build.WHOLE, "prototype"),
                "docs/mechanics.json": plan_build.WHOLE,
                "docs/menu-flow.json": plan_build.WHOLE,
                "docs/audio-map.json": plan_build.WHOLE}


def test_the_list_above_is_the_flow_design_stage():
    source = (ROOT / "src/forjia/flow/checks.py").read_text(encoding="utf-8")
    body = source[source.index("def check_design"):source.index("def check_fun")]
    names = set(re.findall(r'"(docs/[\w-]+\.\w+)"', body))
    assert names | {"docs/completion.json", "docs/core-loop.json"} == set(DESIGN_FILES)


@pytest.mark.parametrize("deliverable", plan_brief.DELIVERABLES)
def test_every_design_file_is_made_before_the_first_code(deliverable):
    for brief in briefs():
        tasks = tasks_of({**brief, "deliverable": deliverable})
        coders = [t["id"] for t in tasks.values()
                  if t["phase"] not in ("setup", "design") and t["role"] in ("programmer", "ui")]
        assert coders
        for path, owed_by in DESIGN_FILES.items():
            if deliverable not in owed_by:
                continue
            makers = {t["id"] for t in tasks.values() if t["phase"] == "design"
                      and any(covers(p, path) for p in t["owns"])}
            assert makers, f"no design task makes {path} ({brief['game']}, {brief['engine']})"
            for coder in coders:
                assert makers & before(tasks, coder), f"{coder} may start before {path} exists"


def test_what_setup_and_design_write_is_never_refused_as_game_code():
    for brief in briefs():
        settings = [engine_skills.named(p, brief)
                    for p in TABLE["settings"].get(brief["engine"], [])]
        for task in tasks_of(brief).values():
            if task["phase"] not in ("setup", "design"):
                continue
            for path in set(task["owns"]) - set(settings):
                assert not guard.is_game_code(path + ("x.py" if path.endswith("/") else "")), \
                    f"{task['id']} owns {path}, refused before the design passes"


def test_an_older_trial_grows_without_reopening_its_design():
    brief = rich(reach="one-level", scope="indie")
    plan = plan_build.build_plan(brief, TEMPLATE)
    plan["tasks"] = [t for t in plan["tasks"] if t["id"] != "menu-flow"]  # an older template
    for task in plan["tasks"]:
        task["depends"] = [d for d in task["depends"] if d != "menu-flow"]
        task["status"] = "done"
    plan_rounds.extend_plan(plan, brief, TEMPLATE)
    design = [t for t in plan["tasks"] if t["phase"] in ("setup", "design")]
    assert design and all(t["status"] == "done" for t in design)


# ------------------------------------------------------------------ every file has an owner


def test_every_project_file_a_skill_names_has_an_owner():
    owned = {re.sub(r"\{n\}", "X", p if isinstance(p, str) else p["text"])
             for t in TEMPLATE["tasks"] for p in t["owns"]}
    lost = []
    for task in TEMPLATE["tasks"]:
        for skill in task["skills"] if task["owns"] else []:  # no `owns`: it may write anything
            if skill.startswith("{"):
                continue
            text = (SKILLS / skill / "SKILL.md").read_text(encoding="utf-8")
            for path in set(re.findall(r"`((?:docs|art-source)/[^`\s]+)`", text)):
                if path.startswith(FORJIA_DOCS + LEDGERS) or path.endswith(("/routes/", "levels/")):
                    continue
                plain = re.sub(r"<[^>]*>|\*", "X", path)
                parent = plain.rsplit("/", 1)[0]
                if not any(covers(p, plain) or p.startswith(parent + "/X") for p in owned):
                    lost.append(f"{skill}: {path}")
    known = {"model-sourcing", "texture-painting"}  # art-source/<asset>/: the task's own folder
    lost = sorted({x for x in lost if not ("art-source/" in x and x.split(":")[0] in known)})
    assert not lost, lost


def test_code_and_settings_live_where_each_engine_keeps_them():
    brief = {**brief_of(), "game": "lantern-keeper"}
    owned = {e: tasks_of({**brief, "engine": e})["core-loop"]["owns"] for e in ENGINES}
    assert "Source/LanternKeeper/core/" in owned["unreal"]
    assert "LanternKeeper.uproject" in owned["unreal"]
    assert {"Gem/Code/core/", "Assets/core/"} <= set(owned["o3de"])
    assert "Code/core/" in owned["cryengine"]
    assert "project.godot" in owned["godot"] and "core/" in owned["godot"]
    assert "Assets/_Game/core/" in owned["unity"] and "src/core/" in owned["threejs"]
    assert {"src/scripts/core.rs", "src/scripts/core/", "Cargo.toml", "scenes/test.json",
            "scenes/main.json", "src/controls.rs"} <= set(owned["forjia"])
    wiring = {"src/main.js", "src/input-map.json", "src/scenes/main.json", "src/scripts/"}
    web = {tid: set(t["owns"]) for tid, t in tasks_of({**brief, "engine": "threejs"}).items()}
    assert wiring <= web["core-loop"] and wiring <= web["integration"]
    assert not wiring & web["setup-project"]  # game code waits for the design
    for paths in owned.values():
        assert not [p for p in paths if "{" in p or "<" in p]
    art = tasks_of({**brief, "engine": "unreal"})["characters"]["owns"]
    assert not [p for p in art if p.startswith("Source/")]


def test_the_parts_of_a_forjia_engine_game_are_where_the_engine_opens_them():
    brief = rich(engine="forjia", deliverable="full-game", dims="3d")
    tasks = tasks_of(brief)
    owned = {path for task in tasks.values() for path in task["owns"]}
    assert "scenes/level-01.json" in owned and "sounds/sfx/" in owned
    assert {"src/scripts/ui_hud.rs", "src/scripts/ui_hud/"} <= owned
    assert not [p for p in owned if "{" in p or "<" in p or p.startswith("scenes/audio/")]


def test_a_plan_does_not_promise_what_forjia_engine_cannot_deliver():
    brief = {**brief_of("jam-3d-web"), "engine": "forjia"}
    assert any("cannot deliver switch" in p for p in
               plan_brief.brief_problems({**brief, "targets": ["web", "switch"]}))
    assert not plan_brief.brief_problems({**brief, "targets": ["web", "windows", "linux"]})


# ------------------------------------------------------------------ every skill is reached


def test_every_skill_reaches_a_plan_or_has_a_reason():
    reached = set()
    for engine in ENGINES:
        for dims in ("2d", "2.5d", "3d"):
            for look in ("pixel-art", *TABLE["looks"]):
                reached |= loaded(rich(engine=engine, dims=dims, style_family=look))
    for deliverable in plan_brief.DELIVERABLES:
        reached |= loaded(rich(deliverable=deliverable, targets=sorted(TABLE["stores"]),
                               polish="now"))
    for genre in GENRES:
        reached |= loaded(rich(genre=genre))
    reasons = [s for group in OUTSIDE_THE_PLAN.values() for s in group]
    assert not reached - SKILL_NAMES, "the plan names skills that do not exist"
    assert not SKILL_NAMES - reached - set(reasons), "no plan loads these skills"
    assert not set(reasons) & reached, "these skills reach a plan: drop their reason"
    assert not set(reasons) - SKILL_NAMES


def test_no_placeholder_is_left_in_a_task():
    for brief in briefs():
        for task in tasks_of(brief).values():
            assert not [s for s in task["skills"] + task["owns"] if "{" in s], task["id"]


@pytest.mark.parametrize(("targets", "expected"), [
    (["windows"], {"steam-publish", "itch-publish"}), (["ios"], {"apple-publish"}),
    (["android"], {"google-play-publish"}), (["xbox"], {"console-publish"}),
    (["web"], {"itch-publish"})])
def test_the_store_page_uses_the_stores_of_its_targets(targets, expected):
    skills = tasks_of(rich(targets=targets))["store-page"]["skills"]
    assert {s for s in skills if s.endswith("-publish")} == expected


# ------------------------------------------------------------------ every command exists


def documents():
    yield from sorted(SKILLS.glob("*/SKILL.md"))
    yield from sorted(SKILLS.glob("*/references/*.md"))
    yield ROOT / "docs/USAGE.md"
    yield plan_files.TEMPLATE


def quoted(path):
    """The commands a document quotes: code spans and code blocks, or a template's checks."""
    text = re.sub(r"\\\n\s*", " ", path.read_text(encoding="utf-8"))
    if path.suffix == ".json":
        return re.findall(r"(?<!the )\bforjia [a-z][^\",;:]*", text)
    blocks = "\n".join(re.findall(r"```\w*\n(.*?)```", text, re.S))
    spans = re.findall(r"`([^`]+)`", re.sub(r"```.*?```", "", text, flags=re.S))
    return [" ".join(m[1].split()) for line in [*spans, *blocks.splitlines()]
            if (m := re.match(r"\s*(?:uv run )?(forjia\s.*)", line, re.S))]


def children(parser):
    return next((a.choices for a in parser._actions
                 if isinstance(a, argparse._SubParsersAction)), None)


def test_every_forjia_command_in_the_docs_exists():
    root = cli.build_parser()
    wrong = []
    for path in documents():
        for command in quoted(path):
            parser = root
            if "SKILL/SCRIPT.py" in command:
                continue
            if script := re.match(r"forjia run ([\w-]+)/(\w+\.py)", command):
                if not (SKILLS / script[1] / "scripts" / script[2]).is_file():
                    wrong.append(f"{path.relative_to(ROOT)}: {command[:80]}")
                continue
            for word in command.split(" -- ")[0].split()[1:]:
                word = word.strip(".,()[]")
                choices = children(parser)
                if word.startswith("--"):
                    flags = {o for p in (root, parser) for a in p._actions
                             for o in a.option_strings}
                    if word.split("=")[0] not in flags and word != "--":
                        wrong.append(f"{path.relative_to(ROOT)}: {word} in {command[:80]}")
                elif choices and re.fullmatch(r"[a-z][a-z-]*", word):
                    if word not in choices:
                        wrong.append(f"{path.relative_to(ROOT)}: {word} in {command[:80]}")
                        break
                    parser = choices[word]
                elif choices:
                    break
    assert not wrong, wrong


def test_every_script_a_skill_names_exists():
    wrong = []
    for path in [p for p in documents() if p.suffix == ".md" and SKILLS in p.parents]:
        text = path.read_text(encoding="utf-8")
        own = path.relative_to(SKILLS).parts[0]
        for m in re.finditer(r"([\w<>./-]*?)\bscripts/(\w+\.py)", text):
            named = m[1].rstrip("/").rsplit("/", 1)[-1]
            near = re.findall(r"`([a-z0-9-]+)`", text[max(0, m.start() - 160):m.start()])
            owners = [named] if named in SKILL_NAMES else [own, *near]
            if not any((SKILLS / s / "scripts" / m[2]).is_file() for s in owners) \
                    and not (ROOT / "scripts" / m[2]).is_file():
                wrong.append(f"{path.relative_to(ROOT)}: {m[0]}")
    assert not wrong, wrong


def test_a_task_waits_for_the_plans_its_checks_read_and_names_only_its_own_engine(tmp_path):
    brief = brief_of("jam-3d-web")
    computer = {**brief, "targets": ["windows"]}  # no engine leaves this one out
    for engine in ENGINES:
        tasks = by_part(init(tmp_path / engine, {**computer, "engine": engine})[1])
        assert "platform-plan" in tasks["art-direction"]["depends"]
        harness = " ".join(tasks["playtest-harness"]["accept"])
        assert ("bridge files" in harness) is (engine in ("unity", "unreal")), engine
        # The first run of the plan's own check, not a line a reader has to believe.
        checks = [c for a in tasks["mechanics"]["accept"] for c in
                  task_accept.commands(a)]
        assert any("check_mechanics.py" in c[0] and "--platform" in c for c in checks)


def test_the_judges_of_a_design_ask_for_nothing_that_cannot_exist():
    roles = (SKILLS / "game-orchestrator/references/roles.md").read_text(encoding="utf-8")
    reviewer = roles.split("## reviewer")[1].split("## guardian")[0]
    played = re.search(r"For the ([^.]*?) tasks, you are the fresh fun reviewer", reviewer)[1]
    assert "mechanics" not in played
    reviewer = " ".join(reviewer.split())
    cases = reviewer.index("re-run `qa_cases.py check`")
    assert "Once `docs/qa/coverage.md` exists" in reviewer[cases - 250:cases]
    assert "`menu-flow` and the others) on paper" in reviewer
    guardian = " ".join(roles.split("## guardian")[1].split())
    assert guardian.index("blind.md") < guardian.index("read the worker's report")
    assert "first round blind: when that folder has no `blind.md` yet" in guardian


def test_a_visual_review_waits_for_a_judge_who_is_not_the_author():
    """A verdict line without its file, or one the plan cannot run, would ask the worker for it."""
    seen = 0
    for deliverable in ("full-game", "tech-demo"):
        for task in tasks_of(rich(deliverable=deliverable)).values():
            for line in task["accept"]:
                if "visual-verdict" in line and task["id"] != "final-review":
                    seen += 1
                    found = task_accept.commands(line)
                    assert found and task_accept.is_judged(found[0]), line
    assert seen >= 6


def test_the_routes_that_prove_the_whole_game_have_an_owner():
    """check_completion.py play needs a run of the route with level `game`."""
    tasks = tasks_of(rich())
    owner = [t for t in tasks.values() if any(covers(p, "docs/levels/routes/game.json")
                                              for p in t["owns"])]
    assert [t["id"] for t in owner] == ["integration"]
    assert "docs/levels/routes/game.json" in " ".join(owner[0]["accept"])


# ------------------------------------------------------------------ the milestones and the phases


def test_a_milestone_closes_after_the_task_that_proves_it():
    """Alpha is a game playable from start to end, and only `integration` plays it so."""
    plan = plan_build.build_plan(brief_of(), TEMPLATE)
    closes = {milestone: phase for phase, milestone in plan_steps.PHASE_MILESTONE.items()}
    text = " ".join((SKILLS / "scope-and-milestones/references/milestones.md")
                    .read_text(encoding="utf-8").split())
    for milestone, phase in closes.items():
        assert f"{milestone.replace('-', ' ')} after `{phase}`" in text
    order = plan_check.PHASES
    ends = order.index(closes["alpha"])
    for task in plan["tasks"]:
        task["status"] = "done" if order.index(task["phase"]) <= ends else "todo"
    assert plan_steps.summary(plan)["milestone_reached"] == "alpha"
    next(t for t in plan["tasks"] if t["id"] == "integration")["status"] = "todo"
    assert plan_steps.summary(plan)["milestone_reached"] == "vertical-slice"


# ------------------------------------------------------------------ the first round of each file


@pytest.mark.parametrize("scope", plan_brief.SCOPES)
def test_an_asset_list_with_no_asset_yet_passes_its_planning_task(tmp_path, scope):
    header = (SKILLS / "asset-production-plan/assets/assets.csv").read_text(
        encoding="utf-8").splitlines()[0]
    row = {"id": "A-001", "name": "SM_Thing", "type": "mesh", "owner_tool": "blender",
           "state": "brief", "milestone": "alpha", "source": "original"}
    (tmp_path / "docs").mkdir()
    (tmp_path / "docs/assets.csv").write_text(
        header + "\n" + ",".join(row.get(c, "") for c in header.split(",")) + "\n",
        encoding="utf-8")
    task = by_part(init(tmp_path / ".forjia", {**brief_of(), "scope": scope})[1])["production-plan"]
    task["accept"] = [a for a in task["accept"] if "docs/assets.csv" in a]
    assert any(task_accept.commands(a) for a in task["accept"])
    assert task_accept.accept_problems(task, tmp_path, judged=True) == ([], [])


def test_the_core_loop_owns_an_aim_file_only_when_something_aims():
    for technology, owns in ((["aiming-and-paths"], True), ([], False)):
        task = tasks_of(rich(genre="puzzle", technology=technology))["core-loop"]
        assert ("docs/aim.json" in task["owns"]) is owns
        assert any("one row per such shot" in a for a in task["accept"]) is owns


def test_the_input_map_needs_proof_that_the_running_game_reads_it():
    task = tasks_of(brief_of("indie-2d-mobile"))["core-loop"]
    line = next(n for n, a in enumerate(task["accept"], 1)
                if "the running game reads those bindings" in a)
    assert "touch:<target id>" in task["accept"][line - 1]
    assert line in task_accept.manual(task)  # the worker owes an artifact for it


def test_no_skill_of_the_production_plan_asks_for_less_than_the_brief():
    """The plan orders the asset list in every scope, and what the brief asks for is never cut."""
    assets = (SKILLS / "asset-production-plan/SKILL.md").read_text(encoding="utf-8")
    jam = re.search(r"^\| jam \|(.*)$", assets, re.M)[1]
    assert "the same list" in jam and "No list" not in jam
    scope = (SKILLS / "scope-and-milestones/SKILL.md").read_text(encoding="utf-8")
    first = re.search(r"^\| Which features must be in the first[^|]*\|([^/]*)", scope, re.M)[1]
    assert "what you asked for" in first and "(recommended" in first


def test_a_phone_game_is_built_with_its_privacy_policy_in_it():
    def asked(targets):
        return any("check_privacy.py" in line
                   for line in tasks_of(rich(targets=targets))["release-build"]["accept"])
    assert asked(["android"]) and asked(["ios"]) and not asked(["windows"])


@pytest.mark.parametrize("path", EVALS, ids=lambda p: p.stem)
def test_every_plan_with_a_core_loop_measures_how_fast_it_answers(path):
    # Speed of answer was advice in one skill: a run could deliver a heavy game and pass.
    tasks = tasks_of(json.loads(path.read_text(encoding="utf-8")))
    asked = [t for t in tasks.values() if any("one response step per action" in line
                                              for line in t["accept"])]
    assert len(asked) == 1  # once, in the task that builds the controls, and never a task more
    assert "docs/levels/routes/response.json" in asked[0]["owns"]
