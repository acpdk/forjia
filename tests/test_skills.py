from conftest import write_skill
from forjia import yamlio

GOOD_BODY = """## When to use
- x

## Decision points
Ask each as a decision card (`decision-cards`). In a one-shot run, ask none: take the
recommended option.

| Question | Options (recommended first) | Ask when |
|---|---|---|
| Which look? | A / B | *Always* |

## Workflow
1. y

## Review gate
- z

## Gotchas
- w

See [the guide](references/guide.md).
"""


def test_valid_skill_passes(tmp_path, forjia):
    skill = write_skill(tmp_path / "skills", "level-design", body=GOOD_BODY)
    (skill / "references").mkdir()
    (skill / "references" / "guide.md").write_text("# Guide\n", encoding="utf-8")
    code, envelope = forjia("skills", "validate", "--dir", tmp_path / "skills", "--strict")
    assert code == 0, envelope


def test_errors_and_warnings(tmp_path, forjia):
    root = tmp_path / "skills"
    folder = write_skill(root, "wrong-folder", description="Short.", body="[x](references/no.md)")
    text = (folder / "SKILL.md").read_text().replace("name: wrong-folder", "name: Bad_Name")
    (folder / "SKILL.md").write_text(text.replace("---\n#", "license: MIT\n---\n#"))
    refs = folder / "references"
    refs.mkdir()
    (refs / "long.md").write_text("\n".join(["line"] * 120))
    code, envelope = forjia("skills", "validate", "--dir", root)
    problems = "\n".join(envelope["data"]["problems"])
    warnings = "\n".join(envelope["warnings"])
    assert code == 1
    assert "must equal the folder name" in problems
    assert "lowercase" in problems
    assert "only name and description" in problems
    assert "link target does not exist" in problems
    assert "aim for 300–700" in warnings
    assert "Not for" in warnings
    assert "## Workflow" in warnings
    assert "no contents line" in warnings


def test_decision_points_need_a_table_that_names_decision_cards(tmp_path, forjia):
    root = tmp_path / "skills"
    no_rows = GOOD_BODY.replace("| Which look? | A / B | *Always* |\n", "")
    write_skill(root, "no-rows", body=no_rows)
    short_separator = no_rows.replace("|---|---|---|", "|-|-|-|")
    write_skill(root, "short-separator", body=short_separator)
    unnamed = GOOD_BODY.replace("(`decision-cards`)", "")
    write_skill(root, "unnamed", body=unnamed)
    no_one_shot = GOOD_BODY.replace("In a one-shot run, ask none: take the\nrecommended option.\n",
                                    "")
    write_skill(root, "no-one-shot", body=no_one_shot)
    code, envelope = forjia("skills", "validate", "--dir", root, "--strict")
    problems = "\n".join(envelope["data"]["problems"])
    assert code == 1
    assert "no-rows: '## Decision points' needs a table" in problems
    assert "short-separator: '## Decision points' needs a table" in problems
    assert "unnamed: '## Decision points' must say" in problems
    assert "no-one-shot: '## Decision points' must say what happens in a one-shot run" in problems


def test_sources_inside_a_forjia_skill_are_refused(tmp_path, forjia):
    root = tmp_path / "skills"
    write_skill(root, "cited", body=GOOD_BODY.replace("See [the guide](references/guide.md).",
                                                      "## Sources\n- https://example.org"))
    code, envelope = forjia("skills", "validate", "--dir", root, "--strict")
    assert code == 1
    assert "move '## Sources' to references/skill-sources.md" in "\n".join(
        envelope["data"]["problems"])


def test_catalog_preserves_fields_and_adds_new(tmp_path, forjia):
    root = tmp_path / "skills"
    write_skill(root, "alpha")
    write_skill(root, "beta")
    catalog = tmp_path / "catalog.yaml"
    catalog.write_text("skills:\n  alpha:\n    layer: craft\n    source: original\n"
                       "    review: done\n  gone:\n    layer: core\n", encoding="utf-8")
    code, envelope = forjia("skills", "catalog", "--dir", root)
    assert code == 0
    data = yamlio.load(catalog)["skills"]
    assert data["alpha"] == {"layer": "craft", "source": "original", "review": "done"}
    assert data["beta"] == {"layer": "unknown"}
    assert "gone" not in data
    assert envelope["data"]["added"] == ["beta"]


def test_list_and_read_are_confined(tmp_path, forjia, monkeypatch):
    root = tmp_path / "skills"
    write_skill(root, "alpha")
    monkeypatch.setenv("FORJIA_SKILLS_DIR", str(root))
    code, envelope = forjia("skills", "list")
    assert code == 0
    assert [s["name"] for s in envelope["data"]["skills"]] == ["alpha"]
    from forjia.envelope import BadInput
    from forjia.skills.listing import read_file

    assert "name: alpha" in read_file("alpha").data["content"]
    try:
        read_file("alpha", "../../etc/passwd")
    except BadInput:
        pass
    else:
        raise AssertionError("path escape was not refused")
