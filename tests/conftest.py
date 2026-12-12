from __future__ import annotations

import sys
from unittest.mock import MagicMock

import pytest

from src.resolve import ResolveAPI


@pytest.fixture
def mock_dvr_module(monkeypatch: pytest.MonkeyPatch) -> MagicMock:
    module = MagicMock()
    monkeypatch.setitem(sys.modules, "DaVinciResolveScript", module)
    return module


def _make_api() -> tuple[ResolveAPI, MagicMock, MagicMock]:
    api = ResolveAPI()
    resolve = MagicMock()
    project_manager = MagicMock()
    api.connection._resolve = resolve
    api.connection._project_manager = project_manager
    return api, resolve, project_manager


@pytest.fixture
def api(mock_dvr_module: MagicMock) -> ResolveAPI:
    api, _, _ = _make_api()
    return api


@pytest.fixture
def connected(api: ResolveAPI) -> tuple[ResolveAPI, MagicMock, MagicMock,
                                       MagicMock, MagicMock]:
    """API with current project and current timeline mocked."""
    project = MagicMock()
    timeline = MagicMock()
    api.connection._project_manager.GetCurrentProject.return_value = project
    project.GetCurrentTimeline.return_value = timeline
    return api, api.connection._resolve, api.connection._project_manager, \
        project, timeline


def make_clip(uid: str = "clip-1", name: str = "Test Clip",
              start: int = 0, end: int = 100) -> MagicMock:
    clip = MagicMock()
    clip.GetUniqueId.return_value = uid
    clip.GetName.return_value = name
    clip.GetStart.return_value = start
    clip.GetEnd.return_value = end
    clip.GetDuration.return_value = end - start
    return clip


def track_counts(timeline: MagicMock, video: int = 1, audio: int = 0,
                 subtitle: int = 0) -> None:
    def counts(track_type: str) -> int:
        return {"video": video, "audio": audio,
                "subtitle": subtitle}.get(track_type, 0)

    timeline.GetTrackCount.side_effect = counts
