"""Tests for skills/art-2d/scripts cut_out.py and read_pixels.py: a generated picture is made here
from a known figure, so the result can be compared with the truth."""

import json
import random
import subprocess
import sys
from pathlib import Path

import pytest

Image = pytest.importorskip("PIL.Image")
ImageDraw = pytest.importorskip("PIL.ImageDraw")
ImageFilter = pytest.importorskip("PIL.ImageFilter")

SCRIPTS = Path(__file__).resolve().parents[2] / "skills/art-2d/scripts"
MAGENTA, GREEN, WHITE = (250, 4, 247), (6, 248, 9), (250, 250, 250)


def run(script, *args):
    done = subprocess.run([sys.executable, str(SCRIPTS / script), *map(str, args)],
                          capture_output=True, text=True, encoding="utf-8")
    assert "Traceback" not in done.stderr, done.stderr
    return done.returncode, json.loads(done.stdout)


def smooth_figure(fill, line, hole=True):
    """A ring with an outline and a thin arm, drawn at four times its size for soft edges."""
    big = Image.new("RGBA", (800, 800), (*line, 0))
    draw = ImageDraw.Draw(big)
    draw.ellipse((180, 180, 620, 620), fill=(*line, 255))
    draw.ellipse((196, 196, 604, 604), fill=(*fill, 255))
    draw.line((400, 260, 740, 100), fill=(*line, 255), width=16)
    if hole:
        draw.ellipse((340, 340, 460, 460), fill=(0, 0, 0, 0))
    return big.resize((200, 200), Image.Resampling.BOX)


def on(ground, figure):
    out = Image.new("RGBA", figure.size, (*ground, 255))
    out.alpha_composite(figure)
    return out


def off(a, b, limit):
    return sum(max(abs(p[c] - q[c]) for c in range(3)) > limit
               for p, q in zip(a.get_flattened_data(), b.get_flattened_data()))


def pixel_figure(seed=1):
    """A sprite with an outline, three tones and a two-pixel eye. Noise, not a design."""
    rnd = random.Random(seed)
    sprite = Image.new("RGBA", (18, 26), (0, 0, 0, 0))
    tones = [(196, 120, 60), (150, 84, 48), (232, 180, 110)]
    for y in range(26):
        half = 4 + (y * 5) % 6 if y < 20 else 3
        for x in range(9 - half, 9 + half):
            edge = x in (9 - half, 8 + half) or y in (0, 25)
            sprite.putpixel((x, y), (*((28, 20, 30) if edge else rnd.choice(tones)), 255))
    for y in (8, 9):
        sprite.putpixel((10, y), (40, 90, 200, 255))
    return sprite.crop(sprite.getchannel("A").getbbox())


def painted(sprite, cell, ground=MAGENTA, seed=1):
    """What an image model gives: uneven squares, soft edges and noise."""
    rnd = random.Random(seed)
    xs = [round(40 + i * cell + rnd.gauss(0, 0.05 * cell)) for i in range(sprite.width + 1)]
    ys = [round(40 + i * cell + rnd.gauss(0, 0.05 * cell)) for i in range(sprite.height + 1)]
    out = Image.new("RGB", (xs[-1] + 40, ys[-1] + 40), ground)
    for y in range(sprite.height):
        for x in range(sprite.width):
            pixel = sprite.getpixel((x, y))
            if pixel[3]:
                out.paste(pixel[:3], (xs[x], ys[y], xs[x + 1], ys[y + 1]))
    out = out.filter(ImageFilter.GaussianBlur(0.08 * cell))
    return Image.frombytes("RGB", out.size, bytes(
        min(255, max(0, round(v + rnd.gauss(0, 3)))) for v in out.tobytes()))


def cells_wrong(a, b):
    assert a.size == b.size
    return sum((p[3] > 0) != (q[3] > 0) or (q[3] > 0 and max(
        abs(p[c] - q[c]) for c in range(3)) > 24)
        for p, q in zip(a.get_flattened_data(), b.get_flattened_data()))


@pytest.mark.parametrize("fill, line, ground", [
    ((150, 100, 60), (30, 20, 25), MAGENTA),
    ((240, 240, 235), (240, 240, 235), GREEN),
    ((140, 60, 170), (50, 20, 70), GREEN)])
def test_a_cut_figure_has_no_rim_on_any_ground(tmp_path, fill, line, ground):
    figure = smooth_figure(fill, line)
    on(ground, figure).convert("RGB").save(tmp_path / "in.png")
    code, said = run("cut_out.py", tmp_path / "in.png", "--out", tmp_path / "out.png",
                     "--preview", tmp_path / "look.png")
    assert code == 0 and not said["warnings"], said
    with Image.open(tmp_path / "out.png") as cut, Image.open(tmp_path / "look.png") as look:
        assert cut.getpixel((100, 100))[3] == 0  # the hole is open
        for back in ((20, 20, 20), (128, 128, 128), (250, 250, 250)):
            assert off(on(back, cut), on(back, figure), 40) < 20
        assert look.size == (600, 200)


def test_white_inside_the_figure_stays_on_a_white_background(tmp_path):
    figure = smooth_figure((250, 250, 250), (30, 20, 25), hole=False)
    on(WHITE, figure).save(tmp_path / "in.png")
    code, said = run("cut_out.py", tmp_path / "in.png", "--out", tmp_path / "out.png")
    assert code == 0 and "weak background" in " ".join(said["warnings"])
    with Image.open(tmp_path / "out.png") as cut:
        assert cut.getpixel((100, 120)) == (250, 250, 250, 255)
        assert cut.getpixel((5, 5))[3] == 0


def test_cut_out_warns_about_the_colour_and_the_edge(tmp_path):
    figure = on(MAGENTA, smooth_figure((170, 60, 175), (50, 20, 70)))
    figure.crop((60, 0, 200, 200)).save(tmp_path / "in.png")
    code, said = run("cut_out.py", tmp_path / "in.png", "--out", tmp_path / "out.png")
    text = " ".join(said["warnings"])
    assert code == 0 and "does not wear" in text and "touches the edge" in text


def test_cut_out_refuses_what_it_cannot_cut(tmp_path):
    source, out = tmp_path / "in.png", tmp_path / "out.png"
    stripes = Image.new("RGB", (100, 100))
    for x in range(100):
        stripes.paste((x * 2, 255 - x * 2, x), (x, 0, x + 1, 100))
    figure = smooth_figure((150, 100, 60), (30, 20, 25))
    for picture, reason in ((stripes, "no flat background"), (figure, "already transparent"),
                            (Image.new("RGB", (100, 100), MAGENTA), "nothing is left")):
        picture.save(source)
        code, said = run("cut_out.py", source, "--out", out)
        assert code == 2 and reason in said["summary"] and not out.exists()
    on(MAGENTA, figure).save(source)
    before = source.read_bytes()
    assert run("cut_out.py", source, "--out", source)[0] == 2
    assert run("cut_out.py", source, "--out", tmp_path / "out.jpg")[0] == 2
    assert run("cut_out.py", source, "--out", out, "--key", "pink")[0] == 2
    assert run("cut_out.py", source, "--out", out, "--dry-run")[0] == 0
    assert source.read_bytes() == before and not out.exists()


@pytest.mark.parametrize("cell", [4.4, 6.6, 9, 11.3, 20])
def test_painted_squares_come_back_as_the_same_sprite(tmp_path, cell):
    sprite = pixel_figure()
    painted(sprite, cell).save(tmp_path / "in.png")
    code, said = run("read_pixels.py", tmp_path / "in.png", "--out", tmp_path / "out.png")
    assert code == 0 and not said["data"]["doubtful"], said
    with Image.open(tmp_path / "out.png") as got:
        assert cells_wrong(got, sprite) <= 0.02 * sprite.width * sprite.height
        assert set(got.getchannel("A").get_flattened_data()) == {0, 255}
        assert any(p[2] > 150 and p[0] < 90 for p in got.get_flattened_data())  # the rare eye


def test_two_dark_materials_of_another_hue_stay_two():
    sys.path.insert(0, str(SCRIPTS))
    try:
        import read_pixels
    finally:
        sys.path.remove(str(SCRIPTS))
    blue, brown = (48, 46, 68), (62, 48, 44)
    many = [(v, v - 6, v - 10) for v in range(90, 250, 4)]
    final = read_pixels.fewer_colours([[blue, brown, *many]], 16)
    assert final[blue][2] > final[blue][0] and final[brown][0] > final[brown][2]
    assert len(set(final.values())) <= 16


def test_a_transparent_picture_and_the_colours_of_the_game(tmp_path):
    sprite = pixel_figure()
    big = sprite.resize((sprite.width * 8, sprite.height * 8), Image.Resampling.NEAREST)
    canvas = Image.new("RGBA", (big.width + 60, big.height + 60), (0, 0, 0, 0))
    canvas.paste(big, (30, 30))
    canvas.save(tmp_path / "in.png")
    code, said = run("read_pixels.py", tmp_path / "in.png", "--out", tmp_path / "out.png",
                     "--palette", "#1c141e #c4783c #285ac8")
    assert code == 0 and said["data"]["key"] == "transparent"
    with Image.open(tmp_path / "out.png") as got:
        assert got.size == sprite.size
        assert {p[:3] for p in got.get_flattened_data() if p[3]} == {
            (0x1c, 0x14, 0x1e), (0xc4, 0x78, 0x3c), (0x28, 0x5a, 0xc8)}


def test_a_whole_scene_is_refused_and_not_cut(tmp_path):
    """The sky of a scene is one flat colour too: it must not go as background without a word."""
    sprite, sky, soil = pixel_figure(), (120, 170, 230), (90, 60, 40)
    scene = Image.new("RGB", (60, 40), sky)
    scene.paste(soil, (0, 34, 60, 40))
    scene.paste(sprite, (20, 8), sprite)
    scene.resize((540, 360), Image.Resampling.NEAREST).save(tmp_path / "in.png")
    out = tmp_path / "out.png"
    code, said = run("read_pixels.py", tmp_path / "in.png", "--out", out)
    assert code == 2 and "whole scene" in said["summary"] and not out.exists()
    code, said = run("read_pixels.py", tmp_path / "in.png", "--out", out, "--key", "#78aae6")
    assert code == 0 and "of the border is not #78aae6" in " ".join(said["warnings"])


def test_a_figure_cut_by_the_edge_is_read_with_a_warning(tmp_path):
    whole = painted(pixel_figure(), 9)
    whole.crop((0, 0, whole.width, whole.height - 60)).save(tmp_path / "in.png")
    code, said = run("read_pixels.py", tmp_path / "in.png", "--out", tmp_path / "out.png")
    assert code == 0 and "touches the edge" in " ".join(said["warnings"])


def test_a_smooth_picture_is_not_taken_for_pixel_art(tmp_path):
    figure = smooth_figure((150, 100, 60), (30, 20, 25)).resize((800, 800))
    on(MAGENTA, figure).save(tmp_path / "in.png")
    code, said = run("read_pixels.py", tmp_path / "in.png", "--out", tmp_path / "out.png")
    assert code in (1, 2) and "cut_out.py" in json.dumps(said)
    assert run("read_pixels.py", tmp_path / "in.png", "--out", tmp_path / "o.png",
               "--cell", "1")[0] == 2
