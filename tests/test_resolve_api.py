from __future__ import annotations

from src.resolve_api import (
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


def test_back_compat_exports() -> None:
    """Verify legacy src.resolve_api shim exposes all refactored symbols."""
    api = ResolveAPI()
    assert isinstance(api.connection, ResolveConnection)
    assert all(
        cls is not None
        for cls in (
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
    )


def test_color_grade_to_cdl() -> None:
    grade = ColorGrade(
        lift=[0.02, 0.01, 0.0],
        gamma=[1.1, 1.0, 0.95],
        gain=[1.0, 1.0, 0.98],
        saturation=0.85,
    )
    cdl = grade.to_cdl(node_index=2)
    assert cdl == {
        "NodeIndex": "2",
        "Slope": "1.0 1.0 0.98",
        "Offset": "0.02 0.01 0.0",
        "Power": "1.1 1.0 0.95",
        "Saturation": "0.85",
    }
