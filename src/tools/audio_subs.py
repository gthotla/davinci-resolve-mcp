"""Fairlight-adjacent tools: native AI subtitles, audio insertion,
channel mapping."""

from __future__ import annotations

from typing import Any

from src.resolve import ResolveAPI
from src.tools._common import i, s, tool


def get_tools(api: ResolveAPI) -> list[dict[str, Any]]:
    return [
        tool(
            "get_item_audio_mapping",
            "Inspect the audio channel mapping of a timeline clip "
            "(channels, tracks, mute state).",
            {"clip_id": {"type": "string"}}, ["clip_id"],
            lambda a: {
                "mapping": str(
                    api.clips.find_timeline_item(
                        s(a, "clip_id", "")
                    ).GetSourceAudioChannelMapping()
                )
            },
        ),
        tool(
            "get_media_audio_mapping",
            "Inspect audio track/channel layout of a media pool item.",
            {"item_id": {"type": "string"}}, ["item_id"],
            lambda a: {
                "mapping": str(api.media_pool._single(
                    s(a, "item_id", "")
                ).GetAudioMapping())
            },
        ),
        tool(
            "insert_audio_at_playhead",
            "Insert an audio file at the playhead on the selected Fairlight "
            "track (e.g. drop in SFX or a music bed).",
            {
                "media_path": {"type": "string"},
                "start_offset_samples": {"type": "integer"},
                "duration_samples": {"type": "integer"},
                "sample_rate": {"type": "integer",
                                 "description": "used to convert seconds to "
                                 "samples if offsets omitted"},
            },
            ["media_path"],
            lambda a: {
                "inserted": _insert_audio(
                    api, s(a, "media_path", ""),
                    i(a, "start_offset_samples", 0),
                    i(a, "duration_samples"),
                    i(a, "sample_rate", 48000),
                )
            },
        ),
    ]


def _insert_audio(api: ResolveAPI, media_path: str,
                  start_offset: int | None, duration: int | None,
                  sample_rate: int) -> bool:
    project = api.projects.project()  # ensures connected
    offset = start_offset or 0
    if duration is None:
        duration = int(sample_rate * 10)
    ok = project.InsertAudioToCurrentTrackAtPlayhead(
        media_path, offset, duration
    )
    if not ok:
        from src.utils.exceptions import TimelineError

        raise TimelineError(
            "Failed to insert audio (select an audio track on the "
            "Fairlight page first)"
        )
    return True
