from __future__ import annotations

import json
from typing import Any
from unittest.mock import MagicMock

import pytest

from src.resolve import ResolveAPI
from src.tools import (
    clips,
    color,
    deliver,
    fusion,
    media,
    projects,
    smart_ops,
    timeline_edit,
)
from tests.conftest import make_clip, track_counts


@pytest.fixture
def api(mock_dvr_module: Any) -> ResolveAPI:
    app = ResolveAPI()
    app.connection._resolve = MagicMock()
    pm = MagicMock()
    project = MagicMock()
    timeline = MagicMock()
    pm.GetCurrentProject.return_value = project
    project.GetCurrentTimeline.return_value = timeline
    app.connection._project_manager = pm
    return app


def _all_tools(api: ResolveAPI) -> dict[str, dict]:
    registry: dict[str, dict] = {}
    for module in (projects, media, timeline_edit, clips, color, fusion,
                   deliver, smart_ops):
        for t in module.get_tools(api):
            assert t["name"] not in registry, f"duplicate {t['name']}"
            registry[t["name"]] = t
    return registry


class TestToolRegistry:
    def test_no_duplicate_names(self, api: ResolveAPI) -> None:
        names = list(_all_tools(api))
        assert len(names) > 70

    def test_schemas_are_objects(self, api: ResolveAPI) -> None:
        for t in _all_tools(api).values():
            assert t["inputSchema"]["type"] == "object"
            assert isinstance(t["inputSchema"]["properties"], dict)


class TestHandlers:
    @pytest.mark.asyncio
    async def test_list_clips_handler(self, api: ResolveAPI) -> None:
        track_counts(api.timelines.timeline(), video=1)
        api.timelines.timeline().GetItemListInTrack.return_value = [
            make_clip("c1")
        ]
        handler = _all_tools(api)["list_clips"]["handler"]
        result = json.loads(json.dumps(await handler({}), default=str))
        assert result["ok"] is True
        assert result["clips"][0]["id"] == "c1"

    @pytest.mark.asyncio
    async def test_error_guarding_returns_ok_false(
        self, api: ResolveAPI
    ) -> None:
        handler = _all_tools(api)["get_clip_details"]["handler"]
        result = await handler({"clip_id": "ghost"})
        assert result["ok"] is False
        assert "not found" in result["error"]

    @pytest.mark.asyncio
    async def test_apply_cdl_grade_handler(self, api: ResolveAPI) -> None:
        clip = make_clip("c1")
        clip.SetCDL.return_value = True
        track_counts(api.timelines.timeline(), video=1)
        api.timelines.timeline().GetItemListInTrack.return_value = [clip]
        handler = _all_tools(api)["apply_cdl_grade"]["handler"]
        result = await handler({
            "clip_id": "c1",
            "lift": [0.02, 0.01, 0.0],
            "gamma": [1.1, 1.0, 0.95],
            "gain": [1.0, 1.0, 0.98],
            "saturation": 0.85,
        })
        assert result["ok"] is True
        cdl = clip.SetCDL.call_args[0][0]
        assert cdl["Saturation"] == "0.85"

    @pytest.mark.asyncio
    async def test_place_media_handler(self, api: ResolveAPI) -> None:
        root = MagicMock()
        root.GetClipList.return_value = []
        item = MagicMock()
        item.GetUniqueId.return_value = "mp-1"
        sub = MagicMock()
        sub.GetClipList.return_value = [item]
        sub.GetSubFolderList.return_value = []
        root.GetSubFolderList.return_value = [sub]
        media_pool = MagicMock()
        media_pool.GetRootFolder.return_value = root
        media_pool.AppendToTimeline.return_value = True
        api.projects.project().GetMediaPool.return_value = media_pool

        handler = _all_tools(api)["place_media"]["handler"]
        result = await handler({
            "placements": [{"item_id": "mp-1", "record_frame": 24}]
        })
        assert result["ok"] is True

    @pytest.mark.asyncio
    async def test_configure_render_defaults(self, api: ResolveAPI) -> None:
        project = api.projects.project()
        project.SetRenderSettings.return_value = True
        handler = _all_tools(api)["configure_render"]["handler"]
        result = await handler({
            "target_directory": "C:/out", "filename": "master"
        })
        assert result["ok"] is True
        settings = project.SetRenderSettings.call_args[0][0]
        assert settings["SelectAllFrames"] == 1
        assert settings["CustomName"] == "master"

    @pytest.mark.asyncio
    async def test_switch_page_handler(self, api: ResolveAPI) -> None:
        api.connection._resolve.OpenPage.return_value = True
        handler = _all_tools(api)["switch_page"]["handler"]
        result = await handler({"page": "edit"})
        assert result["ok"] is True

    @pytest.mark.asyncio
    async def test_unexpected_exception_guarded(
        self, api: ResolveAPI
    ) -> None:
        def boom(args: dict) -> dict:
            raise RuntimeError("kaboom")

        from src.tools._common import tool

        wrapped = tool("boom_tool", "test", None, None, boom)
        result = await wrapped["handler"]({})
        assert result["ok"] is False
        assert "kaboom" in result["error"]
