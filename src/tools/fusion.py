"""Fusion composition tools: build comps programmatically or import .comp
files (the only path to keyframed animation via the API)."""

from __future__ import annotations

from typing import Any

from src.resolve import ResolveAPI
from src.tools._common import b, i, lst, s, tool


def get_tools(api: ResolveAPI) -> list[dict[str, Any]]:
    return [
        tool(
            "list_fusion_comps",
            "List Fusion compositions attached to a timeline clip.",
            {"clip_id": {"type": "string"}}, ["clip_id"],
            lambda a: {"comps": [
                c.__dict__ for c in api.clips.list_fusion_comps(
                    s(a, "clip_id", "")
                )
            ]},
        ),
        tool(
            "add_fusion_comp",
            "Attach a new empty Fusion composition to a timeline clip.",
            {"clip_id": {"type": "string"}}, ["clip_id"],
            lambda a: {
                "comp": api.clips.add_fusion_comp(s(a, "clip_id", "")).__dict__
            },
        ),
        tool(
            "delete_fusion_comp",
            "Delete a named Fusion composition from a clip.",
            {
                "clip_id": {"type": "string"},
                "comp_name": {"type": "string"},
            },
            ["clip_id", "comp_name"],
            lambda a: {
                "deleted": api.fusion.delete_comp(
                    s(a, "clip_id", ""), s(a, "comp_name", "")
                )
            },
        ),
        tool(
            "import_fusion_comp_file",
            "Import a .comp file onto a clip. THIS is how to get keyframe "
            "animation: author keyframes in the .comp text, then import.",
            {
                "clip_id": {"type": "string"},
                "file_path": {"type": "string"},
            },
            ["clip_id", "file_path"],
            lambda a: api.fusion.import_comp(
                s(a, "clip_id", ""), s(a, "file_path", "")
            ),
        ),
        tool(
            "export_fusion_comp_file",
            "Export a clip's Fusion comp to a .comp file for editing as "
            "text.",
            {
                "clip_id": {"type": "string"},
                "file_path": {"type": "string"},
                "comp_index": {"type": "integer"},
            },
            ["clip_id", "file_path"],
            lambda a: {
                "exported": api.fusion.export_comp(
                    s(a, "clip_id", ""), s(a, "file_path", ""),
                    i(a, "comp_index", 1),
                )
            },
        ),
        tool(
            "list_fusion_tools",
            "List the node tools inside a comp (id, name, RegID).",
            {
                "clip_id": {"type": "string"},
                "comp_index": {"type": "integer"},
            },
            ["clip_id"],
            lambda a: {
                "tools": api.fusion.list_tools(
                    s(a, "clip_id", ""), i(a, "comp_index", 1)
                )
            },
        ),
        tool(
            "add_fusion_tool",
            "Add a node to a comp by Fusion RegID "
            "(TextPlus, Merge, Background, Glow, Transform, Blur...).",
            {
                "clip_id": {"type": "string"},
                "reg_id": {"type": "string"},
                "comp_index": {"type": "integer"},
            },
            ["clip_id", "reg_id"],
            lambda a: api.fusion.add_tool(
                s(a, "clip_id", ""), s(a, "reg_id", ""),
                i(a, "comp_index", 1),
            ),
        ),
        tool(
            "delete_fusion_tool",
            "Delete one node from a comp by its tool name.",
            {
                "clip_id": {"type": "string"},
                "tool_name": {"type": "string"},
                "comp_index": {"type": "integer"},
            },
            ["clip_id", "tool_name"],
            lambda a: {
                "deleted": api.fusion.delete_tool(
                    s(a, "clip_id", ""), s(a, "tool_name", ""),
                    i(a, "comp_index", 1),
                )
            },
        ),
        tool(
            "set_fusion_input",
            "Set a static value on a comp node input. Static only — for "
            "animation use set_fusion_expression or import a .comp file.",
            {
                "clip_id": {"type": "string"},
                "tool_name": {"type": "string"},
                "input_name": {"type": "string"},
                "value": {"description": "number, string, array or boolean"},
                "comp_index": {"type": "integer"},
            },
            ["clip_id", "tool_name", "input_name", "value"],
            lambda a: {
                "set": api.fusion.set_input(
                    s(a, "clip_id", ""), s(a, "tool_name", ""),
                    s(a, "input_name", ""), a.get("value"),
                    i(a, "comp_index", 1),
                )
            },
        ),
        tool(
            "get_fusion_input",
            "Read the current value of a comp node input.",
            {
                "clip_id": {"type": "string"},
                "tool_name": {"type": "string"},
                "input_name": {"type": "string"},
                "comp_index": {"type": "integer"},
            },
            ["clip_id", "tool_name", "input_name"],
            lambda a: {
                "value": api.fusion.get_input(
                    s(a, "clip_id", ""), s(a, "tool_name", ""),
                    s(a, "input_name", ""), i(a, "comp_index", 1),
                )
            },
        ),
        tool(
            "set_fusion_expression",
            "Animate a comp parameter with an expression using 'time' in "
            "seconds (keyframes are not supported by the scripting API). "
            "Example: clamp((time-0.5)/1.0,0,1).",
            {
                "clip_id": {"type": "string"},
                "tool_name": {"type": "string"},
                "input_name": {"type": "string"},
                "expression": {"type": "string"},
                "comp_index": {"type": "integer"},
            },
            ["clip_id", "tool_name", "input_name", "expression"],
            lambda a: {
                "set": api.fusion.set_expression(
                    s(a, "clip_id", ""), s(a, "tool_name", ""),
                    s(a, "input_name", ""), s(a, "expression", ""),
                    i(a, "comp_index", 1),
                )
            },
        ),
        tool(
            "connect_fusion_tools",
            "Wire two nodes together, e.g. dest_input 'Input' (chain), "
            "'Foreground'/'Background' (Merge layers).",
            {
                "clip_id": {"type": "string"},
                "source_tool": {"type": "string"},
                "dest_tool": {"type": "string"},
                "dest_input": {"type": "string"},
                "comp_index": {"type": "integer"},
            },
            ["clip_id", "source_tool", "dest_tool"],
            lambda a: {
                "connected": api.fusion.connect_tools(
                    s(a, "clip_id", ""), s(a, "source_tool", ""),
                    s(a, "dest_tool", ""), s(a, "dest_input", "Input"),
                    i(a, "comp_index", 1),
                )
            },
        ),
        tool(
            "run_fusion_lua",
            "Run a Lua snippet inside the comp (for things like adding "
            "Follower modifiers). Return values are discarded by Resolve.",
            {
                "clip_id": {"type": "string"},
                "lua_code": {"type": "string"},
                "comp_index": {"type": "integer"},
            },
            ["clip_id", "lua_code"],
            lambda a: api.fusion.run_lua(
                s(a, "clip_id", ""), s(a, "lua_code", ""),
                i(a, "comp_index", 1),
            ),
        ),
    ]
