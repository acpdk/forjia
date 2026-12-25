"""forjia bob build: Bob's report becomes a pass or a fail. A small stand-in program answers like
Bob, so the suite needs no download; `test_real_bob` runs when Bob is installed."""

import hashlib
import json
import os
import struct
import sys

import pytest

from forjia.bob.runner import material_findings, parse_report
from forjia.env import tools
from forjia.env.tools import locate
from forjia.setup import fetch
from forjia.setup import plan as plan_module

CLOSED = {"a": {"faces": 6, "watertight": True, "volume": 1}}
LEAKY = {"a": {"faces": 5, "watertight": False, "open_at": [0, 0, 1]}}


def glb(materials: list[dict]) -> bytes:
    text = json.dumps({"asset": {"version": "2.0"}, "materials": materials}).encode()
    text += b" " * (-len(text) % 4)
    return (struct.pack("<4sII", b"glTF", 2, 20 + len(text))
            + struct.pack("<II", len(text), 0x4E4F534A) + text)


@pytest.fixture
def fake_bob(tmp_path, monkeypatch):
    """Install a stand-in `bob` that prints a report and writes a .glb with given materials."""
    if os.name == "nt":
        pytest.skip("the stand-in is a script with a shebang line")
    locate.cache_clear()

    def install(report: dict, materials: list[dict] = (), code: int = 0,
                version: str = "bob 1.3\nhttps://github.com/Bndrwe/bob"):
        (tmp_path / "out.bin").write_bytes(glb(list(materials)))
        program = tmp_path / "bob"
        program.write_text(
            f"#!{sys.executable}\nimport shutil, sys\na = sys.argv[1:]\n"
            f"if a == ['version']:\n    print({version!r}); sys.exit()\n"
            f"open({str(tmp_path / 'args')!r}, 'w').write(' '.join(a))\n"
            f"if '--out' in a:\n    shutil.copy({str(tmp_path / 'out.bin')!r}, "
            "a[a.index('--out') + 1])\n"
            f"print({json.dumps(report)!r})\nsys.exit({code})\n", encoding="utf-8")
        program.chmod(0o755)
        monkeypatch.setenv("FORJIA_BOB", str(program))
        script = tmp_path / "part.pipe"
        script.write_text("a = box(1)\n", encoding="utf-8")
        return script, tmp_path / "models" / "part.glb"

    yield install
    locate.cache_clear()


def test_a_closed_model_passes_and_every_part_is_written(forjia, fake_bob, tmp_path):
    script, out = fake_bob({"ok": True, "parts": CLOSED, "warnings": ["almost touch"]})
    code, envelope = forjia("bob", "build", script, "--out", out, "--set", "w=2")
    assert code == 0 and out.is_file(), envelope
    assert envelope["warnings"] == ["almost touch"]
    args = (tmp_path / "args").read_text()
    assert "--scene" in args and "--set w=2" in args


def test_an_open_solid_fails_although_bob_exits_0(forjia, fake_bob):
    script, out = fake_bob({"ok": True, "parts": LEAKY})
    code, envelope = forjia("bob", "build", script, "--out", out)
    assert code == 1 and "not a closed solid" in envelope["data"]["problems"][0]
    code, envelope = forjia("bob", "build", script, "--out", out, "--allow-open")
    assert code == 0 and envelope["warnings"]


def test_a_look_that_is_not_in_the_file_is_reported(forjia, fake_bob):
    script, out = fake_bob({"ok": True, "parts": CLOSED}, [
        {"name": "sign", "extras": {"bob_texture": "sign.png"}},
        {"name": "floor", "extras": {"bob_shader": "wood"}}])
    code, envelope = forjia("bob", "build", script, "--out", out)
    assert code == 1 and "sign.png" in envelope["data"]["problems"][0]
    assert any("wood" in w for w in envelope["warnings"])


def test_a_script_error_and_bad_input(forjia, fake_bob, tmp_path):
    script, out = fake_bob({"ok": False, "error": "line 1 col 2: no"}, code=1)
    code, envelope = forjia("bob", "build", script, "--out", out)
    assert code == 1 and "line 1 col 2" in envelope["summary"]
    assert forjia("bob", "build", tmp_path / "none.pipe", "--out", out)[0] == 2
    assert forjia("bob", "build", script, "--out", tmp_path / "a.blend")[0] == 2


def test_dry_run_writes_nothing(forjia, fake_bob):
    script, out = fake_bob({"ok": True, "parts": CLOSED})
    code, envelope = forjia("bob", "build", script, "--out", out, "--dry-run")
    assert code == 0 and envelope["data"]["out"] is None
    assert not out.parent.exists()


def test_another_program_called_bob_is_not_bob(forjia, fake_bob, monkeypatch):
    script, out = fake_bob({"ok": True}, version="bob 7.0 build tool")
    monkeypatch.setattr(tools, "_glob_newest", lambda patterns: None)
    assert forjia("bob", "build", script, "--out", out)[0] == 3


def test_report_is_found_among_other_lines():
    assert parse_report('note\n{"x": 1}\n{"ok": true}\n') == {"ok": True}
    assert parse_report("no json") is None


def test_material_with_its_picture_inside_is_fine(tmp_path):
    path = tmp_path / "a.glb"
    path.write_bytes(glb([{"name": "a", "pbrMetallicRoughness": {}}]))
    assert material_findings(path) == ([], [])


def test_a_pinned_binary_is_saved_only_when_its_sum_matches(tmp_path):
    source = {"url": "https://example.test/bob", "sha256": hashlib.sha256(b"program").hexdigest()}
    target = fetch.install_tool("bob", source, lambda url: b"program", tmp_path)
    assert (target / "bob").read_bytes() == b"program"
    with pytest.raises(ValueError, match="SHA-256"):
        fetch.install_tool("bob", source, lambda url: b"changed", tmp_path)
    assert (target / "bob").read_bytes() == b"program"


def test_a_processor_without_a_binary_is_installed_by_hand(monkeypatch):
    entry = {"download": "https://example.test", "install": {
        "linux": {"binary": {"x64": {"url": "https://example.test/bob", "sha256": "0" * 64}}}}}
    monkeypatch.setattr(plan_module, "os_name", lambda: "linux")
    monkeypatch.setattr(plan_module, "arch", lambda: "arm64")
    assert plan_module._install_action("bob", entry, [], set())["safe"] is False
    monkeypatch.setattr(plan_module, "arch", lambda: "x64")
    action = plan_module._install_action("bob", entry, [], set())
    assert action["safe"] and action["manager"] == "binary" and action["source"]["sha256"]


@pytest.mark.skipif(locate("bob") is None, reason="Bob not found (set FORJIA_BOB)")
def test_real_bob(forjia, tmp_path):
    script = tmp_path / "part.pipe"
    script.write_text('w = 1\na = box(w) | cut(cyl(0.2, 3)) | mat("walnut")\n', encoding="utf-8")
    code, envelope = forjia("bob", "build", script, "--out", tmp_path / "a.glb", "--set", "w=2")
    assert code == 0, envelope
    assert envelope["data"]["parts"]["a"]["genus"] == 1
    assert envelope["data"]["parts"]["a"]["bbox_max"][0] == 1
    assert any("wood" in w for w in envelope["warnings"])
