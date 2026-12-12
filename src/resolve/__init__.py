"""Typed Python wrappers around the DaVinci Resolve scripting API.

All access to Resolve goes through :class:`ResolveAPI`, which composes one
wrapper object per domain (projects, media pool, timelines, clips, color,
fusion, deliver). Raw Resolve objects are never exposed to tool handlers.
"""

from __future__ import annotations

from src.resolve.color import ColorAPI
from src.resolve.connection import ResolveConnection
from src.resolve.deliver import DeliverAPI
from src.resolve.fusion import FusionAPI
from src.resolve.media_pool import MediaPoolAPI
from src.resolve.models import (
    BinInfo,
    ClipInfo,
    ClipProperties,
    ColorGrade,
    DatabaseInfo,
    FusionCompInfo,
    MarkerInfo,
    MediaPoolItemInfo,
    NodeInfo,
    ProjectInfo,
    RenderJobInfo,
    TakeInfo,
    TimelineInfo,
    TrackInfo,
)
from src.resolve.projects import ProjectsAPI
from src.resolve.timeline_items import TimelineItemsAPI
from src.resolve.timelines import TimelinesAPI

__all__ = [
    "ResolveAPI",
    "ResolveConnection",
    "BinInfo",
    "ClipInfo",
    "ClipProperties",
    "ColorGrade",
    "DatabaseInfo",
    "FusionCompInfo",
    "MarkerInfo",
    "MediaPoolItemInfo",
    "NodeInfo",
    "ProjectInfo",
    "RenderJobInfo",
    "TakeInfo",
    "TimelineInfo",
    "TrackInfo",
]


class ResolveAPI:
    """Facade over every DaVinci Resolve domain used by the MCP tools."""

    def __init__(self) -> None:
        self._connection = ResolveConnection()
        self.connection = self._connection
        self.projects = ProjectsAPI(self._connection)
        self.media_pool = MediaPoolAPI(self._connection)
        self.timelines = TimelinesAPI(self._connection)
        self.clips = TimelineItemsAPI(self._connection)
        self.color = ColorAPI(self._connection)
        self.fusion = FusionAPI(self._connection)
        self.deliver = DeliverAPI(self._connection)

    def open_page(self, page: str) -> bool:
        return self._connection.open_page(page)

    def current_page(self) -> str | None:
        return self._connection.current_page()

    def version_string(self) -> str:
        return self._connection.version_string()
