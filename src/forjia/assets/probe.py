"""Other media formats through ffprobe, when it is installed."""

from __future__ import annotations

import json
from pathlib import Path

from forjia.env.tools import require
from forjia.proc import run

FFPROBE_TIMEOUT_S = 30


def analyse(path: Path) -> dict:
    ffprobe = require("ffprobe", f"inspect {path.suffix} files")
    result = run([ffprobe, "-v", "error", "-show_streams", "-show_format", "-of", "json",
                  str(path)], timeout=FFPROBE_TIMEOUT_S)
    if not result.ok:
        return {"kind": "unknown", "warnings": [f"ffprobe could not read the file: "
                                                f"{result.stderr.strip()[:200]}"]}
    info = json.loads(result.stdout or "{}")
    streams = info.get("streams", [])
    audio = next((s for s in streams if s.get("codec_type") == "audio"), None)
    video = next((s for s in streams if s.get("codec_type") == "video"), None)
    duration = float(info.get("format", {}).get("duration", 0) or 0)
    if audio and not video:
        return {"kind": "audio", "format": audio.get("codec_name"),
                "sample_rate": int(audio.get("sample_rate", 0) or 0),
                "channels": audio.get("channels"), "duration_s": round(duration, 3),
                "warnings": []}
    if video:
        return {"kind": "video" if duration else "texture", "format": video.get("codec_name"),
                "width": video.get("width"), "height": video.get("height"),
                "duration_s": round(duration, 3), "warnings": []}
    return {"kind": "unknown", "format": info.get("format", {}).get("format_name"),
            "warnings": ["no audio or video stream found"]}
