"""Tests for skills/tilemaps/scripts (tmx_check.py, tiled_export.py)."""

import base64
import json
import struct
import subprocess
import sys
import zlib
from pathlib import Path

SCRIPTS = Path(__file__).resolve().parents[2] / "skills/tilemaps/scripts"

TSX = """<?xml version="1.0" encoding="UTF-8"?>
<tileset version="1.10" name="ground" tilewidth="16" tileheight="16" tilecount="4" columns="2">
 <image source="ground.png" width="32" height="32"/>
 <tile id="1"><objectgroup><object id="1" x="0" y="0" width="16" height="16"/></objectgroup></tile>
</tileset>
"""


def tmx(data_xml: str, layers_extra: str = "", width: int = 2, height: int = 2) -> str:
    return f"""<?xml version="1.0" encoding="UTF-8"?>
<map version="1.10" orientation="orthogonal" width="{width}" height="{height}"
     tilewidth="16" tileheight="16" infinite="0">
 <tileset firstgid="1" source="ground.tsx"/>
 <layer id="1" name="ground" width="{width}" height="{height}">{data_xml}</layer>
 {layers_extra}
</map>
"""


def run(script, *args):
    result = subprocess.run([sys.executable, str(SCRIPTS / script), *map(str, args)],
                            capture_output=True, text=True)
    return result.returncode, result.stdout


def setup(tmp_path, data_xml, extra=""):
    (tmp_path / "ground.tsx").write_text(TSX)
    (tmp_path / "ground.png").write_bytes(b"png")
    path = tmp_path / "level.tmx"
    path.write_text(tmx(data_xml, extra))
    return path


def test_csv_map_with_tile_collision_passes(tmp_path):
    path = setup(tmp_path, '<data encoding="csv">1,2,\n3,2147483652</data>')
    code, out = run("tmx_check.py", path, "--json")
    report = json.loads(out)["maps"][0]
    assert code == 0, out
    assert report["tile_collision_shapes"] is True
    assert report["tiles_used"] == 4


def test_unknown_tile_and_required_layer(tmp_path):
    raw = struct.pack("<4I", 1, 9, 0, 0)
    data = base64.b64encode(zlib.compress(raw)).decode()
    path = setup(tmp_path, f'<data encoding="base64" compression="zlib">{data}</data>')
    code, out = run("tmx_check.py", path, "--require-layers", "ground,hazards", "--json")
    problems = "\n".join(json.loads(out)["maps"][0]["problems"])
    assert code == 1
    assert "[9] belong to no tileset" in problems
    assert "no layer named like 'hazards'" in problems


def test_missing_tileset_file(tmp_path):
    path = tmp_path / "level.tmx"
    path.write_text(tmx('<data encoding="csv">0,0,0,0</data>'))
    code, out = run("tmx_check.py", path, "--json")
    assert code == 1
    assert "tileset file missing" in out


def test_tiled_export_dry_run_uses_documented_syntax(tmp_path, monkeypatch):
    path = setup(tmp_path, '<data encoding="csv">1,1,1,1</data>')
    code, out = run("tiled_export.py", path, "--out", tmp_path / "out", "--format", "tscn",
                    "--dry-run", "--tiled", "tiled")
    command = json.loads(out)["data"]["commands"][0]
    assert code == 0
    tail = command[command.index("tiled"):]
    assert tail[:3] == ["tiled", "--export-map", "tscn"]
    assert tail[-1].endswith("level.tscn")


def test_tiled_export_missing_source(tmp_path):
    assert run("tiled_export.py", tmp_path / "none.tmx", "--out", tmp_path)[0] == 2
