"""Tests for the repository's own CI scripts in scripts/."""

from __future__ import annotations

import importlib.util
import sys
from pathlib import Path

from conftest import write_skill

SCRIPTS = Path(__file__).resolve().parents[1] / "scripts"


def load(name: str):
    spec = importlib.util.spec_from_file_location(name, SCRIPTS / f"{name}.py")
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module
    spec.loader.exec_module(module)
    return module


def write_docs(root: Path, guarantees: str, debt: str = "| D1 | x | y | low | 0.2 |\n") -> None:
    (root / "docs").mkdir(parents=True, exist_ok=True)
    (root / "docs" / "guarantees.md").write_text(guarantees, encoding="utf-8")
    (root / "docs" / "debt.md").write_text(debt, encoding="utf-8")


def test_guarantees_pass_with_existing_tests(tmp_path):
    check = load("check_guarantees")
    (tmp_path / "tests").mkdir()
    (tmp_path / "tests" / "test_a.py").write_text("def test_one():\n    pass\n")
    write_docs(tmp_path, "## G1. A\n\n- Test: tests/test_a.py::test_one\n"
                         "- Not tested: part (D1)\n")
    assert check.problems(tmp_path) == []


def test_guarantees_fail_on_missing_proof(tmp_path):
    check = load("check_guarantees")
    (tmp_path / "tests").mkdir()
    (tmp_path / "tests" / "test_a.py").write_text("def test_one():\n    pass\n")
    write_docs(tmp_path, "## G1. A\n\n- Not tested: x (D1)\n\n"
                         "## G2. B\n\n- Test: tests/test_a.py::test_two\n\n"
                         "## G3. C\n\n- Test: tests/test_a.py::test_one\n- Planned: y (D9)\n")
    found = "\n".join(check.problems(tmp_path))
    assert "G1: no '- Test:' line" in found
    assert "has no test named test_two" in found
    assert "D9 is not in docs/debt.md" in found


def test_size_cap_and_ratchet(tmp_path, monkeypatch):
    check = load("check_size")
    monkeypatch.setattr(check, "ROOT", tmp_path)
    big = tmp_path / "big.py"
    big.write_text("x = 1\n" * (check.MAX_LINES + 1))
    small = tmp_path / "small.py"
    small.write_text("x = 1\n" * 10)
    assert len(check.problems([big, small], {})) == 1
    assert check.problems([big], {"big.py": check.MAX_LINES + 1}) == []
    assert len(check.problems([big], {"big.py": check.MAX_LINES})) == 1


def test_catalog_check_finds_missing_and_unknown(tmp_path):
    check = load("check_catalog")
    skills = tmp_path / "skills"
    write_skill(skills, "alpha")
    write_skill(skills, "beta")
    (tmp_path / "catalog.yaml").write_text(
        "skills:\n  alpha:\n    layer: unknown\n  gone:\n    layer: craft\n", encoding="utf-8")
    found = "\n".join(check.problems(skills))
    assert "beta: missing" in found
    assert "gone: in catalog.yaml" in found
    assert "alpha: layer is unknown" in found


def test_guarantees_report_duplicates_and_accept_methods(tmp_path):
    check = load("check_guarantees")
    (tmp_path / "tests").mkdir()
    (tmp_path / "tests" / "test_a.py").write_text(
        "class T:\n    async def test_one(self):\n        pass\n")
    write_docs(tmp_path, "## G1. A\n\n* Test: tests/test_a.py::test_one\n\n"
                         "## G1. Again\n\n- Test: tests/test_a.py::test_one\n")
    assert check.problems(tmp_path) == ["G1: heading appears more than once"]


def test_size_ratchet_requires_lowering_the_baseline(tmp_path, monkeypatch):
    check = load("check_size")
    monkeypatch.setattr(check, "ROOT", tmp_path)
    big = tmp_path / "big.py"
    big.write_text("x = 1\n" * (check.MAX_LINES + 1))
    found = check.problems([big], {"big.py": check.MAX_LINES + 5})
    assert len(found) == 1 and "shrank" in found[0]
