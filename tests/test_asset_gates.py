"""Mesh gate rules (LODs, draw calls, budgets, texel density, web compression) and the palette
gate, on hand-written reports so no Blender is needed."""

import pytest

from forjia.review import asset_gates, palette
from test_gltf import make_glb


def mesh(name="Crate", triangles=1200, **extra):
    entry = {"name": name, "triangles": triangles, "ngons": 0, "non_manifold_edges": 0,
             "degenerate_faces": 0, "loose_vertices": 0, "unapplied_scale": False,
             "has_uvs": True, "uv_overlap_ratio": 0.0, "materials": ["M_Palette"],
             "texture_px": 128, "texel_density_px_per_m": 0.0}
    entry["lod_base"], entry["lod_level"] = (name.rsplit("_LOD", 1)[0], int(name[-1])) \
        if "_LOD" in name else (name, 0)
    return entry | extra


def report(*meshes):
    lods = {}
    for m in meshes:
        lods.setdefault(m["lod_base"], []).append(m["lod_level"])
    return {"meshes": list(meshes), "lods": lods}


def limits(game=None):
    return asset_gates.mesh_limits(game or {"game": {"scope": "indie"}})


def test_lods_are_required_above_the_minimum():
    problems = asset_gates.blend_problems(report(mesh()), limits())
    assert any("LOD level" in p for p in problems)
    with_lods = report(mesh(), mesh("Crate_LOD1", 600), mesh("Crate_LOD2", 300))
    assert asset_gates.blend_problems(with_lods, limits()) == []


def test_small_meshes_collision_and_godot_need_no_lods():
    assert asset_gates.blend_problems(report(mesh(triangles=200)), limits()) == []
    assert asset_gates.blend_problems(report(mesh("UCX_Crate_00")), limits()) == []
    godot = limits({"game": {"scope": "indie"}, "engine": {"name": "godot"}})
    assert asset_gates.blend_problems(report(mesh()), godot) == []


def test_default_triangle_budget_by_scope_and_override():
    jam = limits({"game": {"scope": "jam"}})
    assert jam["triangles"] == 3000
    problems = asset_gates.blend_problems(report(mesh(triangles=4000), mesh("Crate_LOD1", 2000),
                                                 mesh("Crate_LOD2", 1000)), jam)
    assert problems == ["Crate: 4000 triangles exceed 3000 (default for scope jam)"]
    custom = limits({"game": {"scope": "jam"}, "budgets": {"triangles_asset": 5000}})
    assert custom["triangles_source"] == "triangles_asset"


def test_too_many_materials_and_degenerate_geometry():
    bad = mesh(triangles=100, materials=["A", "B", "C"], degenerate_faces=2, loose_vertices=1)
    problems = asset_gates.blend_problems(report(bad), limits())
    assert any("3 materials" in p for p in problems)
    assert any("zero-area" in p for p in problems)
    assert any("loose vertices" in p for p in problems)


def test_texel_density_too_high_or_off_target():
    big = mesh(triangles=100, texture_px=4096, texel_density_px_per_m=6000.0)
    assert any("more detail than the screen" in p
               for p in asset_gates.blend_problems(report(big), limits()))
    target = limits({"game": {"scope": "indie"}, "budgets": {"texel_density_px_m": 512}})
    soft = mesh(triangles=100, texture_px=1024, texel_density_px_per_m=300.0)
    assert any("target 512" in p for p in asset_gates.blend_problems(report(soft), target))
    atlas = mesh(triangles=100, texture_px=128, texel_density_px_per_m=0.0)
    assert asset_gates.blend_problems(report(atlas), target) == []


def test_web_glb_must_be_compressed(tmp_path):
    from forjia.assets import gltf
    glb_report = gltf.analyse(make_glb(tmp_path / "quad.glb"))
    glb_report["warnings"] = []
    web = limits({"game": {"scope": "jam", "targets": ["web"]}})
    assert asset_gates.gltf_problems(glb_report, limits()) == []
    glb_report["extensions_used"] = []
    assert any("meshopt" in p for p in asset_gates.gltf_problems(glb_report, web))
    glb_report["extensions_used"] = ["EXT_meshopt_compression"]
    glb_report["images"] = 1
    assert any("KTX2" in p for p in asset_gates.gltf_problems(glb_report, web))


def test_export_web_command_keeps_names():
    from forjia.blender.export import web_optimize_command
    command = web_optimize_command(["gltf-transform"], __import__("pathlib").Path("a.glb"), True)
    assert command[:4] == ["gltf-transform", "optimize", "a.glb", "a.glb"]
    for flag in ("--flatten", "--join", "--simplify", "--palette"):
        assert command[command.index(flag) + 1] == "false"
    assert command[command.index("--texture-compress") + 1] == "ktx2"


BIBLE = """# Style bible

## Palette

- `#a0522d` rust: from the boat hull
- `#2e5e4e` moss: from the harbour wall
- `#f2e8cf` bone: sail cloth
- `#1d3557` ink: night sea

## Tone
- `#ff00ff` is not a palette colour
"""


def test_bible_palette_reads_only_its_section():
    assert palette.bible_palette(BIBLE) == ["#a0522d", "#2e5e4e", "#f2e8cf", "#1d3557"]


def test_shading_of_a_palette_colour_counts_but_another_hue_does_not():
    colours = palette.bible_palette(BIBLE)
    darker_rust = (120, 60, 35)
    hot_pink = (255, 0, 200)
    share, off = palette.on_palette_share([(70, darker_rust), (30, hot_pink)], colours)
    assert share == pytest.approx(0.7)
    assert off == ["#ff00c8"]


def test_palette_gate_on_images(tmp_path, forjia, monkeypatch):
    image_module = pytest.importorskip("PIL.Image")
    monkeypatch.chdir(tmp_path)
    (tmp_path / "game.yaml").write_text("game: {}\n", encoding="utf-8")
    (tmp_path / "docs").mkdir()
    (tmp_path / "docs" / "style-bible.md").write_text(BIBLE, encoding="utf-8")
    image_module.new("RGB", (32, 32), (160, 82, 45)).save(tmp_path / "rust.png")
    image_module.new("RGB", (32, 32), (0, 200, 255)).save(tmp_path / "cyan.png")
    code, envelope = forjia("review", "palette", "rust.png")
    assert code == 0, envelope
    code, envelope = forjia("review", "palette", "cyan.png")
    assert code == 1
    assert "recolour" in envelope["data"]["problems"][0]


def test_quantized_glb_reads_true_size_without_scale_warning(tmp_path):
    from forjia.assets import gltf
    path = make_glb(tmp_path / "q.glb", scale=[0.5, 0.5, 0.5])
    raw = path.read_bytes()
    length = int.from_bytes(raw[12:16], "little")
    document = __import__("json").loads(raw[20:20 + length])
    document["extensionsUsed"] = ["KHR_mesh_quantization", "EXT_meshopt_compression"]
    document["accessors"][0].update(componentType=5122, normalized=True,
                                    min=[-32767, 0, -32767], max=[32767, 0, 32767])
    payload = __import__("json").dumps(document).encode()
    payload += b" " * (-len(payload) % 4)
    chunk = len(payload).to_bytes(4, "little") + b"JSON" + payload
    path.write_bytes(b"glTF" + (2).to_bytes(4, "little") + (12 + len(chunk)).to_bytes(4, "little")
                     + chunk)
    report = gltf.analyse(path)
    assert report["size_m"] == [1.0, 0.0, 1.0]
    assert not any("scale" in w for w in report["warnings"])


def test_images_inside_the_runs_own_folder_are_judged_when_named(tmp_path):
    shot = tmp_path / ".forjia/bot-runs/a/shot.png"
    shot.parent.mkdir(parents=True)
    for path in (shot, tmp_path / "docs.png"):
        path.write_bytes(b"x")
    assert palette.images([str(shot.parent)]) == [shot]
    assert palette.images([str(tmp_path / ".forjia")]) == [shot]
    assert palette.images([str(tmp_path)]) == [tmp_path / "docs.png"]


def test_half_length_figures_are_told_apart_by_their_heads(tmp_path, forjia):
    image_module = pytest.importorskip("PIL.Image")
    for name, head in (("a", (60, 0, 80, 40)), ("b", (10, 0, 130, 40))):
        figure = image_module.new("RGBA", (140, 200), (0, 0, 0, 0))
        figure.paste((0, 0, 0, 255), (0, 40, 140, 200))
        figure.paste((0, 0, 0, 255), head)
        figure.save(tmp_path / f"{name}.png")
    code, whole = forjia("review", "silhouettes", tmp_path, "--threshold", "0.8")
    assert code == 1, whole
    code, heads = forjia("review", "silhouettes", tmp_path, "--threshold", "0.8", "--top", "0.2")
    assert code == 0, heads
    assert forjia("review", "silhouettes", tmp_path, "--top", "0")[0] == 2
