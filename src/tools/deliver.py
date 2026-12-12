"""Delivery tools: render configuration, job queue, quick export."""

from __future__ import annotations

from typing import Any

from src.resolve import ResolveAPI
from src.tools._common import b, dataclass_list, f, i, lst, s, tool


def get_tools(api: ResolveAPI) -> list[dict[str, Any]]:
    return [
        tool(
            "list_render_formats",
            "List render formats available in this Resolve install.",
            None, None,
            lambda a: {"formats": api.deliver.list_render_formats()},
        ),
        tool(
            "list_render_codecs",
            "List codecs available for a render format (e.g. mp4 -> H.264).",
            {"format": {"type": "string"}}, ["format"],
            lambda a: {"codecs":
                       api.deliver.list_render_codecs(s(a, "format", ""))},
        ),
        tool(
            "set_render_format_codec",
            "Select the render container format and codec.",
            {
                "format": {"type": "string"},
                "codec": {"type": "string"},
            },
            ["format", "codec"],
            lambda a: {
                "set": api.deliver.set_format_and_codec(
                    s(a, "format", ""), s(a, "codec", "")
                )
            },
        ),
        tool(
            "configure_render",
            "Set output directory, filename, resolution, frame rate, "
            "quality and optional In/Out range for the next render job. "
            "Omit mark_in/mark_out to render the whole timeline.",
            {
                "target_directory": {"type": "string"},
                "filename": {"type": "string"},
                "width": {"type": "integer"},
                "height": {"type": "integer"},
                "frame_rate": {"type": "number"},
                "quality": {"type": ["integer", "string"],
                             "description": "bitrate int or "
                             "Least/Low/Medium/High/Best"},
                "mark_in": {"type": "integer"},
                "mark_out": {"type": "integer"},
                "export_video": {"type": "boolean"},
                "export_audio": {"type": "boolean"},
                "replace_existing": {"type": "boolean"},
            },
            ["target_directory", "filename"],
            lambda a: {
                "configured": api.deliver.configure_render(
                    s(a, "target_directory", "."), s(a, "filename", ""),
                    _resolution(a), f(a, "frame_rate"),
                    a.get("quality", "High"),
                    b(a, "export_video", True), b(a, "export_audio", True),
                    i(a, "mark_in"), i(a, "mark_out"),
                    b(a, "replace_existing"),
                )
            },
        ),
        tool(
            "add_render_job",
            "Queue the current timeline with current settings; returns a "
            "job id.",
            None, None,
            lambda a: {"job_id": api.deliver.add_render_job()},
        ),
        tool(
            "start_rendering",
            "Start rendering queued jobs (all, or specific ids).",
            {
                "job_ids": {"type": "array", "items": {"type": "string"}},
                "interactive": {"type": "boolean"},
            },
            None,
            lambda a: {
                "started": api.deliver.start_rendering(
                    lst(a, "job_ids") or None, b(a, "interactive")
                )
            },
        ),
        tool(
            "stop_rendering",
            "Stop any in-progress rendering.",
            None, None,
            lambda a: (api.deliver.stop_rendering(), {"stopped": True})[1],
        ),
        tool(
            "render_status",
            "Whether a render is currently running.",
            None, None,
            lambda a: {"rendering": api.deliver.is_rendering()},
        ),
        tool(
            "get_render_job_status",
            "Status + completion percentage of one queued/rendered job.",
            {"job_id": {"type": "string"}}, ["job_id"],
            lambda a: api.deliver.get_job_status(s(a, "job_id", "")).__dict__,
        ),
        tool(
            "wait_for_render_job",
            "Poll a render job until it finishes or times out.",
            {
                "job_id": {"type": "string"},
                "timeout_s": {"type": "number"},
                "poll_interval_s": {"type": "number"},
            },
            ["job_id"],
            lambda a: api.deliver.wait_for_job(
                s(a, "job_id", ""), f(a, "timeout_s", 600.0),
                f(a, "poll_interval_s", 2.0),
            ).__dict__,
        ),
        tool(
            "list_render_jobs",
            "List all jobs currently in the render queue with statuses.",
            None, None,
            lambda a: {"jobs": dataclass_list(api.deliver.list_render_jobs())},
        ),
        tool(
            "delete_render_job",
            "Remove one job from the render queue.",
            {"job_id": {"type": "string"}}, ["job_id"],
            lambda a: {
                "deleted": api.deliver.delete_render_job(s(a, "job_id", ""))
            },
        ),
        tool(
            "clear_render_queue",
            "Empty the entire render queue.",
            None, None,
            lambda a: {"cleared": api.deliver.clear_render_queue()},
        ),
        tool(
            "load_render_preset",
            "Load a saved render preset by name before configuring jobs.",
            {"preset_name": {"type": "string"}}, ["preset_name"],
            lambda a: {
                "loaded": api.deliver.load_render_preset(s(a, "preset_name", ""))
            },
        ),
        tool(
            "quick_export",
            "One-shot render of the active timeline via a Quick Export "
            "preset (e.g. H.264 social presets).",
            {
                "preset_name": {"type": "string"},
                "target_directory": {"type": "string"},
                "filename": {"type": "string"},
            },
            ["preset_name"],
            lambda a: {
                "result": api.deliver.quick_export(
                    s(a, "preset_name", ""), s(a, "target_directory"),
                    s(a, "filename"),
                )
            },
        ),
        tool(
            "export_frame_still",
            "Export the frame at the playhead as an image file "
            "(png/jpg/tif/dpx/bmp).",
            {"file_path": {"type": "string"}}, ["file_path"],
            lambda a: {
                "exported": api.deliver.export_current_frame_as_still(
                    s(a, "file_path", "")
                )
            },
        ),
    ]


def _resolution(args: dict) -> tuple[int, int] | None:
    width = args.get("width")
    height = args.get("height")
    if width is None or height is None:
        return None
    return (int(width), int(height))
