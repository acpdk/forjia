import math
import struct
import wave
import zlib

from forjia.assets import png, wav


def make_png(path, width, height, color_type=6):
    def chunk(kind, data):
        body = kind + data
        return struct.pack(">I", len(data)) + body + struct.pack(">I", zlib.crc32(body))

    channels = {0: 1, 2: 3, 6: 4}[color_type]
    raw = b"".join(b"\x00" + b"\x80" * width * channels for _ in range(height))
    ihdr = struct.pack(">IIBBBBB", width, height, 8, color_type, 0, 0, 0)
    path.write_bytes(b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", ihdr)
                     + chunk(b"IDAT", zlib.compress(raw)) + chunk(b"IEND", b""))
    return path


def make_wav(path, rate=48000, seconds=0.5, amplitude=0.5):
    frames = int(rate * seconds)
    with wave.open(str(path), "wb") as handle:
        handle.setnchannels(1)
        handle.setsampwidth(2)
        handle.setframerate(rate)
        samples = (int(amplitude * 32767 * math.sin(2 * math.pi * 440 * i / rate))
                   for i in range(frames))
        handle.writeframes(b"".join(struct.pack("<h", s) for s in samples))
    return path


def test_png_header_and_power_of_two(tmp_path):
    report = png.analyse(make_png(tmp_path / "a.png", 256, 128))
    assert (report["width"], report["height"], report["channels"]) == (256, 128, 4)
    assert report["warnings"] == []
    odd = png.analyse(make_png(tmp_path / "b.png", 300, 200, color_type=2))
    assert odd["color"] == "rgb"
    assert "power of two" in odd["warnings"][0]


def test_wav_rate_duration_and_peak(tmp_path):
    report = wav.analyse(make_wav(tmp_path / "tone.wav"))
    assert report["sample_rate"] == 48000
    assert report["duration_s"] == 0.5
    assert -6.5 < report["peak_dbfs"] < -5.5
    assert report["warnings"] == []


def test_wav_warns_on_odd_rate_and_clipping(tmp_path):
    report = wav.analyse(make_wav(tmp_path / "loud.wav", rate=22050, amplitude=1.0))
    joined = " ".join(report["warnings"])
    assert "22050" in joined
    assert "clipping" in joined


def test_asset_check_folder(tmp_path, forjia):
    make_png(tmp_path / "ok.png", 64, 64)
    make_wav(tmp_path / "ok.wav")
    code, envelope = forjia("asset", "check", str(tmp_path))
    assert code == 0
    assert len(envelope["data"]["assets"]) == 2


def test_texture_gate_fails_on_non_power_of_two(tmp_path, forjia):
    make_png(tmp_path / "odd.png", 300, 200)
    code, envelope = forjia("review", "texture", str(tmp_path))
    assert code == 1
    assert "not a power of two" in envelope["data"]["problems"][0]


def make_hdr(path, width, height, resolution=None, fmt=b"32-bit_rle_rgbe"):
    """A Radiance HDR as Poly Haven ships it: header, blank line, resolution, flat RGBE pixels."""
    head = b"#?RADIANCE\n# Made with a test\n"
    head += (b"FORMAT=" + fmt + b"\n" if fmt else b"") + b"EXPOSURE=1.0\n\n"
    head += resolution or f"-Y {height} +X {width}\n".encode()
    path.write_bytes(head + b"\x80\x80\x80\x81" * width * height)
    return path


def test_hdr_panorama_is_checked_without_ffprobe(tmp_path, forjia, monkeypatch):
    monkeypatch.setenv("PATH", "")  # no ffprobe: the HDR reader is native
    make_hdr(tmp_path / "sky.hdr", 64, 32)
    code, envelope = forjia("asset", "check", str(tmp_path / "sky.hdr"))
    assert code == 0, envelope
    sky = envelope["data"]["assets"][0]
    assert (sky["kind"], sky["hdr"], sky["width"], sky["height"]) == ("texture", True, 64, 32)
    assert sky["color"] == "rgbe" and sky["warnings"] == []
    assert sky["memory_mb_uncompressed"] == round(64 * 32 * 8 * 4 / 3 / 1024**2, 2)
    code, envelope = forjia("asset", "check", str(tmp_path))  # a folder scan finds it too
    assert code == 0 and len(envelope["data"]["assets"]) == 1


def test_hdr_warnings_and_bad_files(tmp_path, forjia):
    from forjia.assets import hdr

    odd = hdr.analyse(make_hdr(tmp_path / "odd.hdr", 30, 20, fmt=None))
    assert any("not 2:1" in w for w in odd["warnings"])
    assert any("no FORMAT line" in w for w in odd["warnings"])
    turned = hdr.analyse(make_hdr(tmp_path / "turned.hdr", 0, 0, resolution=b"+X 40 -Y 20\n"))
    assert (turned["width"], turned["height"]) == (40, 20)
    (tmp_path / "fake.hdr").write_bytes(b"not an hdr")
    code, envelope = forjia("asset", "check", str(tmp_path / "fake.hdr"))
    assert code == 1 and "not a Radiance HDR" in envelope["data"]["problems"][0]
