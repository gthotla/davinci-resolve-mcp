"""Timeline editing tools: assembly through finishing, tracks, marks,
playhead, scene cuts, subtitles."""

from __future__ import annotations

from typing import Any

from src.resolve import ResolveAPI
from src.tools._common import b, dataclass_list, i, s, tool


def get_tools(api: ResolveAPI) -> list[dict[str, Any]]:
    return [
        tool(
            "list_timelines",
            "List all timelines in the current project.",
            None, None,
            lambda a: {"timelines": dataclass_list(api.timelines.list_timelines())},
        ),
        tool(
            "get_current_timeline",
            "Info about the current timeline (name, fps, resolution, clip "
            "and track counts, start timecode).",
            None, None,
            lambda a: api.timelines.get_current_timeline().__dict__,
        ),
        tool(
            "switch_timeline",
            "Make another timeline the active one.",
            {"name": {"type": "string"}}, ["name"],
            lambda a: api.timelines.set_current_timeline(s(a, "name", "")).__dict__,
        ),
        tool(
            "create_timeline",
            "Create a new empty timeline (a fresh 'sequence' to edit into).",
            {"name": {"type": "string"}}, ["name"],
            lambda a: api.timelines.create_timeline(s(a, "name", "")).__dict__,
        ),
        tool(
            "duplicate_timeline",
            "Duplicate the current timeline (e.g. snapshot before a risky "
            "recut; standard picture-lock safety practice).",
            {"new_name": {"type": "string"}}, None,
            lambda a: api.timelines.duplicate_timeline(s(a, "new_name")).__dict__,
        ),
        tool(
            "delete_timeline",
            "Delete a timeline by name.",
            {"name": {"type": "string"}}, ["name"],
            lambda a: {"deleted": api.timelines.delete_timeline(s(a, "name", ""))},
        ),
        tool(
            "rename_timeline",
            "Rename the current timeline.",
            {"new_name": {"type": "string"}}, ["new_name"],
            lambda a: api.timelines.rename_timeline(s(a, "new_name", "")).__dict__,
        ),
        tool(
            "import_timeline",
            "Import a timeline from an AAF/EDL/XML/FCPXML/DRT/OTIO file "
            "(conform from another NLE).",
            {
                "file_path": {"type": "string"},
                "timeline_name": {"type": "string"},
                "import_source_clips": {"type": "boolean"},
                "source_clips_path": {"type": "string"},
            },
            ["file_path"],
            lambda a: api.timelines.import_timeline(
                s(a, "file_path", ""), s(a, "timeline_name"),
                b(a, "import_source_clips", True), s(a, "source_clips_path"),
            ).__dict__,
        ),
        tool(
            "export_timeline_file",
            "Export the timeline as EDL/XML/FCPXML/OTIO/DRT/AAF etc. — "
            "hand off to sound, VFX or another editor.",
            {
                "file_path": {"type": "string"},
                "format": {"type": "string",
                            "enum": ["aaf", "drt", "edl", "fcpxml",
                                     "fcp7xml", "otio", "ale", "hdr10_a",
                                     "csv", "tab"]},
                "edl_subtype": {"type": "string",
                                 "enum": ["none", "cdl", "sdl",
                                          "missing_clips"]},
            },
            ["file_path", "format"],
            lambda a: {
                "exported": api.timelines.export_timeline(
                    s(a, "file_path", ""), s(a, "format", "fcpxml"),
                    s(a, "edl_subtype", "none"),
                )
            },
        ),
        tool(
            "list_tracks",
            "List tracks of the current timeline with lock/enable state.",
            {"track_type": {"type": "string",
                             "enum": ["video", "audio", "subtitle"]}},
            None,
            lambda a: {"tracks": dataclass_list(
                api.timelines.list_tracks(s(a, "track_type", "video"))
            )},
        ),
        tool(
            "add_track",
            "Add a video/audio/subtitle track. For audio you may pick a "
            "channel format (mono/stereo/5.1/adaptive1...).",
            {
                "track_type": {"type": "string",
                                "enum": ["video", "audio", "subtitle"]},
                "audio_subtype": {"type": "string"},
                "index": {"type": "integer"},
            },
            None,
            lambda a: {
                "added": api.timelines.add_track(
                    s(a, "track_type", "video"), s(a, "audio_subtype"),
                    i(a, "index"),
                )
            },
        ),
        tool(
            "delete_track",
            "Delete a track from the timeline by type and index.",
            {
                "track_type": {"type": "string",
                                "enum": ["video", "audio", "subtitle"]},
                "index": {"type": "integer"},
            },
            ["track_type", "index"],
            lambda a: {
                "deleted": api.timelines.delete_track(
                    s(a, "track_type", ""), i(a, "index", 1)
                )
            },
        ),
        tool(
            "lock_track",
            "Lock/unlock a track — protects it while other work continues.",
            {
                "track_type": {"type": "string",
                                "enum": ["video", "audio", "subtitle"]},
                "index": {"type": "integer"},
                "locked": {"type": "boolean"},
            },
            ["track_type", "index", "locked"],
            lambda a: {
                "locked": api.timelines.set_track_lock(
                    s(a, "track_type", ""), i(a, "index", 1),
                    b(a, "locked", True),
                )
            },
        ),
        tool(
            "enable_track",
            "Enable/disable (hide/silence) a track without deleting it — "
            "useful for A/B passes and versioning.",
            {
                "track_type": {"type": "string",
                                "enum": ["video", "audio", "subtitle"]},
                "index": {"type": "integer"},
                "enabled": {"type": "boolean"},
            },
            ["track_type", "index", "enabled"],
            lambda a: {
                "enabled": api.timelines.set_track_enable(
                    s(a, "track_type", ""), i(a, "index", 1),
                    b(a, "enabled", True),
                )
            },
        ),
        tool(
            "rename_track",
            "Rename a track (e.g. V2 -> 'B-roll', A1 -> 'Dialogue').",
            {
                "track_type": {"type": "string",
                                "enum": ["video", "audio", "subtitle"]},
                "index": {"type": "integer"},
                "name": {"type": "string"},
            },
            ["track_type", "index", "name"],
            lambda a: {
                "renamed": api.timelines.rename_track(
                    s(a, "track_type", ""), i(a, "index", 1),
                    s(a, "name", ""),
                )
            },
        ),
        tool(
            "add_marker",
            "Add a colored marker on the timeline (to-dos, notes, section "
            "breaks).",
            {
                "frame": {"type": "integer"},
                "color": {"type": "string"},
                "name": {"type": "string"},
                "note": {"type": "string"},
                "duration": {"type": "integer"},
            },
            ["frame", "color", "name"],
            lambda a: {
                "added": api.timelines.add_marker(
                    i(a, "frame", 0), s(a, "color", "Blue"), s(a, "name", ""),
                    s(a, "note", ""), i(a, "duration", 1),
                )
            },
        ),
        tool(
            "list_markers",
            "List all timeline markers with notes.",
            None, None,
            lambda a: {"markers": dataclass_list(api.timelines.get_markers())},
        ),
        tool(
            "delete_markers",
            "Delete timeline markers by color ('All' supported).",
            {"color": {"type": "string"}}, None,
            lambda a: {"deleted":
                       api.timelines.delete_markers(s(a, "color", "All"))},
        ),
        tool(
            "get_playhead",
            "Get the current playhead position as timecode.",
            None, None,
            lambda a: {"timecode": api.timelines.current_timecode()},
        ),
        tool(
            "set_playhead",
            "Move the playhead to a timecode (third point of three-point "
            "editing when placing clips).",
            {"timecode": {"type": "string", "examples": ["01:00:12:15"]}},
            ["timecode"],
            lambda a: {"moved": api.timelines.set_playhead(s(a, "timecode", ""))},
        ),
        tool(
            "set_timeline_marks",
            "Set In/Out points on the timeline (the record side of "
            "three-point / four-point editing, also scopes render range).",
            {
                "mark_in": {"type": "integer"},
                "mark_out": {"type": "integer"},
                "mark_type": {"type": "string",
                               "enum": ["all", "video", "audio"]},
            },
            ["mark_in", "mark_out"],
            lambda a: {
                "set": api.timelines.set_mark_in_out(
                    i(a, "mark_in", 0), i(a, "mark_out", 0),
                    s(a, "mark_type", "all"),
                )
            },
        ),
        tool(
            "clear_timeline_marks",
            "Clear timeline In/Out points.",
            {"mark_type": {"type": "string",
                            "enum": ["all", "video", "audio"]}},
            None,
            lambda a: {"cleared":
                       api.timelines.clear_mark_in_out(s(a, "mark_type", "all"))},
        ),
        tool(
            "detect_scene_cuts",
            "Run Resolve's AI shot detection: splits long clips at natural "
            "scene changes across the timeline.",
            None, None,
            lambda a: {"scene_cuts_detected": api.timelines.detect_scene_cuts()},
        ),
        tool(
            "create_subtitles_from_audio",
            "Auto-generate subtitles from dialogue using Resolve's built-in "
            "AI transcription (Studio feature).",
            {
                "language": {"type": "string",
                              "description": "auto/enGLISH/spanish/..."},
                "preset": {"type": "string",
                            "enum": ["default", "teletext", "netflix"]},
                "chars_per_line": {"type": "integer"},
                "single_line": {"type": "boolean"},
            },
            None,
            lambda a: {
                "created": api.timelines.create_subtitles_from_audio(
                    s(a, "language", "auto"), s(a, "preset", "default"),
                    i(a, "chars_per_line", 42), b(a, "single_line", True),
                )
            },
        ),
        tool(
            "grab_still",
            "Grab a gallery still of the current frame (for grade "
            "reference/contact sheets).",
            None, None,
            lambda a: {"result": api.timelines.grab_still()},
        ),
        tool(
            "grab_all_stills",
            "Grab gallery stills of every clip in the timeline (first or "
            "middle frame) — quick look-development contact sheet.",
            {"use_middle_frame": {"type": "boolean"}},
            None,
            lambda a: {
                "stills_grabbed": api.timelines.grab_all_stills(
                    b(a, "use_middle_frame")
                )
            },
        ),
        tool(
            "get_timeline_setting",
            "Read a timeline setting (e.g. timelineFrameRate, "
            "timelineResolutionWidth).",
            {"setting": {"type": "string"}}, ["setting"],
            lambda a: {s(a, "setting", ""):
                       api.timelines.get_timeline_setting(s(a, "setting", ""))},
        ),
        tool(
            "set_timeline_setting",
            "Write a timeline setting (resolution, output blur, etc.).",
            {
                "setting": {"type": "string"},
                "value": {"type": "string"},
            },
            ["setting", "value"],
            lambda a: {
                "set": api.timelines.set_timeline_setting(
                    s(a, "setting", ""), s(a, "value", "")
                )
            },
        ),
    ]
