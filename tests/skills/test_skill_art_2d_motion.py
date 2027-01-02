"""Tests for skills/art-2d/scripts sprite_motion.py and aseprite_timing.py. The sprites are blocks
with a known mistake, so the answer can be compared with the truth."""

import json
import struct
import subprocess
import sys
import zlib
from pathlib import Path

import pytest

Image = pytest.importorskip("PIL.Image")

SCRIPTS = Path(__file__).resolve().parents[2] / "skills/art-2d/scripts"
INK = (40, 60, 90, 255)


def run(script, *args):
    done = subprocess.run([sys.executable, str(SCRIPTS / script), *map(str, args)],
                          capture_output=True, text=True, encoding="utf-8")
    assert "Traceback" not in done.stderr, done.stderr
    return done.returncode, json.loads(done.stdout)


def block(box=(4, 4, 12, 14), extra=()):
    out = Image.new("RGBA", (16, 16), (0, 0, 0, 0))
    out.paste(INK, box)
    for at, colour in extra:
        out.putpixel(at, colour)
    return out


def folder(path, *frames):
    path.mkdir()
    for i, frame in enumerate(frames):
        frame.save(path / f"walk_{i}.png")
    return path


def sheet(path, frames, **clip):
    """A sheet in one row and its JSON, as sprite_kit.py writes them."""
    w, h = frames[0].size
    out = Image.new("RGBA", (w * len(frames), h), (0, 0, 0, 0))
    for i, frame in enumerate(frames):
        out.paste(frame, (i * w, 0))
    out.save(path / "a.png")
    names = [f"a_{i}" for i in range(len(frames))]
    (path / "a.json").write_text(json.dumps({
        "frames": {n: {"frame": {"x": i * w, "y": 0, "w": w, "h": h}}
                   for i, n in enumerate(names)},
        "clips": {"walk": {"frames": names, "fps": 10, "loop": True, **clip}},
        "meta": {"image": "a.png"}}), encoding="utf-8")
    return path / "a.json"


# ---------------------------------------------------------------- specks

def test_a_loose_pixel_and_a_pinhole_are_found_where_they_are(tmp_path):
    clear = (0, 0, 0, 0)
    bad = block(extra=[((1, 2), INK), ((7, 8), clear)])
    path = folder(tmp_path / "f", block(), bad)
    code, out = run("sprite_motion.py", "specks", path)
    assert code == 1 and not out["ok"]
    assert out["data"]["specks"] == {"walk_1": [
        {"kind": "loose", "at": [1, 2], "pixels": 1}, {"kind": "hole", "at": [7, 8], "pixels": 1}]}
    assert run("sprite_motion.py", "specks", path, "--allow", 2)[0] == 0


def test_what_touches_by_a_corner_or_opens_to_the_outside_is_no_speck(tmp_path):
    clear = (0, 0, 0, 0)
    path = folder(tmp_path / "f", block(extra=[((3, 3), INK), ((4, 8), clear)]))
    assert run("sprite_motion.py", "specks", path)[0] == 0
    dot = folder(tmp_path / "dot", block((5, 5, 6, 6)))  # the whole drawing is one pixel
    assert run("sprite_motion.py", "specks", dot)[0] == 0


# ---------------------------------------------------------------- steady

def test_a_part_that_changes_is_found_and_one_that_travels_is_allowed(tmp_path):
    mark = ((6, 6), (250, 200, 20, 255))
    lower = block((4, 5, 12, 15), [((6, 7), mark[1])])
    path = folder(tmp_path / "f", block(extra=[mark]), lower)
    region = ("--clip", "walk", "--region", "3,3,10,8")
    code, out = run("sprite_motion.py", "steady", path, *region)
    assert code == 1 and out["data"]["frames"][0]["changed"] > 0
    code, out = run("sprite_motion.py", "steady", path, *region, "--move", 2)
    assert code == 0 and out["data"]["frames"][0]["moved"] == [0, 1]


def test_one_repainted_pixel_is_counted_and_shown(tmp_path):
    path = folder(tmp_path / "f", block(), block(), block(extra=[((6, 6), (250, 0, 0, 255))]))
    args = ("steady", path, "--clip", "walk", "--region", "4,4,8,8", "--move", 1)
    code, out = run("sprite_motion.py", *args, "--preview", tmp_path / "look.png")
    assert code == 1
    assert [f["changed"] for f in out["data"]["frames"]] == [0, 1]
    assert (tmp_path / "look.png").is_file()
    assert run("sprite_motion.py", *args, "--budget", 1)[0] == 0


def test_the_colour_under_clear_pixels_does_not_count(tmp_path):
    path = folder(tmp_path / "f", block(), block(extra=[((1, 1), (255, 0, 0, 0))]))
    ask = ("steady", path, "--clip", "walk", "--region", "0,0,16,16")
    assert run("sprite_motion.py", *ask)[0] == 0


# ---------------------------------------------------------------- feet

def test_a_planted_foot_passes_at_its_speed_and_slides_at_another(tmp_path):
    # back 2 px every 0.1 s, over the end of the loop too
    path = sheet(tmp_path, [block()] * 5, contacts={"foot": [8, 6, None, 12, 10]})
    assert run("sprite_motion.py", "feet", path, "--clip", "walk", "--speed", 20)[0] == 0
    code, out = run("sprite_motion.py", "feet", path, "--clip", "walk", "--speed", 40)
    assert code == 1
    assert out["data"]["slip"] == {"foot": 6.0}  # 2 px in each of three steps
    assert out["data"]["fits_speed"] == 20 and out["data"]["fps_for_speed"] == 20


def test_uneven_steps_fit_no_speed_unless_the_times_are_uneven_too(tmp_path):
    feet = ("--foot", "near=12,6,4,-")
    ask = ("feet", "--clip", "walk", "--speed", 20)
    path = sheet(tmp_path, [block()] * 4)
    code, out = run("sprite_motion.py", *ask, path, *feet)
    assert code == 1 and "no speed fits" in out["next"]
    path = sheet(tmp_path, [block()] * 4, holds=[3, 1, 1, 1])
    assert run("sprite_motion.py", *ask, path, *feet)[0] == 0


def test_without_places_it_lists_what_touches_the_ground(tmp_path):
    path = sheet(tmp_path, [block(), block((4, 4, 12, 12), [((5, 13), INK), ((9, 13), INK)])])
    code, out = run("sprite_motion.py", "feet", path, "--clip", "walk", "--speed", 20)
    assert code == 1 and out["data"]["ground_row"] == 13
    assert out["data"]["touching"] == {"a_0": [[4, 11]], "a_1": [[5, 5], [9, 9]]}


@pytest.mark.parametrize("rig, clip", [("biped", "walk"), ("biped", "run"),
                                       ("quadruped", "walk"), ("quadruped", "run")])
def test_the_ready_strides_have_a_speed_at_which_no_foot_slides(tmp_path, rig, clip):
    spec = tmp_path / "a.kit.json"
    run("sprite_kit.py", "recipe", rig, "--out", spec)
    assert run("sprite_kit.py", "build", spec, "--out", tmp_path / "out", "--name", "a")[0] == 0
    ask = ("feet", tmp_path / "out/a.json", "--clip", clip, "--speed")
    fits = run("sprite_motion.py", *ask, 1)[1]["data"]["fits_speed"]
    code, out = run("sprite_motion.py", *ask, fits)
    assert code == 0 and fits > 0, out


@pytest.mark.parametrize("args", [
    ("steady", "--clip", "walk", "--region", "0,0,99,4"), ("steady", "--clip", "no", "--region",
                                                           "0,0,4,4"),
    ("feet", "--clip", "walk", "--speed", 20, "--foot", "near=1,2,3"),
    ("feet", "--clip", "walk", "--speed", 20, "--foot", "near=1,-")])
def test_bad_questions_are_refused(tmp_path, args):
    code, out = run("sprite_motion.py", *args, sheet(tmp_path, [block()] * 2))
    assert code == 2 and not out["ok"]


# ---------------------------------------------------------------- Aseprite

def ase(times, tags, size=(16, 16)):
    """The bytes of an Aseprite file with empty frames, after its published format."""
    body = b"".join(struct.pack("<HHBH10x", a, b, way, repeat)
                    + struct.pack("<H", len(name.encode())) + name.encode()
                    for name, a, b, way, repeat in tags)
    chunk = struct.pack("<H8x", len(tags)) + body
    chunk = struct.pack("<IH", len(chunk) + 6, 0x2018) + chunk
    frames = b""
    for i, ms in enumerate(times):
        inside = chunk if i == 0 else b""
        frames += struct.pack("<IHHH2xI", 16 + len(inside), 0xF1FA, i == 0, ms, i == 0) + inside
    head = struct.pack("<IHHHHHIH", 128 + len(frames), 0xA5E0, len(times), *size, 32, 1, 100)
    return head.ljust(128, b"\0") + frames


def png(path, width, height):
    def part(kind, data):
        check = zlib.crc32(kind + data)
        return struct.pack(">I", len(data)) + kind + data + struct.pack(">I", check)
    path.write_bytes(b"\x89PNG\r\n\x1a\n" + part(b"IHDR", struct.pack(">IIBBBBB", width, height, 8,
                                                                       6, 0, 0, 0))
                     + part(b"IDAT", zlib.compress((b"\0" + bytes(4 * width)) * height))
                     + part(b"IEND", b""))
    return path


def test_times_and_tags_of_an_aseprite_file_are_kept(tmp_path):
    source, out = tmp_path / "art.aseprite", tmp_path / "a.json"
    source.write_bytes(ase([100, 50, 150, 0], [
        ("go", 0, 2, 0, 0), ("back", 1, 2, 1, 2), ("sway", 0, 2, 2, 0), ("twice", 0, 2, 2, 2)]))
    code, said = run("aseprite_timing.py", source, "--sheet", png(tmp_path / "a.png", 32, 32),
                     "--out", out)
    assert code == 0, said
    info = json.loads(out.read_text(encoding="utf-8"))
    assert info["frames"]["a_3"]["frame"] == {"x": 16, "y": 16, "w": 16, "h": 16}
    clips = {n: ([int(f[2:]) for f in c["frames"]], c["ms"], c["loop"])
             for n, c in info["clips"].items()}
    assert clips == {"go": ([0, 1, 2], [100, 50, 150], True),
                     "back": ([2, 1, 2, 1], [150, 50, 150, 50], False),
                     "sway": ([0, 1, 2, 1], [100, 50, 150, 50], True),
                     "twice": ([0, 1, 2, 1, 0], [100, 50, 150, 50, 100], False)}
    for clip in info["clips"].values():
        assert [1000 * h / clip["fps"] for h in clip["holds"]] == clip["ms"]


@pytest.mark.parametrize("by_name", [True, False])
def test_an_export_keeps_its_times_and_the_place_of_trimmed_frames(tmp_path, by_name):
    png(tmp_path / "art.png", 20, 8)
    frames = [{"filename": f"x {i}", "frame": {"x": 10 * i, "y": 0, "w": 10, "h": 8},
               "rotated": False, "trimmed": True, "duration": ms,
               "spriteSourceSize": {"x": 3, "y": 4, "w": 10, "h": 8},
               "sourceSize": {"w": 16, "h": 16}} for i, ms in enumerate((80, 120))]
    source = tmp_path / "export.json"
    source.write_text(json.dumps({
        "frames": {f["filename"]: f for f in frames} if by_name else frames,
        "meta": {"image": "art.png", "size": {"w": 20, "h": 8}}}), encoding="utf-8")
    assert run("aseprite_timing.py", source, "--out", tmp_path / "a.json")[0] == 0
    info = json.loads((tmp_path / "a.json").read_text(encoding="utf-8"))
    assert info["clips"]["a"]["ms"] == [80, 120] and info["clips"]["a"]["holds"] == [2, 3]
    assert info["frames"]["a_1"]["spriteSourceSize"]["x"] == 3
    assert run("sprite_motion.py", "specks", tmp_path / "a.json")[0] == 0


def test_a_damaged_or_wrong_file_is_refused_and_nothing_is_written(tmp_path):
    sheet_png, out = png(tmp_path / "a.png", 32, 16), tmp_path / "a.json"
    good = ase([100, 100], [("go", 0, 1, 0, 0)])
    for data in (good[:-5], good[:60], b"no", b"", ase([100], [("go", 0, 4, 0, 0)]),
                 ase([100] * 3, []), ase([100, 100], [("go", 0, 0, 0, 0), ("go", 1, 1, 0, 0)])):
        (tmp_path / "art.ase").write_bytes(data)
        code, said = run("aseprite_timing.py", tmp_path / "art.ase", "--sheet", sheet_png,
                         "--out", out)
        assert code == 2 and not said["ok"] and not out.exists()
