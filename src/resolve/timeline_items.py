from __future__ import annotations

from typing import Any

from src.resolve.base import DomainAPI
from src.resolve.models import ClipInfo, FusionCompInfo, MarkerInfo, TakeInfo
from src.utils.exceptions import ClipError, TimelineError


class TimelineItemsAPI(DomainAPI):
    """Timeline items (clips on tracks): placement, deletion, transforms,
    takes, versions, markers/flags/colors, Fusion comps, smart tools."""

    def list_clips(self, timeline_name: str | None = None) -> list[ClipInfo]:
        tl: Any
        if timeline_name:
            project = self.project()
            tl = None
            for i in range(1, (project.GetTimelineCount() or 0) + 1):
                t = project.GetTimelineByIndex(i)
                if t is not None and str(t.GetName()) == timeline_name:
                    tl = t
                    break
            if tl is None:
                raise TimelineError(f'Timeline "{timeline_name}" not found')
        else:
            tl = self.timeline()

        result: list[ClipInfo] = []
        for track_type in ("video", "audio"):
            try:
                track_count = tl.GetTrackCount(track_type) or 0
            except Exception:
                track_count = 0
            for track_index in range(1, track_count + 1):
                items = self._safe_list(tl.GetItemListInTrack(track_type,
                                                              track_index))
                for item in items:
                    result.append(
                        ClipInfo(
                            id=str(item.GetUniqueId()),
                            name=str(item.GetName()),
                            track_type=track_type,
                            track_index=track_index,
                            start_frame=int(item.GetStart()),
                            end_frame=int(item.GetEnd()),
                            duration_frames=int(item.GetDuration()),
                        )
                    )
        return result

    def delete_clips(self, clip_ids: list[str], ripple: bool = False) -> int:
        items = [self.find_timeline_item(cid) for cid in clip_ids]
        ok = self.timeline().DeleteClips(items, ripple)
        if not ok:
            raise ClipError("Failed to delete clips")
        return len(items)

    def set_clips_linked(self, clip_ids: list[str], linked: bool) -> bool:
        items = [self.find_timeline_item(cid) for cid in clip_ids]
        ok = self.timeline().SetClipsLinked(items, linked)
        if not ok:
            raise ClipError("Failed to change link state")
        return linked

    def get_linked_items(self, clip_id: str) -> list[ClipInfo]:
        item = self.find_timeline_item(clip_id)
        linked = self._safe_list(item.GetLinkedItems())
        result = []
        for li in linked:
            track_type, track_index = li.GetTrackTypeAndIndex()
            result.append(
                ClipInfo(
                    id=str(li.GetUniqueId()),
                    name=str(li.GetName()),
                    track_type=str(track_type),
                    track_index=int(track_index),
                    start_frame=int(li.GetStart()),
                    end_frame=int(li.GetEnd()),
                    duration_frames=int(li.GetDuration()),
                )
            )
        return result

    def get_item_property(self, clip_id: str, key: str | None = None) -> Any:
        item = self.find_timeline_item(clip_id)
        return item.GetProperty(key)

    def set_item_properties(self, clip_id: str,
                            properties: dict[str, Any]) -> dict[str, bool]:
        item = self.find_timeline_item(clip_id)
        results: dict[str, bool] = {}
        for key, value in properties.items():
            results[key] = bool(item.SetProperty(key, value))
        failed = [k for k, v in results.items() if not v]
        if failed:
            raise ClipError(f"Resolve rejected properties: {failed}")
        return results

    COMPOSITE_MODES = [
        "normal", "add", "subtract", "diff", "multiply", "screen",
        "overlay", "hardlight", "softlight", "darken", "lighten",
        "color_dodge", "color_burn", "exclusion", "hue", "saturate",
        "colorize", "luma_mask", "divide", "linear_dodge", "linear_burn",
        "linear_light", "vivid_light", "pin_light", "hard_mix",
        "lighter_color", "darker_color", "foreground", "alpha",
        "inverted_alpha", "lum", "inverted_lum",
    ]

    def composite_mode_value(self, mode_name: str) -> int:
        attr = "COMPOSITE_" + mode_name.upper()
        value = getattr(self.resolve, attr, None)
        if value is None:
            raise ClipError(
                f"Unknown composite mode '{mode_name}'. "
                f"Choose from {self.COMPOSITE_MODES}"
            )
        return int(value)

    SCALING_MODES = ["use_project", "crop", "fit", "fill", "stretch"]

    def scaling_mode_value(self, mode_name: str) -> int:
        attr = "SCALE_" + mode_name.upper()
        value = getattr(self.resolve, attr, None)
        if value is None:
            raise ClipError(
                f"Unknown scaling mode '{mode_name}'. "
                f"Choose from {self.SCALING_MODES}"
            )
        return int(value)

    def set_clip_enabled(self, clip_id: str, enabled: bool) -> bool:
        item = self.find_timeline_item(clip_id)
        ok = item.SetClipEnabled(enabled)
        if not ok:
            raise ClipError("Failed to change clip enabled state")
        return enabled

    def set_clip_color(self, clip_id: str, color: str | None) -> bool:
        item = self.find_timeline_item(clip_id)
        if color is None or color.lower() == "clear":
            ok = item.ClearClipColor()
        else:
            ok = item.SetClipColor(color)
        if not ok:
            raise ClipError("Failed to set clip color")
        return True

    def add_flag(self, clip_id: str, color: str) -> bool:
        ok = self.find_timeline_item(clip_id).AddFlag(color)
        if not ok:
            raise ClipError("Failed to add flag")
        return True

    def clear_flags(self, clip_id: str, color: str = "All") -> bool:
        return bool(self.find_timeline_item(clip_id).ClearFlags(color))

    def get_markers(self, clip_id: str) -> list[MarkerInfo]:
        markers = self.find_timeline_item(clip_id).GetMarkers() or {}
        result = []
        for frame, data in markers.items():
            result.append(
                MarkerInfo(
                    frame=int(frame),
                    color=str(data.get("color", "")),
                    name=str(data.get("name", "")),
                    note=str(data.get("note", "")),
                    duration=int(data.get("duration", 1)),
                    custom_data=str(data.get("customData", "")),
                )
            )
        return result

    def add_marker(self, clip_id: str, frame: int, color: str, name: str,
                   note: str = "", duration: int = 1) -> bool:
        ok = self.find_timeline_item(clip_id).AddMarker(
            float(frame), color, name, note, float(duration), ""
        )
        if not ok:
            raise ClipError(f"Failed to add marker at frame {frame}")
        return True

    def delete_markers(self, clip_id: str, color: str = "All") -> bool:
        return bool(self.find_timeline_item(clip_id).DeleteMarkersByColor(color))

    def add_take(self, clip_id: str, media_pool_item_id: str,
                 start_frame: int | None = None,
                 end_frame: int | None = None) -> bool:
        item = self.find_timeline_item(clip_id)
        mpi = self.find_media_pool_item(media_pool_item_id)
        args: tuple[Any, ...] = (mpi,)
        if start_frame is not None and end_frame is not None:
            args += (start_frame, end_frame)
        ok = item.AddTake(*args)
        if not ok:
            raise ClipError("Failed to add take")
        return True

    def list_takes(self, clip_id: str) -> list[TakeInfo]:
        item = self.find_timeline_item(clip_id)
        count = item.GetTakesCount() or 0
        if count == 0:
            return []
        selected = item.GetSelectedTakeIndex() or 0
        takes = []
        for idx in range(1, count + 1):
            info = item.GetTakeByIndex(idx) or {}
            take = TakeInfo(
                index=idx,
                start_frame=int(info.get("startFrame", 0)),
                end_frame=int(info.get("endFrame", 0)),
            )
            mpi = info.get("mediaPoolItem")
            if mpi is not None:
                try:
                    take.media_pool_item_id = str(mpi.GetUniqueId())
                except Exception:
                    pass
            if idx == selected:
                take.selected = True
            takes.append(take)
        return takes

    def select_take(self, clip_id: str, index: int,
                    finalize: bool = True) -> bool:
        item = self.find_timeline_item(clip_id)
        ok = item.SelectTakeByIndex(index)
        if not ok:
            raise ClipError(f"Failed to select take {index}")
        if finalize:
            ok = item.FinalizeTake()
            if not ok:
                raise ClipError("Failed to finalize take selection")
        return True

    def delete_take(self, clip_id: str, index: int) -> bool:
        ok = self.find_timeline_item(clip_id).DeleteTakeByIndex(index)
        if not ok:
            raise ClipError(f"Failed to delete take {index}")
        return True

    def list_color_versions(self, clip_id: str,
                            version_type: int = 0) -> list[str]:
        names = self.find_timeline_item(clip_id).GetVersionNameList(version_type)
        return [str(n) for n in (names or [])]

    def add_color_version(self, clip_id: str, name: str,
                          version_type: int = 0) -> bool:
        ok = self.find_timeline_item(clip_id).AddVersion(name, version_type)
        if not ok:
            raise ClipError(f'Failed to add color version "{name}"')
        return True

    def load_color_version(self, clip_id: str, name: str,
                           version_type: int = 0) -> bool:
        ok = self.find_timeline_item(clip_id).LoadVersionByName(
            name, version_type
        )
        if not ok:
            raise ClipError(f'Failed to load color version "{name}"')
        return True

    def delete_color_version(self, clip_id: str, name: str,
                             version_type: int = 0) -> bool:
        ok = self.find_timeline_item(clip_id).DeleteVersionByName(
            name, version_type
        )
        if not ok:
            raise ClipError(f'Failed to delete color version "{name}"')
        return True

    def list_fusion_comps(self, clip_id: str) -> list[FusionCompInfo]:
        item = self.find_timeline_item(clip_id)
        count = item.GetFusionCompCount() or 0
        names = item.GetFusionCompNameList() or []
        result = []
        for idx in range(1, count + 1):
            name = str(names[idx - 1]) if idx <= len(names) else f"Comp{idx}"
            tool_count = 0
            comp = item.GetFusionCompByIndex(idx)
            if comp is not None:
                try:
                    tool_count = len(comp.GetToolList() or {})
                except Exception:
                    pass
            result.append(FusionCompInfo(name=name, index=idx,
                                         tool_count=tool_count))
        return result

    def add_fusion_comp(self, clip_id: str) -> FusionCompInfo:
        item = self.find_timeline_item(clip_id)
        before = set(str(n) for n in (item.GetFusionCompNameList() or []))
        comp = item.AddFusionComp()
        if comp is None:
            raise ClipError("Failed to add Fusion composition")
        after = [str(n) for n in (item.GetFusionCompNameList() or [])]
        new_names = [n for n in after if n not in before]
        name = new_names[0] if new_names else f"Comp{len(after)}"
        return FusionCompInfo(name=name, index=len(after), tool_count=0)

    def delete_fusion_comp(self, clip_id: str, comp_name: str) -> bool:
        item = self.find_timeline_item(clip_id)
        try:
            ok = item.DeleteFusionCompByName(comp_name)
        except Exception as e:
            raise ClipError(f"Failed to delete Fusion comp: {e}") from e
        if not ok:
            raise ClipError(f'Failed to delete Fusion comp "{comp_name}" '
                            "(known Resolve quirk when comp names are None)")
        return True

    def import_fusion_comp(self, clip_id: str, file_path: str) -> FusionCompInfo:
        item = self.find_timeline_item(clip_id)
        comp = item.ImportFusionComp(file_path)
        if comp is None:
            raise ClipError(
                f'Failed to import Fusion comp from "{file_path}"'
            )
        names = [str(n) for n in (item.GetFusionCompNameList() or [])]
        return FusionCompInfo(name=names[-1] if names else "?",
                              index=len(names), tool_count=0)

    def export_fusion_comp(self, clip_id: str, file_path: str,
                           comp_index: int = 1) -> bool:
        item = self.find_timeline_item(clip_id)
        ok = item.ExportFusionComp(file_path, comp_index)
        if not ok:
            raise ClipError(f"Failed to export Fusion comp {comp_index}")
        return True

    def stabilize(self, clip_id: str) -> bool:
        ok = self.find_timeline_item(clip_id).Stabilize()
        if not ok:
            raise ClipError("Stabilization failed (check Color page settings)")
        return True

    def smart_reframe(self, clip_id: str) -> bool:
        ok = self.find_timeline_item(clip_id).SmartReframe()
        if not ok:
            raise ClipError("Smart Reframe failed")
        return True

    def create_magic_mask(self, clip_id: str, mode: str = "BI") -> bool:
        valid = {"F": "forward", "B": "backward", "BI": "bidirectional"}
        mode_key = mode.upper()
        if mode_key not in valid:
            raise ClipError(f"mode must be one of {sorted(valid)}")
        ok = self.find_timeline_item(clip_id).CreateMagicMask(mode_key)
        if not ok:
            raise ClipError("Magic Mask creation failed")
        return True

    def regenerate_magic_mask(self, clip_id: str) -> bool:
        ok = self.find_timeline_item(clip_id).RegenerateMagicMask()
        if not ok:
            raise ClipError("Magic Mask regeneration failed")
        return True

    def export_lut(self, clip_id: str, file_path: str,
                   lut_size: str = "33ptcube") -> bool:
        size_map = {
            "17ptcube": "EXPORT_LUT_17PTCUBE",
            "33ptcube": "EXPORT_LUT_33PTCUBE",
            "65ptcube": "EXPORT_LUT_65PTCUBE",
            "panasonicvlut": "EXPORT_LUT_PANASONICVLUT",
        }
        key = lut_size.lower()
        if key not in size_map:
            raise ClipError(f"lut_size must be one of {sorted(size_map)}")
        export_type = getattr(self.resolve, size_map[key])
        ok = self.find_timeline_item(clip_id).ExportLUT(export_type, file_path)
        if not ok:
            raise ClipError(f"Failed to export LUT to {file_path}")
        return True

    def update_sidecar(self, clip_id: str) -> bool:
        ok = self.find_timeline_item(clip_id).UpdateSidecar()
        if not ok:
            raise ClipError("No BRAW/RMD sidecar to update for this clip")
        return True
