"""Tests for skills/art-style-profiles/assets/threejs: the kit parses, imports only what exists,
downloads nothing, and the skill leads an agent to it."""

import re
import shutil
import subprocess
from pathlib import Path

import pytest

SKILL = Path(__file__).resolve().parents[2] / "skills/art-style-profiles"
KIT = SKILL / "assets/threejs"
FILES = sorted(KIT.glob("*.js"))
FX = SKILL.parent / "vfx/assets/threejs/fx-kit.js"
IMPORT = re.compile(r"import\s+(?:\*\s+as\s+\w+|\{([^}]*)\})\s+from\s+'([^']+)'")


@pytest.mark.skipif(not shutil.which("node"), reason="node is not installed")
@pytest.mark.parametrize("path", [*FILES, FX], ids=lambda p: p.name)
def test_the_kit_parses(path):
    result = subprocess.run(["node", "--input-type=module", "--check"], capture_output=True,
                            input=path.read_text(encoding="utf-8"), text=True, encoding="utf-8",
                            timeout=60)
    assert result.returncode == 0, result.stderr


@pytest.mark.parametrize("path", [*FILES, FX], ids=lambda p: p.name)
def test_every_import_exists(path):
    text = path.read_text(encoding="utf-8")
    found = IMPORT.findall(text)
    assert found and len(found) == len(re.findall(r"^import ", text, re.M))
    for names, source in found:
        if source.startswith("./"):
            exported = re.findall(r"export (?:function|class|const) (\w+)",
                                  (KIT / source[2:]).read_text(encoding="utf-8"))
            assert {n.strip() for n in names.split(",") if n.strip()} <= set(exported)
        else:
            assert source == "three" or source.startswith("three/addons/")
    assert "http" not in text and "fetch(" not in text


def test_the_skill_leads_to_the_kit():
    skill = (SKILL / "SKILL.md").read_text(encoding="utf-8")
    guides = [f"references/{name}-scenes.md" for name in ("stylized", "material")]
    assert all(guide in skill for guide in guides)
    text = "".join((SKILL / guide).read_text(encoding="utf-8") for guide in guides)
    assert len(FILES) == 7 and all(path.name in text for path in FILES)
    assert "## Wiring a scene" in text and "## Wiring each kit" in text


def test_the_wiring_uses_only_what_the_kit_exports():
    known = set()
    for path in FILES:
        known |= set(re.findall(r"export (?:function|class|const) (\w+)",
                                path.read_text(encoding="utf-8")))
    for name in ("stylized", "material"):
        guide = (SKILL / f"references/{name}-scenes.md").read_text(encoding="utf-8")
        code = "".join(re.findall(r"```js\n(.*?)```", guide, re.S))
        used = set(re.findall(r"(?<![.\w])([A-Z]\w+|[a-z]\w*(?:Renderer|Material))\(", code))
        assert used and used <= known, used - known


def test_every_effect_recipe_has_a_shape_and_the_guide_names_it():
    text = FX.read_text(encoding="utf-8")
    shapes = set(re.findall(r"^    (\w+): \(\w*\) =>", text, re.M))
    recipes = dict(re.findall(r"^    (\w+): \{ shape: '(\w+)'", text, re.M))
    assert len(recipes) >= 8 and set(recipes.values()) <= shapes
    guide = (FX.parents[2] / "references/threejs-effects.md").read_text(encoding="utf-8")
    assert all(f"`{name}`" in guide for name in recipes)
