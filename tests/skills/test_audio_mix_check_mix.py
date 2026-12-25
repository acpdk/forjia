import json
import subprocess
import sys
import wave
from pathlib import Path

SCRIPT = (Path(__file__).resolve().parents[2] / "skills" / "audio-mix" / "scripts"
          / "check_mix.py")


def run(*args, stdin=None):
    result = subprocess.run([sys.executable, str(SCRIPT), *map(str, args), "--json"],
                            capture_output=True, text=True, input=stdin, check=False)
    return result.returncode, json.loads(result.stdout)


def report(tmp_path, path, lufs=-24.0, peak=-2.0, lra=12.0):
    envelope = {"ok": True, "summary": "", "warnings": [], "next": None,
                "data": {"files": [{"path": str(path), "integrated_lufs": lufs,
                                    "true_peak_dbtp": peak, "loudness_range_lu": lra}]}}
    out = tmp_path / "report.json"
    out.write_text(json.dumps(envelope), encoding="utf-8")
    return out


def short_wav(tmp_path):
    path = tmp_path / "capture.wav"
    with wave.open(str(path), "wb") as handle:
        handle.setnchannels(1)
        handle.setsampwidth(2)
        handle.setframerate(8000)
        handle.writeframes(b"\x00\x00" * 8000)
    return path


def test_passes_with_declared_length(tmp_path):
    code, out = run(report(tmp_path, tmp_path / "capture.ogg"), "--minutes", "31")
    assert code == 0, out


def test_short_wav_and_bad_values_fail(tmp_path):
    path = report(tmp_path, short_wav(tmp_path), lufs=-15.0, peak=0.2, lra=25.0)
    code, out = run(path, "--platform", "console")
    text = "\n".join(out["data"]["problems"])
    assert code == 1
    for expected in ("-15.0 LUFS", "true peak", "loudness range 25.0", "capture is 0.0 min"):
        assert expected in text, expected


def test_mobile_target_and_stdin(tmp_path):
    path = report(tmp_path, tmp_path / "c.ogg", lufs=-18.5)
    code, _ = run("-", "--platform", "mobile", "--minutes", "40",
                  stdin=path.read_text(encoding="utf-8"))
    assert code == 0


def test_bad_report_exits_2(tmp_path):
    bad = tmp_path / "r.json"
    bad.write_text('{"data": {}}', encoding="utf-8")
    assert run(bad)[0] == 2


def test_a_game_shorter_than_the_capture_is_measured_whole(tmp_path):
    path = report(tmp_path, tmp_path / "sound-1.webm")
    code, out = run(path, "--minutes", "9")
    assert code == 1 and "--whole-game" in out["data"]["problems"][0]
    assert run(path, "--minutes", "9", "--whole-game")[0] == 0
    assert run(path, "--whole-game")[0] == 1  # its length is still said
