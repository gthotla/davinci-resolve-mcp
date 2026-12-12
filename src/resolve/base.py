from __future__ import annotations

from typing import Any

from src.resolve.connection import ResolveConnection
from src.utils.exceptions import ClipError, ProjectError, TimelineError


class DomainAPI:
    """Base class for all Resolve domain wrappers.

    Provides shared accessors that lazily connect, fetch the current
    project/timeline, and locate timeline items by unique id.
    """

    def __init__(self, connection: ResolveConnection) -> None:
        self._connection = connection

    @property
    def resolve(self) -> Any:
        return self._connection.resolve

    @property
    def project_manager(self) -> Any:
        return self._connection.project_manager

    def project(self) -> Any:
        project = self.project_manager.GetCurrentProject()
        if project is None:
            raise ProjectError("No project is currently open in Resolve")
        return project

    def timeline(self) -> Any:
        tl = self.project().GetCurrentTimeline()
        if tl is None:
            raise TimelineError("No timeline is currently open")
        return tl

    def media_pool(self) -> Any:
        return self.project().GetMediaPool()

    def find_timeline_item(self, clip_id: str) -> Any:
        tl = self.timeline()
        for track_type in ("video", "audio", "subtitle"):
            try:
                count = tl.GetTrackCount(track_type) or 0
            except Exception:
                count = 0
            for idx in range(1, count + 1):
                items = self._safe_list(tl.GetItemListInTrack(track_type, idx))
                for item in items:
                    if str(item.GetUniqueId()) == str(clip_id):
                        return item
        raise ClipError(f'Clip with id "{clip_id}" not found on current timeline')

    def find_timeline_item_optional(self, clip_id: str) -> Any | None:
        try:
            return self.find_timeline_item(clip_id)
        except ClipError:
            return None

    def find_media_pool_item(self, item_id: str) -> Any:
        from src.utils.exceptions import MediaPoolError

        root = self.media_pool().GetRootFolder()
        candidates = (
            self._safe_list(root.GetClipList())
            + [
                c
                for sub in self._safe_list(root.GetSubFolderList())
                for c in self._safe_list(sub.GetClipList())
            ]
        )
        for candidate in candidates:
            try:
                if str(candidate.GetUniqueId()) == str(item_id):
                    return candidate
            except Exception:
                continue
        raise MediaPoolError(f'Media pool item "{item_id}" not found')

    @staticmethod
    def _safe_list(value: Any) -> list[Any]:
        return list(value) if value else []

    @staticmethod
    def _require_ok(result: Any, error: Exception) -> None:
        if not result:
            raise error
