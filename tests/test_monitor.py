"""Use and temperature of the card, read from what each system gives."""

import pytest

from forjia.envelope import EXIT_BAD_INPUT, EXIT_OK
from forjia.graphics import monitor, readings
from forjia.proc import ProcResult


@pytest.fixture
def says(monkeypatch):
    def program(text, code=0):
        monkeypatch.setattr(readings, "which", lambda name: name)
        monkeypatch.setattr(readings, "run", lambda args, **_: ProcResult(args, code, text, ""))
    return program


def test_nvidia_smi_and_what_a_card_does_not_measure(says):
    says("A card, 610.10, 41, 1024, 8192, 66, [N/A]\n")
    assert readings.nvidia() == [{"name": "A card", "driver": "610.10", "gpu_percent": 41,
                                  "vram_used_mb": 1024, "vram_total_mb": 8192, "celsius": 66,
                                  "watts": None}]
    says("NVIDIA-SMI has failed because it couldn't communicate with the driver", 9)
    assert readings.nvidia() == []


def test_the_files_of_the_amd_driver(tmp_path):
    device = tmp_path / "card1" / "device"
    sensor = device / "hwmon" / "hwmon3"
    sensor.mkdir(parents=True)
    (tmp_path / "card0" / "device").mkdir(parents=True)  # another maker: no such files
    for path, text in ((device / "gpu_busy_percent", "37"),
                       (device / "mem_info_vram_used", str(512 * 1024**2)),
                       (device / "mem_info_vram_total", str(4096 * 1024**2)),
                       (sensor / "temp1_input", "71000"), (sensor / "power1_average", "45000000")):
        path.write_text(text + "\n")
    [card] = readings.linux_drm(tmp_path)
    assert (card["gpu_percent"], card["vram_used_mb"], card["vram_total_mb"], card["celsius"],
            card["watts"]) == (37, 512, 4096, 71, 45)


def test_macos_and_windows(says):
    says('"PerformanceStatistics" = {"In use system memory"=104857600,"Device Utilization %"=12}')
    assert (readings.macos()[0]["gpu_percent"], readings.macos()[0]["vram_used_mb"]) == (12, 100)
    says('{"memory":209715200,"busy":130}')
    assert (readings.windows()[0]["gpu_percent"], readings.windows()[0]["vram_used_mb"]) \
        == (100, 200)
    says("")
    assert readings.windows() == [] and readings.macos() == []


def test_a_hot_or_full_card_is_said(monkeypatch, forjia):
    card = {"name": "a card", "driver": "1", "gpu_percent": 50, "vram_used_mb": 7900,
            "vram_total_mb": 8000, "celsius": 90, "watts": None}
    monkeypatch.setattr(readings, "cards", lambda: [card])
    code, envelope = forjia("graphics", "monitor", "--seconds", "1")
    shown = envelope["data"]["cards"][0]
    assert code == EXIT_OK and shown["celsius"] == {"average": 90, "highest": 90}
    assert shown["watts"] is None and envelope["data"]["readings"] >= 1
    assert "90 °C" in envelope["warnings"][0] and "memory full" in envelope["warnings"][1]


def test_a_computer_that_gives_no_reading_says_so(monkeypatch, forjia):
    monkeypatch.setattr(readings, "cards", list)
    code, envelope = forjia("graphics", "monitor", "--seconds", "1")
    assert code == EXIT_OK and "gives no use" in envelope["warnings"][0]
    for wrong in ("0", "601", "nan"):
        assert forjia("graphics", "monitor", "--seconds", wrong)[0] == EXIT_BAD_INPUT


def test_the_processor_and_the_memory_of_this_computer():
    before = readings.processor_times()
    assert before is None or 0 <= before[0] <= before[1]
    with monitor.Watch(0.2) as watch:
        watch._end.wait(0.5)
    assert watch.report()["ram_total_gb"]
