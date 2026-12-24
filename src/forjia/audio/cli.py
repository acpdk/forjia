"""CLI for audio report and normalize."""

from __future__ import annotations

from forjia.audio.loudness import report
from forjia.audio.normalize import normalize
from forjia.cli_common import group, leaf

DEFAULT_TARGET_LUFS = -16.0
DEFAULT_PEAK_DBTP = -1.0


def register(sub) -> None:
    audio = group(sub, "audio", "Measure and normalise loudness (needs ffmpeg).")
    parser = leaf(audio, "report", "Integrated loudness, true peak and loudness range per file.",
                  lambda a: report(a.paths))
    parser.add_argument("paths", nargs="+")
    parser = leaf(audio, "normalize", "To a loudness, or to a peak for short sounds, trimming "
                  "edge silence.", lambda a: normalize(a.input, a.target, a.peak, a.out,
                                                       not a.no_trim, a.dry_run, a.to_peak),
                  dry_run=True)
    parser.add_argument("input")
    level = parser.add_mutually_exclusive_group()
    level.add_argument("--target", type=float, default=DEFAULT_TARGET_LUFS, help="LUFS")
    level.add_argument("--to-peak", type=float, metavar="DBTP",
                       help="bring the true peak here instead, with one gain: for sounds too short "
                            "to have a loudness")
    parser.add_argument("--peak", type=float, default=DEFAULT_PEAK_DBTP, help="dBTP ceiling")
    parser.add_argument("--out", required=True, action="append",
                        help="output file; extension picks the format; repeat it for the same "
                             "sound in several formats")
    parser.add_argument("--no-trim", action="store_true", help="keep leading/trailing silence")
