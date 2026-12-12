from __future__ import annotations

from typing import Any

from src.resolve.base import DomainAPI
from src.resolve.models import BinInfo, MediaPoolItemInfo, MarkerInfo
from src.utils.exceptions import MediaPoolError


class MediaPoolAPI(DomainAPI):
    """Media pool: bins, importing media, metadata, mattes, relinking,
    audio sync and transcription."""

    def root_folder(self) -> Any:
        return self.media_pool().GetRootFolder()

    def current_folder(self) -> Any:
        return self.media_pool().GetCurrentFolder() or self.root_folder()

    def list_bins(self) -> list[BinInfo]:
        folder = self.current_folder()
        result = []
        for sub in self._safe_list(folder.GetSubFolderList()):
            clips = self._safe_list(sub.GetClipList())
            subs = self._safe_list(sub.GetSubFolderList())
            uid = None
            try:
                uid = str(sub.GetUniqueId())
            except Exception:
                pass
            result.append(
                BinInfo(
                    name=str(sub.GetName()),
                    clip_count=len(clips),
                    subfolder_count=len(subs),
                    unique_id=uid,
                )
            )
        return result

    def create_bin(self, name: str) -> BinInfo:
        folder = self.current_folder()
        new_folder = self.media_pool().AddSubFolder(folder, name)
        if new_folder is None:
            raise MediaPoolError(f'Failed to create bin "{name}"')
        return BinInfo(name=name, clip_count=0, subfolder_count=0)

    def set_current_bin(self, bin_name: str) -> bool:
        for sub in self._safe_list(self.root_folder().GetSubFolderList()):
            if str(sub.GetName()) == bin_name:
                ok = self.media_pool().SetCurrentFolder(sub)
                if not ok:
                    raise MediaPoolError(f'Failed to open bin "{bin_name}"')
                return True
        raise MediaPoolError(f'Bin "{bin_name}" not found in media pool root')

    def delete_bins(self, names: list[str]) -> int:
        folder = self.current_folder()
        targets = []
        for sub in self._safe_list(folder.GetSubFolderList()):
            if str(sub.GetName()) in names:
                targets.append(sub)
        if not targets:
            raise MediaPoolError(f"No matching bins found in current bin: {names}")
        ok = self.media_pool().DeleteFolders(targets)
        if not ok:
            raise MediaPoolError("Failed to delete bins")
        return len(targets)

    def list_clips(self) -> list[MediaPoolItemInfo]:
        folder = self.current_folder()
        return [self._item_info(item)
                for item in self._safe_list(folder.GetClipList())]

    def import_media(self, paths: list[str]) -> list[MediaPoolItemInfo]:
        created = self.media_pool().ImportMedia(paths)
        if not created:
            raise MediaPoolError(f"Failed to import media from {paths}")
        return [self._item_info(item) for item in self._safe_list(created)]

    def delete_media(self, item_ids: list[str]) -> int:
        items = self._resolve_items(item_ids)
        ok = self.media_pool().DeleteClips(items)
        if not ok:
            raise MediaPoolError("Failed to delete media pool clips")
        return len(items)

    def move_media_to_bin(self, item_ids: list[str], bin_name: str) -> int:
        items = self._resolve_items(item_ids)
        target = self._find_bin(bin_name)
        ok = self.media_pool().MoveClips(items, target)
        if not ok:
            raise MediaPoolError(f'Failed to move clips to bin "{bin_name}"')
        return len(items)

    def _find_bin(self, name: str) -> Any:
        for sub in self._safe_list(self.root_folder().GetSubFolderList()):
            if str(sub.GetName()) == name:
                return sub
        raise MediaPoolError(f'Bin "{name}" not found')

    def _resolve_items(self, item_ids: list[str]) -> list[Any]:
        wanted = {str(i) for i in item_ids}
        items = []
        all_items = (
            self._safe_list(self.root_folder().GetClipList())
            + [
                clip
                for sub in self._safe_list(self.root_folder().GetSubFolderList())
                for clip in self._safe_list(sub.GetClipList())
            ]
            + self._safe_list(self.current_folder().GetClipList())
        )
        seen: set[str] = set()
        for item in all_items:
            try:
                uid = str(item.GetUniqueId())
            except Exception:
                continue
            if uid in wanted and uid not in seen:
                items.append(item)
                seen.add(uid)
        missing = wanted - seen
        if missing:
            raise MediaPoolError(
                f'Media pool items not found: {sorted(missing)}'
            )
        return items

    @staticmethod
    def _item_info(item: Any) -> MediaPoolItemInfo:
        props: dict[str, Any] = {}
        try:
            raw_props = item.GetClipProperty()
            if isinstance(raw_props, dict):
                props = raw_props
        except Exception:
            pass
        flags: list[str] = []
        try:
            flags = [str(c) for c in (item.GetFlagList() or [])]
        except Exception:
            pass
        duration = props.get("Duration")
        info = MediaPoolItemInfo(
            id=str(item.GetUniqueId()),
            name=str(item.GetName()),
            file_path=str(props.get("File Path")) if props.get("File Path") else None,
            fps=_to_float(props.get("FPS")),
            clip_color=str(item.GetClipColor()) if item.GetClipColor() else None,
            flags=flags,
            properties=props,
        )
        if isinstance(duration, str) and duration:
            info.duration_frames = _timecode_like_to_frames(duration)
        return info

    def get_metadata(self, item_id: str, key: str | None = None) -> Any:
        item = self._single(item_id)
        if key is None:
            return dict(item.GetMetadata() or {})
        return item.GetMetadata(key)

    def set_metadata(self, item_id: str, metadata: dict[str, str]) -> bool:
        item = self._single(item_id)
        ok = item.SetMetadata(metadata)
        if not ok:
            raise MediaPoolError(f"Failed to set metadata on item {item_id}")
        return True

    def get_clip_property(self, item_id: str, key: str | None = None) -> Any:
        item = self._single(item_id)
        if key is None:
            return dict(item.GetClipProperty() or {})
        return item.GetClipProperty(key)

    def set_clip_property(self, item_id: str, key: str, value: str) -> bool:
        item = self._single(item_id)
        ok = item.SetClipProperty(key, value)
        if not ok:
            raise MediaPoolError(
                f'Failed to set clip property "{key}"="{value}" on {item_id}'
            )
        return True

    def set_clip_color(self, item_id: str, color: str | None) -> bool:
        item = self._single(item_id)
        if color is None or color.lower() == "clear":
            ok = item.ClearClipColor()
        else:
            ok = item.SetClipColor(color)
        if not ok:
            raise MediaPoolError(f"Failed to set clip color on {item_id}")
        return True

    def add_flag(self, item_id: str, color: str) -> bool:
        item = self._single(item_id)
        ok = item.AddFlag(color)
        if not ok:
            raise MediaPoolError(f"Failed to add flag to {item_id}")
        return True

    def clear_flags(self, item_id: str, color: str = "All") -> bool:
        item = self._single(item_id)
        return bool(item.ClearFlags(color))

    def get_markers(self, item_id: str) -> list[MarkerInfo]:
        item = self._single(item_id)
        markers = item.GetMarkers() or {}
        return [_marker_from_dict(frame, data) for frame, data in markers.items()]

    def add_marker(self, item_id: str, frame: int, color: str, name: str,
                   note: str = "", duration: int = 1,
                   custom_data: str = "") -> bool:
        item = self._single(item_id)
        ok = item.AddMarker(float(frame), color, name, note, float(duration),
                            custom_data)
        if not ok:
            raise MediaPoolError(f"Failed to add marker at frame {frame}")
        return True

    def delete_markers(self, item_id: str, color: str = "All") -> bool:
        item = self._single(item_id)
        return bool(item.DeleteMarkersByColor(color))

    def set_mark_in_out(self, item_id: str, mark_in: int, mark_out: int,
                        mark_type: str = "all") -> bool:
        item = self._single(item_id)
        ok = item.SetMarkInOut(mark_in, mark_out, mark_type)
        if not ok:
            raise MediaPoolError("Failed to set marks (in must be <= out)")
        return True

    def clear_mark_in_out(self, item_id: str, mark_type: str = "all") -> bool:
        item = self._single(item_id)
        return bool(item.ClearMarkInOut(mark_type))

    def get_mark_in_out(self, item_id: str) -> dict[str, dict[str, int]]:
        item = self._single(item_id)
        return dict(item.GetMarkInOut() or {})

    def auto_sync_audio(self, item_ids: list[str], sync_mode: str = "waveform",
                        channel: int = -1) -> bool:
        items = self._resolve_items(item_ids)
        kwargs: dict[str, Any] = {}
        resolve_obj = self.resolve
        if sync_mode == "waveform":
            kwargs[resolve_obj.AUDIO_SYNC_MODE] = resolve_obj.AUDIO_SYNC_WAVEFORM
            if channel != -1:
                kwargs[resolve_obj.AUDIO_SYNC_CHANNEL_NUMBER] = channel
        ok = self.media_pool().AutoSyncAudio(items, kwargs if kwargs else None)
        if not ok:
            raise MediaPoolError(
                "Audio sync failed (need at least one video and one audio clip)"
            )
        return True

    def transcribe(self, item_ids: list[str]) -> int:
        count = 0
        for item_id in item_ids:
            item = self._single(item_id)
            if bool(item.TranscribeAudio()):
                count += 1
        return count

    def clear_transcription(self, item_ids: list[str]) -> int:
        count = 0
        for item_id in item_ids:
            item = self._single(item_id)
            if bool(item.ClearTranscription()):
                count += 1
        return count

    def export_metadata_csv(self, file_path: str,
                            item_ids: list[str] | None = None) -> bool:
        args: tuple[Any, ...] = (file_path,)
        if item_ids:
            args += (self._resolve_items(item_ids),)
        ok = self.media_pool().ExportMetadata(*args)
        if not ok:
            raise MediaPoolError(f"Failed to export metadata to {file_path}")
        return True

    def relink_media(self, item_ids: list[str], folder_path: str) -> int:
        items = self._resolve_items(item_ids)
        ok = self.media_pool().RelinkClips(items, folder_path)
        if not ok:
            raise MediaPoolError(f"Failed to relink clips to {folder_path}")
        return len(items)

    def unlink_media(self, item_ids: list[str]) -> int:
        items = self._resolve_items(item_ids)
        ok = self.media_pool().UnlinkClips(items)
        if not ok:
            raise MediaPoolError("Failed to unlink clips")
        return len(items)

    def add_clip_mattes(self, item_id: str, paths: list[str],
                        stereo_eye: str | None = None) -> bool:
        item = self._single(item_id)
        args: tuple[Any, ...] = (item, paths)
        if stereo_eye:
            args += (stereo_eye,)
        ok = self.resolve.GetMediaStorage().AddClipMattesToMediaPool(*args)
        if not ok:
            raise MediaPoolError("Failed to add mattes")
        return True

    def get_matte_list(self, item_id: str) -> list[str]:
        item = self._single(item_id)
        return [str(p) for p in (self.media_pool().GetClipMatteList(item) or [])]

    def delete_mattes(self, item_id: str, paths: list[str]) -> bool:
        item = self._single(item_id)
        ok = self.media_pool().DeleteClipMattes(item, paths)
        if not ok:
            raise MediaPoolError("Failed to delete mattes")
        return True

    def _single(self, item_id: str) -> Any:
        return self._resolve_items([item_id])[0]


def _to_float(value: Any) -> float | None:
    try:
        return float(value)
    except (TypeError, ValueError):
        return None


def _timecode_like_to_frames(duration: str) -> int | None:
    parts = duration.replace(";", ":").split(":")
    if len(parts) != 4:
        return None
    try:
        h, m, s, f = (int(p) for p in parts)
    except ValueError:
        return None
    return ((h * 3600 + m * 60 + s) * 24) + f
