"""Clip-level tools: transforms, ripple deletes, takes, versions, markers."""

from __future__ import annotations

from typing import Any

from src.resolve import ResolveAPI
from src.tools._common import b, dataclass_list, i, lst, s, tool

TRANSFORM_KEYS = [
    "Pan", "Tilt", "ZoomX", "ZoomY", "ZoomGang", "RotationAngle",
    "AnchorPointX", "AnchorPointY", "Pitch", "Yaw", "FlipX", "FlipY",
    "CropLeft", "CropRight", "CropTop", "CropBottom", "CropSoftness",
    "CropRetain", "DynamicZoomEase", "CompositeMode", "Opacity",
    "Distortion", "RetimeProcess", "MotionEstimation", "Scaling",
    "ResizeFilter",
]


def _clip_details(api: ResolveAPI, clip_id: str) -> dict[str, Any]:
    raw = api.clips.find_timeline_item(clip_id)
    details: dict[str, Any] = {
        "id": str(raw.GetUniqueId()),
        "name": str(raw.GetName()),
        "duration_frames": int(raw.GetDuration()),
        "start_frame": int(raw.GetStart()),
        "end_frame": int(raw.GetEnd()),
        "enabled": bool(raw.GetClipEnabled()),
        "properties": dict(raw.GetProperty() or {}),
        "markers": dataclass_list(api.clips.get_markers(clip_id)),
        "takes_count": int(raw.GetTakesCount() or 0),
    }
    try:
        track_type, track_index = raw.GetTrackTypeAndIndex()
        details["track"] = {"type": str(track_type), "index": int(track_index)}
    except Exception:
        pass
    mpi = raw.GetMediaPoolItem()
    if mpi is not None:
        try:
            details["source_properties"] = {
                k: mpi.GetClipProperty(k)
                for k in ("FPS", "Resolution Width", "Resolution Height",
                          "Color Space", "Reel Name", "File Path")
                if mpi.GetClipProperty(k) is not None
            }
        except Exception:
            pass
    return details


def get_tools(api: ResolveAPI) -> list[dict[str, Any]]:
    return [
        tool(
            "list_clips",
            "List all clips on the current timeline (video+audio) with "
            "frame positions and unique ids.",
            {"timeline_name": {"type": "string"}}, None,
            lambda a: {"clips": dataclass_list(
                api.clips.list_clips(s(a, "timeline_name"))
            )},
        ),
        tool(
            "get_clip_details",
            "Full detail for one timeline clip: transform properties, "
            "markers, takes, enabled state and source media properties.",
            {"clip_id": {"type": "string"}}, ["clip_id"],
            lambda a: _clip_details(api, s(a, "clip_id", "")),
        ),
        tool(
            "place_media",
            "Three-point editing: place media into the current timeline. "
            "Give source in/out + record frame + track per placement. "
            "Placing the same item as separate 'video' then 'audio' "
            "placements at offset record frames creates J-cuts / L-cuts.",
            {
                "placements": {
                    "type": "array",
                    "items": {
                        "type": "object",
                        "properties": {
                            "item_id": {"type": "string"},
                            "source_in": {"type": "integer"},
                            "source_out": {"type": "integer"},
                            "record_frame": {"type": "integer"},
                            "track_index": {"type": "integer"},
                            "media_type": {"type": "string",
                                            "enum": ["video", "audio"]},
                        },
                        "required": ["item_id"],
                    },
                },
            },
            ["placements"],
            lambda a: {"placed": api.timelines.place_media(
                list(a.get("placements") or [])
            )},
        ),
        tool(
            "create_timeline_from_clips",
            "Build a new assembly/rough-cut timeline directly from media "
            "pool items, appended end to end.",
            {
                "name": {"type": "string"},
                "item_ids": {"type": "array", "items": {"type": "string"}},
            },
            ["name", "item_ids"],
            lambda a: api.timelines.create_timeline_from_media(
                s(a, "name", ""), lst(a, "item_ids")
            ).__dict__,
        ),
        tool(
            "delete_clips",
            "Delete clips from the current timeline. Set ripple=true to "
            "close the gap behind them (ripple delete).",
            {
                "clip_ids": {"type": "array", "items": {"type": "string"}},
                "ripple": {"type": "boolean"},
            },
            ["clip_ids"],
            lambda a: {
                "deleted": api.clips.delete_clips(
                    lst(a, "clip_ids"), b(a, "ripple")
                )
            },
        ),
        tool(
            "set_clips_linked",
            "Link or unlink clips (e.g. detach audio from picture).",
            {
                "clip_ids": {"type": "array", "items": {"type": "string"}},
                "linked": {"type": "boolean"},
            },
            ["clip_ids", "linked"],
            lambda a: {
                "linked": api.clips.set_clips_linked(
                    lst(a, "clip_ids"), b(a, "linked", True)
                )
            },
        ),
        tool(
            "get_linked_items",
            "List the clips linked to a clip (its audio or picture "
            "partner).",
            {"clip_id": {"type": "string"}}, ["clip_id"],
            lambda a: {"linked": dataclass_list(
                api.clips.get_linked_items(s(a, "clip_id", ""))
            )},
        ),
        tool(
            "transform_clip",
            "Reframe/move a clip on screen: Pan/Tilt/ZoomX/ZoomY/"
            "RotationAngle/Crop*/Opacity/Flip/Pitch/Yaw etc. Values follow "
            "Resolve Inspector ranges.",
            {
                "clip_id": {"type": "string"},
                "properties": {
                    "type": "object",
                    "description": f"keys from {TRANSFORM_KEYS}",
                },
            },
            ["clip_id", "properties"],
            lambda a: {
                "applied": api.clips.set_item_properties(
                    s(a, "clip_id", ""), dict(a.get("properties") or {})
                )
            },
        ),
        tool(
            "get_transform",
            "Read the full transform/inspector property set of a clip.",
            {"clip_id": {"type": "string"}}, ["clip_id"],
            lambda a: {
                "properties": dict(api.clips.get_item_property(
                    s(a, "clip_id", "")
                ) or {})
            },
        ),
        tool(
            "set_composite_mode",
            "Set how a clip blends with what's below it (Add, Multiply, "
            "Screen, Overlay, ...).",
            {
                "clip_id": {"type": "string"},
                "mode": {"type": "string",
                          "enum": api.clips.COMPOSITE_MODES},
            },
            ["clip_id", "mode"],
            lambda a: {
                "applied": api.clips.set_item_properties(
                    s(a, "clip_id", ""),
                    {"CompositeMode":
                     api.clips.composite_mode_value(s(a, "mode", ""))},
                )
            },
        ),
        tool(
            "set_scaling_mode",
            "How the clip fits the frame when source/timeline resolutions "
            "differ: crop, fit, fill or stretch.",
            {
                "clip_id": {"type": "string"},
                "mode": {"type": "string",
                          "enum": api.clips.SCALING_MODES},
            },
            ["clip_id", "mode"],
            lambda a: {
                "applied": api.clips.set_item_properties(
                    s(a, "clip_id", ""),
                    {"Scaling": api.clips.scaling_mode_value(s(a, "mode", ""))},
                )
            },
        ),
        tool(
            "enable_clip",
            "Enable/disable a clip in the timeline (disable = skip it "
            "during playback/render without deleting).",
            {
                "clip_id": {"type": "string"},
                "enabled": {"type": "boolean"},
            },
            ["clip_id", "enabled"],
            lambda a: {
                "enabled": api.clips.set_clip_enabled(
                    s(a, "clip_id", ""), b(a, "enabled", True)
                )
            },
        ),
        tool(
            "color_clip",
            "Color-label a timeline clip for organization ('clear' to "
            "reset).",
            {
                "clip_id": {"type": "string"},
                "color": {"type": "string"},
            },
            ["clip_id", "color"],
            lambda a: {
                "set": api.clips.set_clip_color(s(a, "clip_id", ""),
                                                s(a, "color"))
            },
        ),
        tool(
            "flag_clip",
            "Flag/unflag a timeline clip (review notes, selects).",
            {
                "clip_id": {"type": "string"},
                "color": {"type": "string"},
                "clear": {"type": "boolean"},
            },
            ["clip_id", "color"],
            lambda a: (
                {"cleared": api.clips.clear_flags(s(a, "clip_id", ""),
                                                  s(a, "color", "All"))}
                if b(a, "clear")
                else {"added": api.clips.add_flag(s(a, "clip_id", ""),
                                                  s(a, "color", ""))}
            ),
        ),
        tool(
            "add_clip_marker",
            "Add a marker inside a timeline clip at a clip-relative frame.",
            {
                "clip_id": {"type": "string"},
                "frame": {"type": "integer"},
                "color": {"type": "string"},
                "name": {"type": "string"},
                "note": {"type": "string"},
            },
            ["clip_id", "frame", "color", "name"],
            lambda a: {
                "added": api.clips.add_marker(
                    s(a, "clip_id", ""), i(a, "frame", 0),
                    s(a, "color", "Blue"), s(a, "name", ""), s(a, "note", "")
                )
            },
        ),
        tool(
            "list_clip_markers",
            "List markers on a timeline clip.",
            {"clip_id": {"type": "string"}}, ["clip_id"],
            lambda a: {"markers": dataclass_list(
                api.clips.get_markers(s(a, "clip_id", ""))
            )},
        ),
        tool(
            "delete_clip_markers",
            "Delete markers on a timeline clip by color.",
            {
                "clip_id": {"type": "string"},
                "color": {"type": "string"},
            },
            ["clip_id"],
            lambda a: {
                "deleted": api.clips.delete_markers(s(a, "clip_id", ""),
                                                    s(a, "color", "All"))
            },
        ),
        tool(
            "list_takes",
            "List takes in a clip's take selector (alternate takes from "
            "multicam/pickups workflows).",
            {"clip_id": {"type": "string"}}, ["clip_id"],
            lambda a: {"takes": dataclass_list(
                api.clips.list_takes(s(a, "clip_id", ""))
            )},
        ),
        tool(
            "add_take",
            "Add an alternate take to a clip (builds a take selector).",
            {
                "clip_id": {"type": "string"},
                "item_id": {"type": "string",
                             "description": "media pool item id of new take"},
                "source_in": {"type": "integer"},
                "source_out": {"type": "integer"},
            },
            ["clip_id", "item_id"],
            lambda a: {
                "added": api.clips.add_take(
                    s(a, "clip_id", ""), s(a, "item_id", ""),
                    i(a, "source_in"), i(a, "source_out"),
                )
            },
        ),
        tool(
            "select_take",
            "Select (and optionally finalize) a take by index — switch to "
            "another performance.",
            {
                "clip_id": {"type": "string"},
                "take_index": {"type": "integer"},
                "finalize": {"type": "boolean"},
            },
            ["clip_id", "take_index"],
            lambda a: {
                "selected": api.clips.select_take(
                    s(a, "clip_id", ""), i(a, "take_index", 1),
                    b(a, "finalize", True),
                )
            },
        ),
        tool(
            "delete_take",
            "Delete one take from the take selector.",
            {
                "clip_id": {"type": "string"},
                "take_index": {"type": "integer"},
            },
            ["clip_id", "take_index"],
            lambda a: {
                "deleted": api.clips.delete_take(s(a, "clip_id", ""),
                                                 i(a, "take_index", 1))
            },
        ),
        tool(
            "list_color_versions",
            "List saved color grades (versions) on a clip — grade "
            "alternatives kept side by side.",
            {
                "clip_id": {"type": "string"},
                "version_type": {"type": "integer",
                                  "description": "0 local, 1 remote"},
            },
            ["clip_id"],
            lambda a: {
                "versions": api.clips.list_color_versions(
                    s(a, "clip_id", ""), i(a, "version_type", 0)
                )
            },
        ),
        tool(
            "add_color_version",
            "Save the current grade as a named version on the clip before "
            "trying another look.",
            {
                "clip_id": {"type": "string"},
                "name": {"type": "string"},
                "version_type": {"type": "integer"},
            },
            ["clip_id", "name"],
            lambda a: {
                "added": api.clips.add_color_version(
                    s(a, "clip_id", ""), s(a, "name", ""),
                    i(a, "version_type", 0),
                )
            },
        ),
        tool(
            "load_color_version",
            "Switch a clip to another saved grade version.",
            {
                "clip_id": {"type": "string"},
                "name": {"type": "string"},
                "version_type": {"type": "integer"},
            },
            ["clip_id", "name"],
            lambda a: {
                "loaded": api.clips.load_color_version(
                    s(a, "clip_id", ""), s(a, "name", ""),
                    i(a, "version_type", 0),
                )
            },
        ),
        tool(
            "delete_color_version",
            "Delete a named color version from a clip.",
            {
                "clip_id": {"type": "string"},
                "name": {"type": "string"},
                "version_type": {"type": "integer"},
            },
            ["clip_id", "name"],
            lambda a: {
                "deleted": api.clips.delete_color_version(
                    s(a, "clip_id", ""), s(a, "name", ""),
                    i(a, "version_type", 0),
                )
            },
        ),
        tool(
            "update_raw_sidecar",
            "Write camera-metadata changes back to the BRAW/RMD sidecar "
            "file of a clip's source media.",
            {"clip_id": {"type": "string"}}, ["clip_id"],
            lambda a: {"updated":
                       api.clips.update_sidecar(s(a, "clip_id", ""))},
        ),
    ]
