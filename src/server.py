from __future__ import annotations

from pathlib import Path
from typing import Any

from mcp.server import Server
from mcp.server.models import InitializationOptions
from mcp.types import (
    GetPromptResult,
    Prompt,
    PromptArgument,
    PromptMessage,
    Resource,
    ServerCapabilities,
    TextContent,
    TextResourceContents,
    Tool,
)

from src.resolve import ResolveAPI
from src.tools import (
    audio_subs,
    clips,
    color,
    deliver,
    fusion,
    media,
    projects,
    smart_ops,
    timeline_edit,
)
from src.utils.logger import setup_logger

logger = setup_logger(__name__)

PLAYBOOK_PATH = Path(__file__).resolve().parent.parent / "docs" / "editing_playbook.md"


def _collect_tools(api: ResolveAPI) -> list[dict]:
    tools: list[dict] = []
    for module in (
        projects,
        media,
        timeline_edit,
        clips,
        color,
        fusion,
        audio_subs,
        deliver,
        smart_ops,
    ):
        tools.extend(module.get_tools(api))
    return tools


class ResolveMCPServer:
    def __init__(self) -> None:
        self.api = ResolveAPI()
        self._tools = _collect_tools(self.api)
        logger.info("Registered %d MCP tools", len(self._tools))
        self._tool_map: dict[str, Any] = {
            t["name"]: t["handler"] for t in self._tools
        }

        self.server = Server("resolve-mcp")

        @self.server.list_tools()
        async def list_tools() -> list[Tool]:
            return [
                Tool(
                    name=t["name"],
                    description=t["description"],
                    inputSchema=t.get(
                        "inputSchema", {"type": "object", "properties": {}}
                    ),
                )
                for t in self._tools
            ]

        @self.server.call_tool()
        async def call_tool(name: str, arguments: dict) -> list[TextContent]:
            handler = self._tool_map.get(name)
            if handler is None:
                raise ValueError(f"Unknown tool: {name}")
            result = await handler(arguments or {})
            import json

            return [TextContent(type="text", text=json.dumps(result,
                                                            default=str))]
        self._register_prompts()
        self._register_resources()

    def _register_prompts(self) -> None:
        @self.server.list_prompts()
        async def list_prompts() -> list[Prompt]:
            return [
                Prompt(
                    name="edit_grammar",
                    description="Reference of professional editing "
                    "terminology and which MCP tool implements each move "
                    "(three-point editing, ripple, J/L-cuts...)",
                    arguments=[],
                ),
                Prompt(
                    name="rough_cut",
                    description="Guided rough-cut pass over the current "
                    "timeline (assembly review, pacing, structure notes).",
                    arguments=[
                        PromptArgument(
                            name="target_duration",
                            description="Target runtime e.g. '90 seconds'",
                            required=False,
                        )
                    ],
                ),
                Prompt(
                    name="fine_cut",
                    description="Frame-accurate fine-cut checklist: trims, "
                    "split edits, continuity, B-roll coverage.",
                    arguments=[],
                ),
                Prompt(
                    name="picture_lock",
                    description="Pre-picture-lock review and lock procedure "
                    "(duplicate timeline backup, marker the lock).",
                    arguments=[],
                ),
                Prompt(
                    name="color_pass",
                    description="Color workflow: balance shots, match "
                    "scenes, apply looks via CDL/LUTs, save versions.",
                    arguments=[
                        PromptArgument(
                            name="look",
                            description="Desired look e.g. cinematic, warm "
                            "documentary, vintage",
                            required=False,
                        )
                    ],
                ),
                Prompt(
                    name="finish_and_deliver",
                    description="Finishing pass: subtitles, QC markers, "
                    "render configuration and export to delivery specs.",
                    arguments=[
                        PromptArgument(
                            name="platform",
                            description="Delivery target: youtube, instagram, "
                            "broadcast, cinema...",
                            required=False,
                        )
                    ],
                ),
            ]

        @self.server.get_prompt()
        async def get_prompt(
            name: str, arguments: dict[str, str] | None
        ) -> GetPromptResult:
            args = arguments or {}
            prompts = {
                "edit_grammar": (
                    "Editing grammar reference",
                    "You are a senior video editor working inside DaVinci "
                    "Resolve through the resolve-mcp tools. Use this grammar "
                    "when the user speaks in editorial terms:\n"
                    "- three-point edit: set source marks on a media pool "
                    "item (set_source_marks), move playhead or set timeline "
                    "marks, then place_media.\n"
                    "- ripple delete: delete_clips with ripple=true (closes "
                    "the gap); without ripple leaves a black gap.\n"
                    "- J-cut: place_media the next clip's AUDIO earlier than "
                    "its VIDEO (media_type='audio' at an earlier record_frame).\n"
                    "- L-cut: previous clip's audio extends over the next "
                    "shot's picture (place_media audio with later out point).\n"
                    "- B-roll coverage: place_media broll item onto a higher "
                    "video track_index above dialogue.\n"
                    "- picture lock: duplicate_timeline as backup before "
                    "sound/color; after lock only grades/Fusion change.\n"
                    "- match shots: copy_grade from hero clip to others.\n"
                    "- alternate takes: add_take/select_take per clip.\n"
                    "Always confirm destructive operations (delete_clips, "
                    "delete_timeline) with the user first.",
                ),
                "rough_cut": (
                    "Rough cut pass",
                    f"Guide a ROUGH CUT pass. Target duration: "
                    f"{args.get('target_duration', 'not specified')}.\n"
                    "1. get_current_timeline and list_clips — build a mental "
                    "assembly order.\n"
                    "2. Analyze pacing from shot durations; flag shots that "
                    "drag (>8s static) or flash (<10 frames).\n"
                    "3. Propose structural moves (reorders, lifts) BEFORE "
                    "executing; execute only what the user approves.\n"
                    "4. Add markers for sections needing attention "
                    "(add_marker with notes).",
                ),
                "fine_cut": (
                    "Fine cut checklist",
                    "Work a FINE CUT pass frame by frame:\n"
                    "1. get_clip_details on suspect cuts; check exact frame "
                    "positions.\n"
                    "2. Tighten pauses by trimming heads/tails via "
                    "place_media re-edits or ripple deletes.\n"
                    "3. Suggest split edits (J/L-cuts) where audio leads or "
                    "trails would smooth scene changes; implement with "
                    "place_media media_type splits.\n"
                    "4. Verify continuity of screen direction and eyelines "
                    "by exporting stills (export_frame_still) around cuts.",
                ),
                "picture_lock": (
                    "Picture lock procedure",
                    "Prepare PICTURE LOCK:\n"
                    "1. duplicate_timeline name '<current> LOCKED' as the "
                    "safety copy.\n"
                    "2. Confirm no pending markers marked TODO remain "
                    "(list_markers).\n"
                    "3. Lock tracks (lock_track) to prevent accidental "
                    "changes.\n"
                    "4. Announce that sound mix, color and VFX may now "
                    "proceed against the locked cut.",
                ),
                "color_pass": (
                    "Color grading pass",
                    f"Run a COLOR PASS targeting look: "
                    f"'{args.get('look', 'cinematic')}'.\n"
                    "1. list_clips then list_color_nodes per shot to map the "
                    "grade state.\n"
                    "2. Balance each shot neutrally first (apply_cdl_grade "
                    "lift/gamma/gain near neutral).\n"
                    "3. Match shots within scenes using copy_grade from the "
                    "hero shot.\n"
                    "4. Apply the creative look conservatively; keep "
                    "saturation 0.8-1.1.\n"
                    "5. Save each look as add_color_version so alternatives "
                    "remain one call away.",
                ),
                "finish_and_deliver": (
                    "Finishing & delivery",
                    f"FINISH for platform: {args.get('platform', 'youtube')}.\n"
                    "1. Captions: create_subtitles_from_audio with a preset "
                    "matching the platform.\n"
                    "2. QC: scan list_markers for unresolved flags.\n"
                    "3. Deliver: list_render_formats/list_render_codecs, "
                    "configure_render with platform specs (YouTube 1080p/"
                    "H.264/High, vertical platforms use smart_reframe "
                    "first), add_render_job, start_rendering, then poll "
                    "get_render_job_status until done.",
                ),
            }
            if name not in prompts:
                raise ValueError(f"Unknown prompt: {name}")
            description, text = prompts[name]
            return GetPromptResult(
                description=description,
                messages=[PromptMessage(role="user",
                                        content=TextContent(type="text",
                                                            text=text))],
            )

    def _register_resources(self) -> None:
        @self.server.list_resources()
        async def list_resources() -> list[Resource]:
            return [
                Resource(
                    uri="edit-grammar://playbook",
                    name="Editing Playbook",
                    description="Professional editing terminology mapped to "
                    "resolve-mcp tools, plus Resolve API constraints.",
                    mimeType="text/markdown",
                )
            ]

        @self.server.read_resource()
        async def read_resource(uri: str) -> TextResourceContents:
            if str(uri) != "edit-grammar://playbook":
                raise ValueError(f"Unknown resource: {uri}")
            try:
                text = PLAYBOOK_PATH.read_text(encoding="utf-8")
            except OSError:
                text = "# Editing Playbook\n(see docs/editing_playbook.md)"
            return TextResourceContents(
                uri=uri,
                mimeType="text/markdown",
                text=text,
            )

    async def run_stdio(self) -> None:
        from mcp.server.stdio import stdio_server

        logger.info("Resolve MCP server starting in stdio mode...")
        logger.info("Waiting for MCP client to connect on stdin/stdout")
        async with stdio_server() as (read_stream, write_stream):
            logger.info("MCP client connected, starting protocol")
            await self.server.run(
                read_stream,
                write_stream,
                InitializationOptions(
                    server_name="resolve-mcp",
                    server_version="0.2.0",
                    capabilities=ServerCapabilities(
                        prompts={}, resources={}, tools={}
                    ),
                ),
            )

    async def run_http(self, host: str = "127.0.0.1", port: int = 8000) -> None:
        from mcp.server.http import http_server

        async with http_server(host=host, port=port):
            await self.server.run(
                None,
                None,
                InitializationOptions(
                    server_name="resolve-mcp",
                    server_version="0.2.0",
                    capabilities=ServerCapabilities(
                        prompts={}, resources={}, tools={}
                    ),
                ),
            )
