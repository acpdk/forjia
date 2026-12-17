import json
import struct

from forjia.assets import gltf


def make_glb(path, scale=None, extent=1.0, indexed=True):
    """A one-triangle-pair quad as GLB: 4 positions, 6 indices (2 triangles)."""
    accessors = [{"componentType": 5126, "count": 4, "type": "VEC3",
                  "min": [-extent, 0, -extent], "max": [extent, 0, extent]}]
    primitive = {"attributes": {"POSITION": 0}, "material": 0}
    if indexed:
        accessors.append({"componentType": 5123, "count": 6, "type": "SCALAR"})
        primitive["indices"] = 1
    node = {"name": "Quad", "mesh": 0}
    if scale:
        node["scale"] = scale
    document = {
        "asset": {"version": "2.0"}, "scene": 0, "scenes": [{"nodes": [0]}], "nodes": [node],
        "meshes": [{"name": "Quad", "primitives": [primitive]}],
        "materials": [{"pbrMetallicRoughness": {"baseColorTexture": {"index": 0}}}],
        "accessors": accessors,
    }
    payload = json.dumps(document).encode()
    payload += b" " * (-len(payload) % 4)
    chunk = struct.pack("<II", len(payload), 0x4E4F534A) + payload
    header = struct.pack("<4sII", b"glTF", 2, 12 + len(chunk))
    path.write_bytes(header + chunk)
    return path


def test_glb_triangles_and_counts(tmp_path):
    report = gltf.analyse(make_glb(tmp_path / "quad.glb"))
    assert report["format"] == "glb"
    assert report["triangles"] == 2
    assert report["materials"] == 1
    assert report["size_m"] == [2.0, 0.0, 2.0]


def test_non_indexed_primitive_counts_positions(tmp_path):
    report = gltf.analyse(make_glb(tmp_path / "q.glb", indexed=False))
    assert report["triangles"] == 1  # 4 positions // 3


def test_flags_unapplied_scale_missing_uvs_and_units(tmp_path):
    report = gltf.analyse(make_glb(tmp_path / "big.glb", scale=[100, 100, 100], extent=10))
    joined = " ".join(report["warnings"])
    assert "unapplied scale" in joined
    assert "no UVs" in joined
    assert "centimetres" in joined


def test_tiny_model_warning(tmp_path):
    report = gltf.analyse(make_glb(tmp_path / "tiny.glb", extent=0.001))
    assert any("tiny" in w for w in report["warnings"])


def test_asset_check_budget_from_game_yaml(tmp_path, forjia, monkeypatch):
    monkeypatch.chdir(tmp_path)
    (tmp_path / "game.yaml").write_text("budgets:\n  triangles_prop: 1\n", encoding="utf-8")
    make_glb(tmp_path / "quad.glb")
    code, envelope = forjia("asset", "check", "quad.glb", "--budget", "triangles_prop")
    assert code == 1
    assert "exceed triangles_prop" in envelope["data"]["problems"][0]
    assert (tmp_path / ".forjia" / "cache").is_dir()
