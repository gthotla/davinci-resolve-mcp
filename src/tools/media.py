"""Media pool tools: bins, importing, metadata, source marks, sync."""

from __future__ import annotations

from typing import Any

from src.resolve import ResolveAPI
from src.tools._common import b, dataclass_list, i, lst, s, tool


def get_tools(api: ResolveAPI) -> list[dict[str, Any]]:
    return [
        tool(
            "list_media",
            "List clips in the current media pool bin with properties "
            "(path, fps, duration, flags).",
            None, None,
            lambda a: {"clips": dataclass_list(api.media_pool.list_clips())},
        ),
        tool(
            "list_bins",
            "List bins (folders) in the media pool.",
            None, None,
            lambda a: {"bins": dataclass_list(api.media_pool.list_bins())},
        ),
        tool(
            "create_bin",
            "Create a new bin (folder) inside the current bin for "
            "organizing footage.",
            {"name": {"type": "string"}}, ["name"],
            lambda a: api.media_pool.create_bin(s(a, "name", "")).__dict__,
        ),
        tool(
            "open_bin",
            "Set the current media pool bin.",
            {"name": {"type": "string"}}, ["name"],
            lambda a: {"opened": api.media_pool.set_current_bin(s(a, "name", ""))},
        ),
        tool(
            "delete_bin",
            "Delete one or more bins from the current bin.",
            {"names": {"type": "array", "items": {"type": "string"}}},
            ["names"],
            lambda a: {"deleted": api.media_pool.delete_bins(lst(a, "names"))},
        ),
        tool(
            "import_media",
            "Import files or folders into the current media pool bin. "
            "Returns the created media pool items.",
            {"paths": {"type": "array", "items": {"type": "string"}}},
            ["paths"],
            lambda a: {"imported": dataclass_list(
                api.media_pool.import_media(lst(a, "paths"))
            )},
        ),
        tool(
            "delete_media",
            "Delete media pool items (source clips in bins, not timeline "
            "clips) by id.",
            {"item_ids": {"type": "array", "items": {"type": "string"}}},
            ["item_ids"],
            lambda a: {"deleted": api.media_pool.delete_media(lst(a, "item_ids"))},
        ),
        tool(
            "move_media_to_bin",
            "Move media pool items into another bin (organize the pool).",
            {
                "item_ids": {"type": "array", "items": {"type": "string"}},
                "bin_name": {"type": "string"},
            },
            ["item_ids", "bin_name"],
            lambda a: {
                "moved": api.media_pool.move_media_to_bin(
                    lst(a, "item_ids"), s(a, "bin_name", "")
                )
            },
        ),
        tool(
            "get_media_metadata",
            "Read metadata of a media pool item (all keys, or one key).",
            {
                "item_id": {"type": "string"},
                "key": {"type": "string"},
            },
            ["item_id"],
            lambda a: {"metadata":
                       api.media_pool.get_metadata(s(a, "item_id", ""),
                                                   s(a, "key"))},
        ),
        tool(
            "set_media_metadata",
            "Write metadata fields onto a media pool item (e.g. Scene, Take, "
            "Keywords, Comments).",
            {
                "item_id": {"type": "string"},
                "metadata": {"type": "object",
                              "description": "key/value metadata pairs"},
            },
            ["item_id", "metadata"],
            lambda a: {
                "set": api.media_pool.set_metadata(s(a, "item_id", ""),
                                                   dict(a.get("metadata") or {}))
            },
        ),
        tool(
            "set_clip_property",
            "Set a clip attribute of a media pool item (e.g. 'Super Scale' "
            "= 2/3/4 for AI upscaling).",
            {
                "item_id": {"type": "string"},
                "property": {"type": "string"},
                "value": {"type": "string"},
            },
            ["item_id", "property", "value"],
            lambda a: {
                "set": api.media_pool.set_clip_property(
                    s(a, "item_id", ""), s(a, "property", ""),
                    s(a, "value", "")
                )
            },
        ),
        tool(
            "set_media_color",
            "Color-tag a media pool item (e.g. Red/Blue/Green) for visual "
            "organization; pass 'clear' to remove.",
            {
                "item_id": {"type": "string"},
                "color": {"type": "string",
                           "description": "color name or 'clear'"},
            },
            ["item_id", "color"],
            lambda a: {
                "set": api.media_pool.set_clip_color(s(a, "item_id", ""),
                                                     s(a, "color"))
            },
        ),
        tool(
            "flag_media",
            "Flag a media pool item (e.g. mark selects during logging).",
            {
                "item_id": {"type": "string"},
                "color": {"type": "string"},
                "clear": {"type": "boolean",
                           "description": "clear instead of add"},
            },
            ["item_id", "color"],
            lambda a: (
                {"cleared": api.media_pool.clear_flags(
                    s(a, "item_id", ""), s(a, "color", "All"))}
                if b(a, "clear")
                else {"added": api.media_pool.add_flag(s(a, "item_id", ""),
                                                       s(a, "color", ""))}
            ),
        ),
        tool(
            "list_media_markers",
            "List markers on a media pool item (source-clip notes).",
            {"item_id": {"type": "string"}}, ["item_id"],
            lambda a: {"markers": dataclass_list(
                api.media_pool.get_markers(s(a, "item_id", ""))
            )},
        ),
        tool(
            "add_media_marker",
            "Add a marker to a media pool item at a source frame.",
            {
                "item_id": {"type": "string"},
                "frame": {"type": "integer"},
                "color": {"type": "string"},
                "name": {"type": "string"},
                "note": {"type": "string"},
                "duration": {"type": "integer"},
            },
            ["item_id", "frame", "color", "name"],
            lambda a: {
                "added": api.media_pool.add_marker(
                    s(a, "item_id", ""), i(a, "frame", 0),
                    s(a, "color", "Blue"), s(a, "name", ""),
                    s(a, "note", ""), i(a, "duration", 1),
                )
            },
        ),
        tool(
            "delete_media_markers",
            "Delete markers on a media pool item by color ('All' supported).",
            {
                "item_id": {"type": "string"},
                "color": {"type": "string"},
            },
            ["item_id"],
            lambda a: {
                "deleted": api.media_pool.delete_markers(
                    s(a, "item_id", ""), s(a, "color", "All")
                )
            },
        ),
        tool(
            "set_source_marks",
            "Set In/Out marks on a media pool item — the SOURCE side of "
            "three-point editing. Frames are relative to the clip start.",
            {
                "item_id": {"type": "string"},
                "mark_in": {"type": "integer"},
                "mark_out": {"type": "integer"},
                "mark_type": {"type": "string",
                               "enum": ["all", "video", "audio"]},
            },
            ["item_id", "mark_in", "mark_out"],
            lambda a: {
                "set": api.media_pool.set_mark_in_out(
                    s(a, "item_id", ""), i(a, "mark_in", 0),
                    i(a, "mark_out", 0), s(a, "mark_type", "all"),
                )
            },
        ),
        tool(
            "get_source_marks",
            "Read the In/Out marks set on a media pool item.",
            {"item_id": {"type": "string"}}, ["item_id"],
            lambda a: {"marks":
                       api.media_pool.get_mark_in_out(s(a, "item_id", ""))},
        ),
        tool(
            "clear_source_marks",
            "Clear In/Out marks on a media pool item.",
            {
                "item_id": {"type": "string"},
                "mark_type": {"type": "string",
                               "enum": ["all", "video", "audio"]},
            },
            ["item_id"],
            lambda a: {
                "cleared": api.media_pool.clear_mark_in_out(
                    s(a, "item_id", ""), s(a, "mark_type", "all")
                )
            },
        ),
        tool(
            "auto_sync_audio",
            "Sync separate audio with video clips (dual-system sound) by "
            "waveform matching or timecode.",
            {
                "item_ids": {"type": "array", "items": {"type": "string"},
                              "description": "at least one video + one audio"},
                "sync_mode": {"type": "string",
                               "enum": ["waveform", "timecode"]},
                "channel": {"type": "integer"},
            },
            ["item_ids"],
            lambda a: {
                "synced": api.media_pool.auto_sync_audio(
                    lst(a, "item_ids"), s(a, "sync_mode", "waveform"),
                    i(a, "channel", -1),
                )
            },
        ),
        tool(
            "transcribe_media",
            "Run Resolve's built-in speech transcription on media pool "
            "items (enables audio-based search and auto subtitles).",
            {"item_ids": {"type": "array", "items": {"type": "string"}}},
            ["item_ids"],
            lambda a: {
                "transcribed": api.media_pool.transcribe(lst(a, "item_ids"))
            },
        ),
        tool(
            "export_metadata_csv",
            "Export media pool metadata to CSV (optionally only given "
            "items).",
            {
                "file_path": {"type": "string"},
                "item_ids": {"type": "array", "items": {"type": "string"}},
            },
            ["file_path"],
            lambda a: {
                "exported": api.media_pool.export_metadata_csv(
                    s(a, "file_path", ""), lst(a, "item_ids") or None
                )
            },
        ),
        tool(
            "relink_media",
            "Relink offline media pool items to files in a folder on disk.",
            {
                "item_ids": {"type": "array", "items": {"type": "string"}},
                "folder_path": {"type": "string"},
            },
            ["item_ids", "folder_path"],
            lambda a: {
                "relinked": api.media_pool.relink_media(
                    lst(a, "item_ids"), s(a, "folder_path", "")
                )
            },
        ),
        tool(
            "unlink_media",
            "Unlink (take offline) media pool items from their files.",
            {"item_ids": {"type": "array", "items": {"type": "string"}}},
            ["item_ids"],
            lambda a: {"unlinked": api.media_pool.unlink_media(lst(a, "item_ids"))},
        ),
        tool(
            "add_mattes",
            "Attach matte images to a media pool item (for Power Windows / "
            "masks).",
            {
                "item_id": {"type": "string"},
                "paths": {"type": "array", "items": {"type": "string"}},
            },
            ["item_id", "paths"],
            lambda a: {
                "added": api.media_pool.add_clip_mattes(
                    s(a, "item_id", ""), lst(a, "paths")
                )
            },
        ),
        tool(
            "list_mattes",
            "List matte file paths attached to a media pool item.",
            {"item_id": {"type": "string"}}, ["item_id"],
            lambda a: {"mattes":
                       api.media_pool.get_matte_list(s(a, "item_id", ""))},
        ),
    ]
