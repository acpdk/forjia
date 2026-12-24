import json
import struct
import subprocess
import sys
import zlib
from pathlib import Path

SCRIPT = (Path(__file__).resolve().parents[2] / "skills" / "color-theory" / "scripts"
          / "palette_check.py")
SAMPLE = Path(__file__).resolve().parents[1] / "fixtures/craft/palette.json"


def run(*args):
    result = subprocess.run([sys.executable, str(SCRIPT), *map(str, args), "--json"],
                            capture_output=True, text=True, check=False)
    return result.returncode, json.loads(result.stdout)


def palette(path, colors):
    path.write_text(json.dumps({"colors": [{"name": n, "hex": h, "role": r}
                                           for n, h, r in colors]}), encoding="utf-8")
    return path


def png(path, width, height, pixel):
    raw = b"".join(b"\x00" + bytes(c for x in range(width) for c in pixel(x, y))
                   for y in range(height))

    def chunk(kind, body):
        return (struct.pack(">I", len(body)) + kind + body
                + struct.pack(">I", zlib.crc32(kind + body) & 0xFFFFFFFF))

    header = struct.pack(">IIBBBBB", width, height, 8, 2, 0, 0, 0)
    path.write_bytes(b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", header)
                     + chunk(b"IDAT", zlib.compress(raw)) + chunk(b"IEND", b""))
    return path


def test_sample_palette_passes():
    code, out = run(SAMPLE)
    assert code == 0, out
    assert out["data"]["value_range"] >= 60
    assert set(out["data"]["closest_pair_cvd"]) == {"protanopia", "deuteranopia", "tritanopia"}


def test_red_green_at_same_value_fails_for_colour_blind_players(tmp_path):
    code, out = run(palette(tmp_path / "p.json", [
        ("bg", "#101010", "background"), ("light", "#F0F0F0", "base"),
        ("foe", "#D03030", "gameplay"), ("friend", "#4C9A2A", "gameplay")]))
    text = "\n".join(out["data"]["problems"])
    assert code == 1
    assert "under deuteranopia" in text


def test_text_may_share_an_ink_only_when_the_palette_says_so(tmp_path):
    colors = [{"name": "paper", "hex": "#F0F0F0", "role": "background"},
              {"name": "accent", "hex": "#202020", "role": "gameplay"},
              {"name": "text", "hex": "#202020", "role": "ui-text"}]
    path = tmp_path / "p.json"

    def check(**text):
        path.write_text(json.dumps({"colors": [*colors[:2], {**colors[2], **text}]}),
                        encoding="utf-8")
        return run(path)
    assert check()[0] == 1
    assert check(shares="accent")[0] == 0
    code, out = check(shares="accent", hex="#E0E0E0")
    assert code == 1 and "text vs background paper" in out["data"]["problems"][0]
    assert check(shares="paper")[0] == 2
    assert check(role="gameplay", shares="accent")[0] == 2


def test_key_colour_that_vanishes_in_grayscale_fails(tmp_path):
    code, out = run(palette(tmp_path / "p.json", [
        ("bg", "#808080", "background"), ("black", "#000000", "base"),
        ("white", "#FFFFFF", "base"), ("item", "#7F8A7F", "gameplay")]))
    assert code == 1
    assert any("vanishes in grayscale" in p for p in out["data"]["problems"])


def test_accent_overuse_in_capture_fails(tmp_path):
    pal = palette(tmp_path / "p.json", [
        ("bg", "#1B2233", "background"), ("text", "#E8E4D8", "ui-text"),
        ("goal", "#3FD3C6", "accent")])
    sparse = png(tmp_path / "a.png", 20, 20,
                 lambda x, y: (0x3F, 0xD3, 0xC6) if x < 2 and y < 2 else (0x1B, 0x22, 0x33))
    flood = png(tmp_path / "b.png", 20, 20,
                lambda x, y: (0x3F, 0xD3, 0xC6) if x < 10 else (0x1B, 0x22, 0x33))
    code, out = run(pal, "--capture", sparse, "--accent-share", "10")
    assert code == 0, out
    assert out["data"]["capture"]["accent_share_pct"] == 1.0
    code, out = run(pal, "--capture", flood, "--accent-share", "10")
    assert code == 1
    assert "accent colours cover" in out["data"]["problems"][0]


def test_bad_input_exits_2(tmp_path):
    bad = tmp_path / "p.json"
    bad.write_text('{"colors": [{"hex": "#12"}, {"hex": "#000000"}]}', encoding="utf-8")
    assert run(bad)[0] == 2
    assert run(SAMPLE, "--accent-share", "5")[0] == 2
    assert run(tmp_path / "missing.json")[0] == 2
