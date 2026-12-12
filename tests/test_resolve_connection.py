from __future__ import annotations

from unittest.mock import MagicMock

import pytest

from src.resolve import ResolveAPI
from src.utils.exceptions import ResolveConnectionError


class TestResolveConnection:
    def test_raises_when_resolve_unavailable(
        self, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        module = MagicMock()
        module.scriptapp.return_value = None
        monkeypatch.setitem(sys_modules_ref(), "DaVinciResolveScript", module)
        api = ResolveAPI()
        with pytest.raises(ResolveConnectionError):
            api.connection.resolve

    def test_lazy_connect_returns_object(self, mock_dvr_module: MagicMock) -> None:
        resolve_obj = MagicMock()
        mock_dvr_module.scriptapp.return_value = resolve_obj
        api = ResolveAPI()
        assert api.connection.resolve is resolve_obj

    def test_open_page_validates_name(self, connected) -> None:
        api = connected[0]
        with pytest.raises(ValueError):
            api.open_page("not-a-page")

    def test_open_page_calls_resolve(self, connected) -> None:
        api, resolve, _, _, _ = connected
        resolve.OpenPage.return_value = True
        assert api.open_page("color") is True
        resolve.OpenPage.assert_called_once_with("color")

    def test_current_page_none(self, connected) -> None:
        api, resolve, _, _, _ = connected
        resolve.GetCurrentPage.return_value = None
        assert api.current_page() is None


def sys_modules_ref() -> dict:
    import sys

    return sys.modules


class TestBaseDomainHelpers:
    def test_project_raises_when_none(self, mock_dvr_module: MagicMock) -> None:
        api = ResolveAPI()
        pm = MagicMock()
        pm.GetCurrentProject.return_value = None
        api.connection._resolve = MagicMock()
        api.connection._project_manager = pm
        from src.utils.exceptions import ProjectError

        with pytest.raises(ProjectError):
            api.projects.project()

    def test_timeline_raises_when_none(self, connected) -> None:
        api, _, _, project, _ = connected
        project.GetCurrentTimeline.return_value = None
        from src.utils.exceptions import TimelineError

        with pytest.raises(TimelineError):
            api.timelines.timeline()

    def test_find_media_pool_item_scans_bins(
        self, connected
    ) -> None:
        api, _, _, _, _ = connected
        root = MagicMock()
        sub = MagicMock()
        item = MagicMock()
        item.GetUniqueId.return_value = "mp-9"
        sub.GetClipList.return_value = [item]
        sub.GetSubFolderList.return_value = []
        root.GetClipList.return_value = []
        root.GetSubFolderList.return_value = [sub]

        media_pool = MagicMock()
        media_pool.GetRootFolder.return_value = root
        project = api.projects.project()
        project.GetMediaPool.return_value = media_pool

        found = api.timelines.find_media_pool_item("mp-9")
        assert found is item

    def test_find_media_pool_item_missing(
        self, connected
    ) -> None:
        api, _, _, _, _ = connected
        root = MagicMock()
        root.GetClipList.return_value = []
        root.GetSubFolderList.return_value = []
        media_pool = MagicMock()
        media_pool.GetRootFolder.return_value = root
        project = api.projects.project()
        project.GetMediaPool.return_value = media_pool

        from src.utils.exceptions import MediaPoolError

        with pytest.raises(MediaPoolError):
            api.timelines.find_media_pool_item("nope")
