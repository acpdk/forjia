"""Tests for skills/art-style-profiles/scripts/style_profile.py."""

import json
import struct
import subprocess
import sys
import zlib
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
SCRIPT = ROOT / "skills/art-style-profiles/scripts/style_profile.py"
PROFILES = json.loads((ROOT / "skills/art-style-profiles/assets/profiles.json")
                      .read_text(encoding="utf-8"))["families"]


def run(*args):
    result = subprocess.run([sys.executable, str(SCRIPT), *map(str, args), "--json"],
                            capture_output=True, text=True, encoding="utf-8", check=False)
    return result.returncode, json.loads(result.stdout)


def png(path, rows):
    """Write RGB rows; odd rows use the Sub filter to exercise decoding."""
    raw = b""
    for index, row in enumerate(rows):
        line = bytes(c for px in row for c in px)
        if index % 2:
            raw += b"\x01" + bytes((line[i] - (line[i - 3] if i >= 3 else 0)) & 0xFF
                                   for i in range(len(line)))
        else:
            raw += b"\x00" + line

    def chunk(kind, body):
        return (struct.pack(">I", len(body)) + kind + body
                + struct.pack(">I", zlib.crc32(kind + body) & 0xFFFFFFFF))

    header = struct.pack(">IIBBBBB", len(rows[0]), len(rows), 8, 2, 0, 0, 0)
    path.write_bytes(b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", header)
                     + chunk(b"IDAT", zlib.compress(raw)) + chunk(b"IEND", b""))
    return path


PALETTE = [(20, 24, 46), (240, 200, 80), (200, 60, 60), (90, 180, 120), (250, 250, 240)]


def pixel_art(scale, size=16):
    """A size x size sprite of palette colours, each pixel drawn as a scale x scale block."""
    art = [[PALETTE[(x * 3 + y * 5 + x * y) % len(PALETTE)] for x in range(size)]
           for y in range(size)]
    return [[art[y // scale][x // scale] for x in range(size * scale)]
            for y in range(size * scale)]


def test_every_profile_is_complete():
    for name, profile in PROFILES.items():
        assert profile["dims"] and set(profile["dims"]) <= {"2d", "2.5d", "3d"}, name
        assert set(profile["budgets"]) == {"pc", "mobile"}, name
        assert profile["engine"]["prefer"] and "why" in profile["engine"], name
        assert profile["checks"], name
        for skill in profile["shaders"] + profile["world"]:
            assert (ROOT / "skills" / skill / "SKILL.md").is_file(), (name, skill)


def test_show_lists_shader_skills_with_the_engine_one():
    code, out = run("show", "toon", "--engine", "unity")
    assert code == 0
    assert out["shaders"][0] == "toon-shading"
    assert out["shaders"][-1] == "unity-shaders"
    code, out = run("show", "toon")
    assert "unity-shaders" not in out["shaders"]


def test_list_names_every_family():
    code, out = run("list")
    assert code == 0 and set(out["families"]) == set(PROFILES)


def test_show_gives_device_budgets_and_the_way_to_the_look_in_that_engine():
    code, out = run("show", "pixel-art", "--device", "mobile", "--engine", "unreal")
    assert code == 0
    assert out["budgets"] == PROFILES["pixel-art"]["budgets"]["mobile"]
    assert PROFILES["pixel-art"]["engine"]["extra_work"]["unreal"] in out["notes"][0]


def test_show_unknown_family_is_bad_input():
    code, out = run("show", "anime")
    assert code == 2 and "must be one of" in out["error"]


@pytest.mark.parametrize("brief, code, text", [
    ({"dims": "3d", "style_family": "realistic", "engine": "unreal"}, 0, None),
    ({"dims": "2d", "style_family": "realistic"}, 1, "not 2d"),
    ({"dims": "3d"}, 1, "must be one of"),
    ({"game": {"dims": "2d", "style_family": "pixel-art"}, "engine": {"name": "godot"}}, 0, None),
])
def test_brief_family_must_suit_dims(tmp_path, brief, code, text):
    path = tmp_path / "brief.json"
    path.write_text(json.dumps(brief), encoding="utf-8")
    got, out = run("brief", path)
    assert got == code, out
    if text:
        assert text in out["problems"][0]


def test_no_engine_is_refused_or_discouraged_for_a_style():
    engines = {"godot", "unity", "unreal", "o3de", "cryengine", "threejs"}
    for name, profile in PROFILES.items():
        engine = profile["engine"]
        assert "avoid" not in engine, name
        assert set(engine["extra_work"]) <= engines - set(engine["prefer"]), name
        assert all(len(how) > 60 for how in engine["extra_work"].values()), name


def test_every_engine_has_a_technique_for_each_part_of_the_realistic_look():
    text = (ROOT / "skills/art-style-profiles/references/engine-fidelity.md").read_text(
        encoding="utf-8")
    table = text.split("## Realistic 3D")[1].split("## Other styles")[0]
    rows = [[c.strip() for c in line.strip("|").split("|")]
            for line in table.splitlines() if line.startswith("|")]
    assert rows[0][1:] == ["Unreal", "Unity", "Godot", "three.js", "O3DE"]
    assert len(rows) >= 10
    for row in rows[2:]:
        assert len(row) == 6 and all(row), row


def test_the_threejs_pipeline_the_realistic_profile_names_exists():
    how = PROFILES["realistic"]["engine"]["extra_work"]["threejs"]
    asset = ROOT / "skills/threejs-tsl/assets/realistic-pipeline.js"
    assert "assets/realistic-pipeline.js" in how and asset.is_file()
    code = asset.read_text(encoding="utf-8")
    # three.js r187 builds no reflection shader without this node.
    assert "metalnessNode:" in code
    # WebGPU's default limit is 32 bytes per sample: a fifth 8-byte target draws a black screen.
    targets = code.split("setMRT(mrt({")[1].split("}));")[0]
    assert len([line for line in targets.splitlines() if line.strip()]) == 4


def test_the_threejs_pipeline_starts_light_and_frees_its_memory():
    code = (ROOT / "skills/threejs-tsl/assets/realistic-pipeline.js").read_text(encoding="utf-8")
    assert "quality = 'low'" in code
    # RenderPipeline.dispose() alone leaves the textures of every pass in the card (r187).
    end = code.split("    dispose() {")[1]
    assert "disposeNodes(display)" in end and "pipeline.dispose()" in end


def test_the_threejs_pipeline_takes_a_sky_before_the_anti_aliasing():
    code = (ROOT / "skills/threejs-tsl/assets/realistic-pipeline.js").read_text(encoding="utf-8")
    assert "air = null" in code  # a game without it gets the same frame as before
    assert code.index("if (air) lit = air(") < code.index("const stable = steadyAntialiasing(")


def test_the_threejs_pipeline_limits_old_colours_without_mean_and_deviation():
    # patent-check, references/techniques.md: temporal anti-aliasing.
    assets = ROOT / "skills/threejs-tsl/assets"
    for path in assets.glob("*.js"):
        code = "\n".join(line.split("//")[0]
                         for line in path.read_text(encoding="utf-8").splitlines())
        for step in ("traa(", "taau(", "temporalReproject("):
            assert step not in code, (path.name, step)
    own = (assets / "steady-antialiasing.js").read_text(encoding="utf-8")
    assert ".clamp(lowest, highest)" in own and "sqrt(" not in own and "pow2(" not in own
    # The original node's shader must not come back through the parent class.
    assert "colorNode = this._steadyResolve()" in own


def test_realistic_in_threejs_is_the_same_goal_with_a_recipe(tmp_path):
    path = tmp_path / "brief.json"
    path.write_text(json.dumps({"dims": "3d", "style_family": "realistic",
                                "engine": "threejs"}), encoding="utf-8")
    code, out = run("brief", path)
    assert code == 0 and "keep the look and the engine" in out["notes"][0]


def test_clean_pixel_art_passes(tmp_path):
    code, out = run("check", png(tmp_path / "a.png", pixel_art(4)), "--family", "pixel-art")
    assert code == 0, out
    assert out["measures"]["grid_scale"] == 4
    assert out["measures"]["colours"] == len(PALETTE)


def test_smoothed_pixel_art_fails_the_grid(tmp_path):
    rows = pixel_art(4)
    # Linear filtering: every pixel blends with its right neighbour, so edges leave the grid.
    blurred = [[tuple((a + b) // 2 for a, b in zip(row[x], row[min(x + 1, len(row) - 1)]))
                for x in range(len(row))] for row in rows]
    blurred = [[tuple((a + b) // 2 for a, b in zip(row[x], row[max(x - 1, 0)]))
                for x in range(len(row))] for row in blurred]
    code, out = run("check", png(tmp_path / "b.png", blurred), "--family", "pixel-art")
    assert code == 1
    assert any("pixel grid" in p for p in out["problems"])


def test_region_leaves_the_hud_out(tmp_path):
    rows = pixel_art(4)
    for y in range(len(rows) - 6, len(rows)):  # a smooth HUD strip along the bottom
        rows[y] = [(x * 7 % 256, x * 3 % 256, 128) for x in range(len(rows[y]))]
    path = png(tmp_path / "c.png", rows)
    assert run("check", path, "--family", "pixel-art")[0] == 1
    code, out = run("check", path, "--family", "pixel-art", "--region", "0,0,1,0.875")
    assert code == 0, out


def test_washed_out_cartoon_fails_saturation(tmp_path):
    grey = [[(v, v, v + 10) for v in range(0, 250, 5)] for _ in range(20)]
    code, out = run("check", png(tmp_path / "d.png", grey), "--family", "cartoon")
    assert code == 1
    assert any("saturation" in p for p in out["problems"])


def test_bright_cartoon_passes(tmp_path):
    rows = [[PALETTE[(x // 5) % 4 + 1] if y > 2 else PALETTE[0] for x in range(50)]
            for y in range(20)]
    code, out = run("check", png(tmp_path / "e.png", rows), "--family", "cartoon")
    assert code == 0, out


def test_bad_png_is_bad_input(tmp_path):
    path = tmp_path / "x.png"
    path.write_bytes(b"not a png")
    assert run("check", path, "--family", "toon")[0] == 2


def test_show_lists_world_skills():
    code, out = run("show", "realistic")
    assert code == 0
    assert "terrain-systems" in out["world"]
    assert "motion-matching" in out["world"]


def test_noir_fails_when_colour_leaks_past_the_accent(tmp_path):
    coloured = [[PALETTE[(x // 5) % 4 + 1] if y > 2 else (0, 0, 0) for x in range(50)]
                for y in range(20)]
    code, out = run("check", png(tmp_path / "n.png", coloured), "--family", "noir")
    assert code == 1 and any("saturation" in p and "accent" in p for p in out["problems"])
    grey = [[(0, 0, 0) if (x // 5) % 2 else (250, 250, 250) for x in range(50)]
            for _ in range(20)]
    code, out = run("check", png(tmp_path / "g.png", grey), "--family", "noir")
    assert code == 0, out


def test_every_family_has_a_written_target_with_its_pillars():
    sys.path.insert(0, str(ROOT / "src"))
    from forjia.review.style_targets import STYLE_CAPS, STYLE_TARGETS

    text = (ROOT / "skills/art-style-profiles/references/style-targets.md").read_text(
        encoding="utf-8")
    assert set(STYLE_TARGETS) == set(PROFILES)
    for family, pillars in STYLE_TARGETS.items():
        assert len(pillars) == 6, family
        section = text.split(f"(`{family}`)", 1)[1].split("\n## ", 1)[0]
        for pillar in pillars:
            assert f"| `{pillar}` |" in section, (family, pillar)
        for pillar, (measure, kind, _) in STYLE_CAPS.get(family, {}).items():
            assert pillar in pillars and kind in ("min", "max"), (family, pillar)
            assert measure in ("edge_share", "value_spread", "mean_saturation", "colours",
                               "grid_scale"), (family, measure)
