"""Smart/AI-assisted tools powered by Resolve's built-in analysis."""

from __future__ import annotations

from typing import Any

from src.resolve import ResolveAPI
from src.tools._common import b, s, tool


def get_tools(api: ResolveAPI) -> list[dict[str, Any]]:
    return [
        tool(
            "stabilize_clip",
            "Stabilize shaky footage (analysis + smoothing, uses Color page "
            "stabilizer settings).",
            {"clip_id": {"type": "string"}}, ["clip_id"],
            lambda a: {"stabilized":
                       api.clips.stabilize(s(a, "clip_id", ""))},
        ),
        tool(
            "smart_reframe_clip",
            "Auto-reframe a clip to the timeline aspect ratio using AI "
            "subject tracking (e.g. 16:9 footage to vertical).",
            {"clip_id": {"type": "string"}}, ["clip_id"],
            lambda a: {"reframed":
                       api.clips.smart_reframe(s(a, "clip_id", ""))},
        ),
        tool(
            "create_magic_mask",
            "Create an AI Magic Mask on a clip to isolate people/objects "
            "for targeted grading or effects.",
            {
                "clip_id": {"type": "string"},
                "mode": {"type": "string",
                          "enum": ["F", "B", "BI"],
                          "description": "forward / backward / bidirectional"},
            },
            ["clip_id"],
            lambda a: {
                "created": api.clips.create_magic_mask(
                    s(a, "clip_id", ""), s(a, "mode", "BI")
                )
            },
        ),
        tool(
            "regenerate_magic_mask",
            "Recompute a clip's Magic Mask after settings changed.",
            {"clip_id": {"type": "string"}}, ["clip_id"],
            lambda a: {
                "regenerated": api.clips.regenerate_magic_mask(
                    s(a, "clip_id", "")
                )
            },
        ),
    ]
