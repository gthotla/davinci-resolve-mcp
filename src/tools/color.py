"""Color grading tools: CDL, LUTs, nodes, groups, gallery."""

from __future__ import annotations

from typing import Any

from src.resolve import ResolveAPI
from src.resolve.models import ColorGrade
from src.tools._common import b, dataclass_list, i, lst, s, tool


def _grade_from_args(args: dict) -> ColorGrade:
    def vec(key: str, default: list[float]) -> list[float]:
        value = args.get(key)
        if not value:
            return default
        return [float(v) for v in value]

    return ColorGrade(
        lift=vec("lift", [0.0, 0.0, 0.0]),
        gamma=vec("gamma", [1.0, 1.0, 1.0]),
        gain=vec("gain", [1.0, 1.0, 1.0]),
        saturation=float(args.get("saturation") or 1.0),
    )


def get_tools(api: ResolveAPI) -> list[dict[str, Any]]:
    return [
        tool(
            "apply_cdl_grade",
            "Apply an ASC CDL grade (lift/offset, gamma/power, gain/slope, "
            "saturation) to a clip's node — the primary correction.",
            {
                "clip_id": {"type": "string"},
                "lift": {"type": "array", "items": {"type": "number"}},
                "gamma": {"type": "array", "items": {"type": "number"}},
                "gain": {"type": "array", "items": {"type": "number"}},
                "saturation": {"type": "number"},
                "node_index": {"type": "integer"},
            },
            ["clip_id"],
            lambda a: {
                "graded": api.color.apply_cdl(
                    s(a, "clip_id", ""), _grade_from_args(a),
                    i(a, "node_index", 1),
                )
            },
        ),
        tool(
            "copy_grade",
            "Copy the current grade from one clip to others (match shots "
            "in a scene).",
            {
                "source_clip_id": {"type": "string"},
                "target_clip_ids": {"type": "array",
                                     "items": {"type": "string"}},
            },
            ["source_clip_id", "target_clip_ids"],
            lambda a: {
                "copied_to": api.color.copy_grades(
                    s(a, "source_clip_id", ""), lst(a, "target_clip_ids")
                )
            },
        ),
        tool(
            "apply_drx_grade",
            "Apply a saved .drx grade (gallery still export) to clips.",
            {
                "drx_path": {"type": "string"},
                "clip_ids": {"type": "array", "items": {"type": "string"}},
                "grade_mode": {"type": "integer",
                                "description": "0 no keyframes, 1 source "
                                "TC aligned, 2 start frames aligned"},
            },
            ["drx_path", "clip_ids"],
            lambda a: {
                "applied": api.color.apply_grade_from_drx(
                    s(a, "drx_path", ""), lst(a, "clip_ids"),
                    i(a, "grade_mode", 0),
                )
            },
        ),
        tool(
            "reset_grades",
            "Reset every node/grade on a clip back to neutral.",
            {"clip_id": {"type": "string"}}, ["clip_id"],
            lambda a: {"reset": api.color.reset_all_grades(s(a, "clip_id", ""))},
        ),
        tool(
            "list_color_nodes",
            "List the serial node stack of a clip with labels and LUTs.",
            {"clip_id": {"type": "string"}}, ["clip_id"],
            lambda a: {"nodes": [
                n.__dict__ for n in api.color.list_nodes(s(a, "clip_id", ""))
            ]},
        ),
        tool(
            "set_node_lut",
            "Apply a LUT to a specific node of a clip. The LUT must already "
            "exist in Resolve's LUT list (3D LUTs folder).",
            {
                "clip_id": {"type": "string"},
                "node_index": {"type": "integer"},
                "lut_path": {"type": "string",
                              "description": "relative path like "
                              "'Rec709/Rec709 to Cineon.cube' or absolute"},
            },
            ["clip_id", "node_index", "lut_path"],
            lambda a: {
                "set": api.color.set_lut(
                    s(a, "clip_id", ""), i(a, "node_index", 1),
                    s(a, "lut_path", ""),
                )
            },
        ),
        tool(
            "get_node_lut",
            "Read which LUT is applied on a node.",
            {
                "clip_id": {"type": "string"},
                "node_index": {"type": "integer"},
            },
            ["clip_id", "node_index"],
            lambda a: {
                "lut": api.color.get_lut(
                    s(a, "clip_id", ""), i(a, "node_index", 1)
                )
            },
        ),
        tool(
            "refresh_lut_list",
            "Make Resolve rescan its LUT folders so newly added .cube "
            "files can be used.",
            None, None,
            lambda a: {"refreshed": api.color.refresh_lut_list()},
        ),
        tool(
            "toggle_node",
            "Bypass or re-enable one node of a clip's grade.",
            {
                "clip_id": {"type": "string"},
                "node_index": {"type": "integer"},
                "enabled": {"type": "boolean"},
            },
            ["clip_id", "node_index", "enabled"],
            lambda a: {
                "enabled": api.color.set_node_enabled(
                    s(a, "clip_id", ""), i(a, "node_index", 1),
                    b(a, "enabled", True),
                )
            },
        ),
        tool(
            "apply_arri_look",
            "Apply the built-in ARRI CDL+LUT (for LogC footage).",
            {"clip_id": {"type": "string"}}, ["clip_id"],
            lambda a: {"applied":
                       api.color.apply_arri_cdl_lut(s(a, "clip_id", ""))},
        ),
        tool(
            "export_grade_lut",
            "Export a clip's grade as a .cube LUT for use elsewhere.",
            {
                "clip_id": {"type": "string"},
                "file_path": {"type": "string"},
                "size": {"type": "string",
                          "enum": ["17ptcube", "33ptcube", "65ptcube"]},
            },
            ["clip_id", "file_path"],
            lambda a: {
                "exported": api.color.export_lut(
                    s(a, "clip_id", ""), s(a, "file_path", ""),
                    s(a, "size", "33ptcube"),
                )
            },
        ),
        tool(
            "list_color_groups",
            "List color groups (shared pre/post-clip grade containers).",
            None, None,
            lambda a: {"groups": api.color.list_color_groups()},
        ),
        tool(
            "create_color_group",
            "Create a color group for shared grading across many clips.",
            {"name": {"type": "string"}}, ["name"],
            lambda a: {"created":
                       api.color.create_color_group(s(a, "name", ""))},
        ),
        tool(
            "delete_color_group",
            "Delete a color group (clips become ungrouped).",
            {"name": {"type": "string"}}, ["name"],
            lambda a: {"deleted":
                       api.color.delete_color_group(s(a, "name", ""))},
        ),
        tool(
            "assign_to_color_group",
            "Assign a clip to a color group.",
            {
                "clip_id": {"type": "string"},
                "group_name": {"type": "string"},
            },
            ["clip_id", "group_name"],
            lambda a: {
                "assigned": api.color.assign_to_color_group(
                    s(a, "clip_id", ""), s(a, "group_name", "")
                )
            },
        ),
        tool(
            "remove_from_color_group",
            "Remove a clip from its color group.",
            {"clip_id": {"type": "string"}}, ["clip_id"],
            lambda a: {
                "removed": api.color.remove_from_color_group(
                    s(a, "clip_id", "")
                )
            },
        ),
        tool(
            "list_gallery_albums",
            "List gallery still albums (reference frames, look libraries).",
            None, None,
            lambda a: {"albums": api.color.list_gallery_albums()},
        ),
        tool(
            "create_gallery_album",
            "Create a new still album in the gallery.",
            {"name": {"type": "string"}}, None,
            lambda a: api.color.create_gallery_album(s(a, "name")),
        ),
        tool(
            "export_gallery_stills",
            "Export stills of a gallery album (or the current album) as "
            "image files.",
            {
                "folder_path": {"type": "string"},
                "prefix": {"type": "string"},
                "format": {"type": "string",
                            "enum": ["png", "jpg", "tif", "dpx", "bmp",
                                     "ppm", "xpm", "cin", "drx"]},
                "album_name": {"type": "string"},
            },
            ["folder_path", "prefix"],
            lambda a: {
                "exported": api.color.export_gallery_stills(
                    s(a, "folder_path", ""), s(a, "prefix", ""),
                    s(a, "format", "png"), s(a, "album_name"),
                )
            },
        ),
    ]
