"""Tests for skills/store-listing/scripts/check_listing.py."""

import json
import struct
import subprocess
import sys
import zlib
from pathlib import Path

SKILL = Path(__file__).resolve().parents[2] / "skills/store-listing"
SCRIPT = SKILL / "scripts/check_listing.py"


def png(path: Path, width: int, height: int, alpha: bool = False, extra: bytes = b"") -> str:
    """Write a solid PNG of the given size; return its name."""
    channels, color_type = (4, 6) if alpha else (3, 2)
    row = b"\x00" + b"\x80" * (width * channels)
    raw = zlib.compress(row * height)

    def chunk(kind: bytes, data: bytes) -> bytes:
        return (struct.pack(">I", len(data)) + kind + data
                + struct.pack(">I", zlib.crc32(kind + data) & 0xFFFFFFFF))

    ihdr = struct.pack(">IIBBBBB", width, height, 8, color_type, 0, 0, 0)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", ihdr)
                     + (chunk(b"tEXt", extra) if extra else b"") + chunk(b"IDAT", raw)
                     + chunk(b"IEND", b""))
    return path.name


def jpeg(path: Path, width: int, height: int) -> None:
    """Minimal JPEG header with a SOF0 marker after fill bytes (enough for the size reader)."""
    sof = b"\xff\xc0" + struct.pack(">HBHHB", 11, 8, height, width, 1) + b"\x01\x11\x00"
    path.write_bytes(b"\xff\xd8" + b"\xff\xe0" + struct.pack(">H", 4) + b"\x00\x00"
                     + b"\xff" + sof + b"\xff\xd9")


def run(*args):
    result = subprocess.run([sys.executable, str(SCRIPT), *map(str, args)],
                            capture_output=True, text=True, encoding="utf-8")
    return result.returncode, result.stdout


def good_listing(tmp: Path) -> dict:
    png(tmp / "play/icon.png", 512, 512, alpha=True)
    png(tmp / "play/feature.png", 1024, 500)
    for i in range(3):
        png(tmp / f"play/p{i}.png", 1080, 1920)
        png(tmp / f"apple/i{i}.png", 1206, 2622)
    png(tmp / "apple/ipad.png", 2752, 2064)
    for key, (w, h) in {"header": (920, 430), "small": (462, 174), "main": (1232, 706),
                        "vertical": (748, 896)}.items():
        png(tmp / f"steam/{key}.png", w, h)
    for i in range(5):
        png(tmp / f"steam/s{i}.png", 1920, 1080)
    return {"stores": {
        "play": {"privacy_policy_url": "https://example.com/p",
                 "text": {"title": "Lantern Keeper", "short_description": "Guide the lantern.",
                          "full_description": "A calm puzzle game."},
                 "images": {"icon": "play/icon.png", "feature_graphic": "play/feature.png",
                            "phone_screenshots": [f"play/p{i}.png" for i in range(3)]}},
        "apple": {"privacy_policy_url": "https://example.com/p", "supports_ipad": True,
                  "text": {"name": "Lantern Keeper", "subtitle": "Light the city",
                           "description": "A calm puzzle game.", "keywords": "puzzle,tide"},
                  "images": {"iphone": [f"apple/i{i}.png" for i in range(3)],
                             "ipad": ["apple/ipad.png"]}},
        "steam": {"privacy_policy_url": "https://example.com/p",
                  "text": {"title": "Lantern Keeper"},
                  "images": {"header_capsule": "steam/header.png",
                             "small_capsule": "steam/small.png",
                             "main_capsule": "steam/main.png",
                             "vertical_capsule": "steam/vertical.png",
                             "screenshots": [f"steam/s{i}.png" for i in range(5)]}},
        "epic": {"privacy_policy_url": "https://example.com/p"}}}


def test_good_listing_passes(tmp_path):
    listing = tmp_path / "listing.json"
    listing.write_text(json.dumps(good_listing(tmp_path)), encoding="utf-8")
    code, out = run(listing, "--json")
    envelope = json.loads(out)
    assert code == 0, out
    assert envelope["data"]["skipped"] == ["epic"]
    assert set(envelope["data"]["stores"]) == {"play", "apple", "steam"}


def test_problems_are_reported(tmp_path):
    data = good_listing(tmp_path)
    png(tmp_path / "play/icon.png", 512, 512, alpha=False)
    png(tmp_path / "play/wide.png", 2400, 1000)
    data["stores"]["play"]["images"]["phone_screenshots"].append("play/wide.png")
    data["stores"]["play"]["text"]["title"] = "BEST FREE LANTERN GAME EVER MADE 2026"
    data["stores"]["apple"]["text"]["keywords"] = "ab," + "é" * 60
    png(tmp_path / "apple/bad.png", 1080, 1920)
    data["stores"]["apple"]["images"]["iphone"].append("apple/bad.png")
    data["stores"]["steam"]["images"]["screenshots"] = ["steam/s0.png"]
    del data["stores"]["steam"]["privacy_policy_url"]
    listing = tmp_path / "listing.json"
    listing.write_text(json.dumps(data), encoding="utf-8")
    code, out = run(listing, "--json")
    envelope = json.loads(out)
    problems = "\n".join(envelope["data"]["problems"])
    warnings = "\n".join(envelope["warnings"])
    assert code == 1
    assert "play.icon: must be a 32-bit PNG with alpha" in problems
    assert "long side is more than 2.3 times" in problems
    assert "play.title: 37 characters (max 30)" in problems
    assert "apple.keywords: 123 bytes (max 100)" in problems
    assert "too short" in problems and "ab" in problems
    assert "apple.iphone: bad.png is 1080x1920" in problems.replace("apple/", "")
    assert "steam.screenshots: 1 (at least 5)" in problems
    assert "steam.privacy_policy_url: missing" in warnings
    assert "ranking, price or promotion word" in warnings
    assert "written in capitals" in warnings


def test_jpeg_size_and_store_filter(tmp_path):
    data = good_listing(tmp_path)
    jpeg(tmp_path / "play/feature.jpg", 1024, 500)
    data["stores"]["play"]["images"]["feature_graphic"] = "play/feature.jpg"
    data["stores"]["apple"]["images"]["iphone"] = []
    listing = tmp_path / "listing.json"
    listing.write_text(json.dumps(data), encoding="utf-8")
    code, out = run(listing, "--json", "--store", "play")
    assert code == 0, out
    code, out = run(listing, "--json", "--store", "apple")
    assert code == 1
    assert "apple.iphone: at least 1 screenshot required" in out


def test_tall_phone_capture_and_65_inch_iphone_pass(tmp_path):
    data = good_listing(tmp_path)
    png(tmp_path / "play/tall.png", 1080, 2400)
    data["stores"]["play"]["images"]["phone_screenshots"].append("play/tall.png")
    png(tmp_path / "apple/i65.png", 1284, 2778)
    data["stores"]["apple"]["images"]["iphone_65"] = ["apple/i65.png"]
    listing = tmp_path / "listing.json"
    listing.write_text(json.dumps(data), encoding="utf-8")
    code, out = run(listing, "--json")
    assert code == 0, out


def test_text_chunk_mentioning_trns_is_not_alpha(tmp_path):
    data = good_listing(tmp_path)
    png(tmp_path / "play/feature.png", 1024, 500, extra=b"Comment\x00has tRNS in it")
    listing = tmp_path / "listing.json"
    listing.write_text(json.dumps(data), encoding="utf-8")
    code, out = run(listing, "--json", "--store", "play")
    assert code == 0, out


def test_bad_input(tmp_path):
    listing = tmp_path / "listing.json"
    listing.write_text("{}", encoding="utf-8")
    code, out = run(listing, "--json")
    assert code == 2
    assert "no \"stores\" object" in json.loads(out)["summary"]
    code, _ = run(tmp_path / "missing.json")
    assert code == 2
    for bad in ({"play": "text"}, {"apple": {"text": {"keywords": 5}}},
                {"play": {"images": {"phone_screenshots": "play/p0.png"}}}):
        listing.write_text(json.dumps({"stores": bad}), encoding="utf-8")
        code, out = run(listing, "--json")
        assert code == 2, out


def test_cut_off_png_is_a_problem_not_a_crash(tmp_path):
    data = good_listing(tmp_path)
    (tmp_path / "play/feature.png").write_bytes(b"\x89PNG\r\n\x1a\n\x00\x00")
    listing = tmp_path / "listing.json"
    listing.write_text(json.dumps(data), encoding="utf-8")
    code, out = run(listing, "--json", "--store", "play")
    assert code == 1
    assert "is not a PNG or JPEG" in out


def test_template_is_valid_json():
    data = json.loads((SKILL / "assets/listing.json").read_text(encoding="utf-8"))
    assert {"play", "apple", "steam"} <= set(data["stores"])
