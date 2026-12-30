"""What a measure means in every engine: 1 % low, bottleneck, comparison, profiles; and the video of
ForjIA Engine. The programs of the engines are replaced here."""

import json

import pytest

from forjia.engines import speed
from forjia.engines.forjia import playing, recording
from forjia.engines.forjia.game import Answer
from forjia.envelope import EXIT_BAD_INPUT, EXIT_FAILED, EXIT_OK, Envelope, failed, ok
from forjia.proc import ProcResult
from forjia_games import engine_files, fake_game, new_game


@pytest.mark.parametrize(("cpu", "gpu", "part"), [
    (12, 4, "cpu"), (4, 12, "gpu"), (10, 10.5, "both"), (None, 5, "unknown"), (5, None, "unknown")])
def test_which_part_the_other_waits_for(cpu, gpu, part):
    assert speed.bottleneck(cpu, gpu) == part


def test_the_lowest_one_per_cent_comes_from_the_slowest_frames():
    said = speed.speed("a card", 16.0, 40.0, 40.0, 3, 15)
    assert (said["fps"], said["low_1_fps"], said["hardware"]) == (62.5, 25.0, True)
    assert speed.speed("SwiftShader", 1, 1, 1, 1, 1)["hardware"] is False


def measured(work_of, card="a card", without=None):
    """A `measure` whose work depends on the pixels."""
    asked = []

    def measure(p):
        asked.append(p["resolution"])
        width, height = map(int, p["resolution"].split("x"))
        work = work_of(width * height / 1e6)
        data = {"speed": speed.speed(card, work, work, work, 1, work)}
        if without:
            data |= {"milliseconds": {"middle": work}, "milliseconds_without": without}
        return ok("done", data)
    measure.asked = asked
    return measure


def test_a_profile_gives_the_largest_resolution_that_fits_with_room_to_spare():
    measure = measured(lambda megapixels: 5 * megapixels)  # 4.6, 10.4, 18.4 and 41.5 ms
    said = speed.profile(measure, {})
    assert said.ok and said.data["profiles"] == {"30": "2560x1440", "60": "1920x1080",
                                                 "120": "1280x720"}
    assert [row["fits"] for row in said.data["measured"]] == [[30, 60, 120], [30, 60], [30], []]


def test_a_profile_stops_at_the_first_resolution_that_is_too_much():
    measure = measured(lambda megapixels: 60 * megapixels, without={"shadows": 20, "hair": 55})
    said = speed.profile(measure, {"target": 60})
    assert measure.asked == ["1280x720"] and said.data["profiles"] == {"60": None}
    assert said.data["dearest_parts"][0] == {"part": "shadows", "saves_ms": 35.3}
    assert "do not fit even at 1280x720" in said.warnings[-1]


def test_a_profile_orders_the_resolutions_it_is_given():
    measure = measured(lambda _: 1)
    speed.profile(measure, {"resolution": "1920x1080, 640x360"})
    assert measure.asked == ["640x360", "1920x1080"]


def test_software_gives_no_profile():
    said = speed.profile(measured(lambda _: 1, card="llvmpipe"), {})
    assert not said.ok and said.next == "forjia graphics test"


def test_an_engine_that_does_not_measure_says_the_steps(forjia, tmp_path):
    code, envelope = forjia("engine", "profile", "--engine", "unity", "--project", tmp_path)
    assert code == EXIT_FAILED and envelope["data"]["access"] == "manual"
    code, envelope = forjia("engine", "record", "--engine", "godot", "--project", tmp_path)
    assert code == EXIT_FAILED and "--record" in envelope["data"]["verify"]


def test_a_change_is_compared_with_the_measure_before(tmp_path):
    def now(work, **p):
        return speed.keep_and_compare(ok("done", {"speed": speed.speed(
            "a card", work, work, work, 1, work)}), {"resolution": "1x1", **p})
    kept = tmp_path / "runs" / "before.json"
    now(20, save=str(kept))
    said = now(10, baseline=str(kept))
    assert said.data["compared"]["fps"] == {"before": 50, "now": 100, "change": 50}
    assert "vram_mb" not in said.data["compared"] and not said.warnings
    assert "another card" in now(10, baseline=str(kept), resolution="2x2").warnings[0]
    kept.write_text("{}")
    with pytest.raises(Exception, match="--save"):
        now(10, baseline=str(kept))
    assert speed.keep_and_compare(failed("no"), {"save": str(kept)}).data == {}


# ------------------------------------------------------------------ ForjIA Engine

PICTURE = {"adapter": "a card", "milliseconds": {"middle": 9.0, "slowest": 11, "nothing_moved": 5},
           "milliseconds_on_card": [{"part": "all", "ms": 7.0}, {"part": "things", "ms": 4.0}],
           "milliseconds_without": {"shadows": 6.0}}
PLAY = {"adapter": "a card", "tick": 600, "pictures": 300, "late": 1,
        "draw_ms": {"middle": 8.0, "percentile_99": 19.0, "longest": 40.0},
        "rules_ms": {"middle": 0.5, "percentile_99": 1, "longest": 2}, "worst": {"tick": 9}}


@pytest.fixture
def lantern(tmp_path, monkeypatch, forjia):
    """The fake game, answering `measure`, `capture` and `listen` as the engine does."""
    fake = fake_game(tmp_path, monkeypatch)
    folder = new_game(tmp_path, engine_files(tmp_path))
    fake.answers = {"measure": lambda args: PICTURE if "--tick" in args else PLAY}
    before = fake.ask

    def ask(project, program, args, label=None):
        answer = before(project, program, args, label)
        given = fake.answers.get(args[0])
        found = given(args) if given else answer.data
        return found if isinstance(found, Answer) else Answer(True, "done", json.loads(
            json.dumps(found)))
    monkeypatch.setattr(playing, "ask", ask)
    monkeypatch.setattr(recording, "ask", ask)
    fake.op = lambda name, *args: forjia("engine", name, "--engine", "forjia", "--project", folder,
                                         *args)
    fake.folder = folder
    return fake


def test_forjia_engine_joins_the_picture_and_the_play(lantern):
    code, envelope = lantern.op("measure")
    said = envelope["data"]["speed"]
    # Two ticks of rules for each picture; the slowest one per cent takes 19 + 1 ms.
    assert code == EXIT_OK and (said["cpu_ms"], said["gpu_ms"]) == (3.0, 7.0)
    assert (said["low_1_fps"], said["work_ms"], said["bottleneck"]) == (50.0, 20.0, "gpu")
    assert envelope["data"]["play"]["worst"] == {"tick": 9}
    assert lantern.compiled == [("build", True)]


def test_too_few_pictures_for_the_slowest_one_per_cent_are_said(lantern):
    assert not lantern.op("measure")[1]["warnings"]
    lantern.answers["measure"] = lambda args: (
        PICTURE if "--tick" in args else {**PLAY, "tick": 100, "pictures": 50})
    assert "only 50 pictures" in lantern.op("measure", "--seconds", "1")[1]["warnings"][0]


def test_a_card_without_a_clock_gives_no_bottleneck(lantern):
    lantern.answers["measure"] = lambda args: (
        {**PICTURE, "milliseconds_on_card": None} if "--tick" in args else PLAY)
    said = lantern.op("measure")[1]["data"]["speed"]
    assert (said["gpu_ms"], said["bottleneck"]) == (None, "unknown")


def test_forjia_engine_profiles_through_its_measure(lantern):
    code, envelope = lantern.op("profile", "--target", "30", "--resolution", "1280x720")
    assert code == EXIT_OK and envelope["data"]["profiles"] == {"30": "1280x720"}
    assert envelope["data"]["dearest_parts"] == [{"part": "shadows", "saves_ms": 3.0}]


@pytest.fixture
def ffmpeg(monkeypatch):
    asked = []
    monkeypatch.setattr(recording, "require", lambda *_: "ffmpeg")
    monkeypatch.setattr(recording, "run",
                        lambda args, **_: asked.append(args) or ProcResult(args, 0, "", ""))
    return asked


def test_a_video_has_every_picture_and_the_sound(lantern, ffmpeg):
    (lantern.folder / "sounds.json").write_text("{}")
    lantern.asked.clear()
    code, envelope = lantern.op("record", "--seconds", "1", "--fps", "10")
    ticks = sorted(int(args[args.index("--tick") + 1]) for args in lantern.asked
                   if args[0] == "capture")
    assert code == EXIT_OK and ticks == [*range(0, 121, 12)]
    assert envelope["data"]["pictures"] == 11 and envelope["data"]["sound"] is True
    assert "libx264" in ffmpeg[0] and ffmpeg[0][-1].endswith("play.mp4")


def test_a_video_stops_at_the_first_picture_that_fails(lantern, ffmpeg):
    lantern.answers["capture"] = lambda _: Answer(False, "no", {"diagnostics": [
        {"path": "entities[0]", "message": "is wrong", "fix": "Change it."}]})
    code, envelope = lantern.op("record", "--seconds", "1")
    assert code == EXIT_FAILED and "entities[0]" in envelope["data"]["problems"][0]
    assert not ffmpeg and lantern.commands().count("capture") == 1


@pytest.mark.parametrize("args", [("--out", "a.gif"), ("--resolution", "101x100"),
                                  ("--fps", "0.5"), ("--fps", "200"), ("--seconds", "3000")])
def test_a_video_has_limits(lantern, ffmpeg, args):
    assert lantern.op("record", *args)[0] == EXIT_BAD_INPUT and not ffmpeg


def test_a_dry_run_records_nothing(lantern, ffmpeg):
    assert lantern.op("record", "--dry-run")[0] == EXIT_OK
    assert not lantern.asked and not ffmpeg
    assert isinstance(speed.profile(lambda _: Envelope(False, "no"), {}), Envelope)
