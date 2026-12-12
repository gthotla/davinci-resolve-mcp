"""Back-compat shim.

The implementation moved to the :mod:`src.resolve` package. Existing
scripts (``grade_cinematic.py`` etc.) keep importing from here.
"""

from __future__ import annotations

from src.resolve import (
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
    ResolveAPI,
    ResolveConnection,
    TakeInfo,
    TimelineInfo,
    TrackInfo,
)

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
