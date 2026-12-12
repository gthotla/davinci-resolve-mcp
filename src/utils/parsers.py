import json
from typing import Any


def parse_json_response(raw: str) -> dict[str, Any]:
    cleaned = raw.strip()
    if cleaned.startswith("```"):
        cleaned = cleaned.split("\n", 1)[-1]
        cleaned = cleaned.rsplit("```", 1)[0]
    return json.loads(cleaned.strip())


def timecode_to_frames(timecode: str, fps: float) -> int:
    parts = timecode.split(":")
    if len(parts) != 4:
        raise ValueError(f"Invalid timecode format: {timecode}")
    h, m, s, f = map(int, parts)
    total_seconds = h * 3600 + m * 60 + s
    return int(total_seconds * fps) + f


def frames_to_timecode(frames: int, fps: float) -> str:
    total_seconds = frames / fps
    h = int(total_seconds // 3600)
    m = int((total_seconds % 3600) // 60)
    s = int(total_seconds % 60)
    f = frames % int(fps)
    return f"{h:02d}:{m:02d}:{s:02d}:{f:02d}"
