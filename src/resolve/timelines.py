from __future__ import annotations

from typing import Any

from src.resolve.base import DomainAPI
from src.resolve.models import MarkerInfo, TimelineInfo, TrackInfo
from src.utils.exceptions import TimelineError


class TimelinesAPI(DomainAPI):
    """Timelines: create/duplicate/delete/import/export, tracks, markers,
    playhead control, scene-cut detection, subtitles."""

    def _tl_info(self, tl: Any) -> TimelineInfo:
        clip_count = 0
        for track_type in ("video", "audio"):
            tc = self._track_count(tl, track_type)
            for idx in range(1, tc + 1):
                clip_count += len(
                    self._safe_list(tl.GetItemListInTrack(track_type, idx))
                )
        fps = 24.0
        try:
            val = tl.GetSetting("timelineFrameRate")
            if val:
                fps = float(str(val).replace(" DF", "").strip())
        except Exception:
            pass
        uid = None
        try:
            uid = str(tl.GetUniqueId())
        except Exception:
            pass
        return TimelineInfo(
            name=str(tl.GetName()),
            track_count=self._track_count(tl, "video")
            + self._track_count(tl, "audio"),
            clip_count=clip_count,
            start_timecode=str(tl.GetStartTimecode() or "00:00:00:00"),
            fps=fps,
            resolution=self._resolution(tl),
            unique_id=uid,
        )

    @staticmethod
    def _track_count(tl: Any, track_type: str) -> int:
        try:
            return tl.GetTrackCount(track_type) or 0
        except Exception:
            return 0

    @staticmethod
    def _resolution(tl: Any) -> tuple[int, int]:
        try:
            w = int(float(str(tl.GetSetting("timelineResolutionWidth") or 0)))
            h = int(float(str(tl.GetSetting("timelineResolutionHeight") or 0)))
            return (w, h)
        except Exception:
            return (0, 0)

    def list_timelines(self) -> list[TimelineInfo]:
        project = self.project()
        result = []
        for i in range(1, (project.GetTimelineCount() or 0) + 1):
            tl = project.GetTimelineByIndex(i)
            if tl is not None:
                result.append(self._tl_info(tl))
        return result

    def get_current_timeline(self) -> TimelineInfo:
        return self._tl_info(self.timeline())

    def set_current_timeline(self, name: str) -> TimelineInfo:
        project = self.project()
        for i in range(1, (project.GetTimelineCount() or 0) + 1):
            tl = project.GetTimelineByIndex(i)
            if tl is not None and str(tl.GetName()) == name:
                ok = project.SetCurrentTimeline(tl)
                if not ok:
                    raise TimelineError(f'Failed to switch to timeline "{name}"')
                return self._tl_info(tl)
        raise TimelineError(f'Timeline "{name}" not found')

    def create_timeline(self, name: str) -> TimelineInfo:
        tl = self.media_pool().CreateEmptyTimeline(name)
        if tl is None:
            raise TimelineError(f'Failed to create timeline "{name}"')
        return self._tl_info(tl)

    def duplicate_timeline(self, new_name: str | None = None) -> TimelineInfo:
        tl = self.timeline()
        dup = tl.DuplicateTimeline(new_name) if new_name else tl.DuplicateTimeline()
        if dup is None:
            raise TimelineError("Failed to duplicate timeline")
        return self._tl_info(dup)

    def delete_timeline(self, name: str) -> bool:
        project = self.project()
        for i in range(1, (project.GetTimelineCount() or 0) + 1):
            tl = project.GetTimelineByIndex(i)
            if tl is not None and str(tl.GetName()) == name:
                ok = self.media_pool().DeleteTimelines([tl])
                if not ok:
                    raise TimelineError(f'Failed to delete timeline "{name}"')
                return True
        raise TimelineError(f'Timeline "{name}" not found')

    def rename_timeline(self, new_name: str) -> TimelineInfo:
        tl = self.timeline()
        ok = tl.SetName(new_name)
        if not ok:
            raise TimelineError(f'Failed to rename timeline to "{new_name}"')
        return self._tl_info(tl)

    def import_timeline(self, file_path: str, timeline_name: str | None = None,
                        import_source_clips: bool = True,
                        source_clips_path: str | None = None) -> TimelineInfo:
        options: dict[str, Any] = {"importSourceClips": import_source_clips}
        if timeline_name:
            options["timelineName"] = timeline_name
        if source_clips_path:
            options["sourceClipsPath"] = source_clips_path
        tl = self.media_pool().ImportTimelineFromFile(file_path, options)
        if tl is None:
            raise TimelineError(f'Failed to import timeline from "{file_path}"')
        return self._tl_info(tl)

    _EXPORT_TYPES = {
        "aaf": "EXPORT_AAF",
        "drt": "EXPORT_DRT",
        "edl": "EXPORT_EDL",
        "fcpxml": "EXPORT_FCPXML_1_10",
        "fcp7xml": "EXPORT_FCP_7_XML",
        "otio": "EXPORT_OTIO",
        "ale": "EXPORT_ALE",
        "hdr10_a": "EXPORT_HDR_10_PROFILE_A",
        "csv": "EXPORT_TEXT_CSV",
        "tab": "EXPORT_TEXT_TAB",
    }
    _EDL_SUBTYPES = {
        "none": "EXPORT_NONE",
        "cdl": "EXPORT_CDL",
        "sdl": "EXPORT_SDL",
        "missing_clips": "EXPORT_MISSING_CLIPS",
    }

    def export_timeline(self, file_path: str, fmt: str = "fcpxml",
                        edl_subtype: str = "none") -> bool:
        fmt_key = fmt.lower()
        if fmt_key not in self._EXPORT_TYPES:
            raise TimelineError(
                f"Unsupported format '{fmt}'. Choose from "
                f"{sorted(self._EXPORT_TYPES)}"
            )
        export_type = getattr(self.resolve, self._EXPORT_TYPES[fmt_key])
        subtype_arg = None
        if fmt_key == "aaf":
            subtype_arg = getattr(self.resolve, "EXPORT_AAF_NEW")
        elif fmt_key == "edl":
            sub_key = edl_subtype.lower()
            if sub_key not in self._EDL_SUBTYPES:
                raise TimelineError(
                    f"Unsupported EDL subtype '{edl_subtype}'. "
                    f"Choose from {sorted(self._EDL_SUBTYPES)}"
                )
            subtype_arg = getattr(self.resolve, self._EDL_SUBTYPES[sub_key])
        tl = self.timeline()
        if subtype_arg is not None:
            ok = tl.Export(file_path, export_type, subtype_arg)
        else:
            ok = tl.Export(file_path, export_type)
        if not ok:
            raise TimelineError(f'Failed to export timeline to "{file_path}"')
        return True

    def list_tracks(self, track_type: str = "video") -> list[TrackInfo]:
        if track_type not in ("video", "audio", "subtitle"):
            raise TimelineError(
                f"track_type must be video/audio/subtitle, got '{track_type}'"
            )
        tl = self.timeline()
        result = []
        for idx in range(1, self._track_count(tl, track_type) + 1):
            info = TrackInfo(track_type=track_type, index=idx)
            try:
                info.name = str(tl.GetTrackName(track_type, idx))
            except Exception:
                pass
            if track_type == "audio":
                try:
                    info.subtype = str(tl.GetTrackSubType(track_type, idx))
                except Exception:
                    pass
            try:
                info.enabled = bool(tl.GetIsTrackEnabled(track_type, idx))
                info.locked = bool(tl.GetIsTrackLocked(track_type, idx))
            except Exception:
                pass
            info.clip_count = len(
                self._safe_list(tl.GetItemListInTrack(track_type, idx))
            )
            result.append(info)
        return result

    def add_track(self, track_type: str = "video",
                  audio_subtype: str | None = None,
                  index: int | None = None) -> bool:
        if track_type not in ("video", "audio", "subtitle"):
            raise TimelineError(
                f"track_type must be video/audio/subtitle, got '{track_type}'"
            )
        tl = self.timeline()
        args: tuple[Any, ...]
        if track_type == "audio":
            options: dict[str, Any] = {}
            if audio_subtype:
                options["audioType"] = audio_subtype
            if index:
                options["index"] = index
            if options:
                args = (track_type, options)
            else:
                args = (track_type,)
        else:
            args = (track_type,)
        ok = tl.AddTrack(*args)
        if not ok:
            raise TimelineError(f"Failed to add {track_type} track")
        return True

    def delete_track(self, track_type: str, index: int) -> bool:
        tl = self.timeline()
        ok = tl.DeleteTrack(track_type, index)
        if not ok:
            raise TimelineError(
                f"Failed to delete {track_type} track {index}"
            )
        return True

    def set_track_lock(self, track_type: str, index: int, locked: bool) -> bool:
        ok = self.timeline().SetTrackLock(track_type, index, locked)
        if not ok:
            raise TimelineError("Failed to change track lock state")
        return locked

    def set_track_enable(self, track_type: str, index: int, enabled: bool) -> bool:
        ok = self.timeline().SetTrackEnable(track_type, index, enabled)
        if not ok:
            raise TimelineError("Failed to change track enable state")
        return enabled

    def rename_track(self, track_type: str, index: int, name: str) -> bool:
        ok = self.timeline().SetTrackName(track_type, index, name)
        if not ok:
            raise TimelineError("Failed to rename track")
        return True

    def get_markers(self) -> list[MarkerInfo]:
        markers = self.timeline().GetMarkers() or {}
        return [_marker_from_dict(frame, data) for frame, data in markers.items()]

    def add_marker(self, frame: int, color: str, name: str, note: str = "",
                   duration: int = 1, custom_data: str = "") -> bool:
        ok = self.timeline().AddMarker(float(frame), color, name, note,
                                       float(duration), custom_data)
        if not ok:
            raise TimelineError(f"Failed to add marker at frame {frame}")
        return True

    def delete_markers(self, color: str = "All") -> bool:
        return bool(self.timeline().DeleteMarkersByColor(color))

    def delete_marker_at_frame(self, frame: int) -> bool:
        return bool(self.timeline().DeleteMarkerAtFrame(frame))

    def current_timecode(self) -> str:
        return str(self.timeline().GetCurrentTimecode())

    def set_playhead(self, timecode: str) -> bool:
        ok = self.timeline().SetCurrentTimecode(timecode)
        if not ok:
            raise TimelineError(f'Invalid timecode "{timecode}"')
        return True

    def set_mark_in_out(self, mark_in: int, mark_out: int,
                        mark_type: str = "all") -> bool:
        ok = self.timeline().SetMarkInOut(mark_in, mark_out, mark_type)
        if not ok:
            raise TimelineError("Failed to set marks (in must be <= out)")
        return True

    def clear_mark_in_out(self, mark_type: str = "all") -> bool:
        return bool(self.timeline().ClearMarkInOut(mark_type))

    def detect_scene_cuts(self) -> bool:
        ok = self.timeline().DetectSceneCuts()
        if not ok:
            raise TimelineError("Scene cut detection failed")
        return True

    def create_subtitles_from_audio(self, language: str = "auto",
                                    preset: str = "default",
                                    chars_per_line: int = 42,
                                    single_line: bool = True) -> bool:
        r = self.resolve
        settings_map: dict[str, Any] = {
            r.SUBTITLE_CHARS_PER_LINE: chars_per_line,
            r.SUBTITLE_LINE_BREAK: (
                r.AUTO_CAPTION_LINE_SINGLE if single_line
                else r.AUTO_CAPTION_LINE_DOUBLE
            ),
        }
        lang_attr = f"AUTO_CAPTION_{language.upper()}"
        if language != "auto" and hasattr(r, lang_attr):
            settings_map[r.SUBTITLE_LANGUAGE] = getattr(r, lang_attr)
        preset_attr = f"AUTO_CAPTION_{preset.upper()}"
        if hasattr(r, preset_attr):
            settings_map[r.SUBTITLE_CAPTION_PRESET] = getattr(r, preset_attr)
        ok = self.timeline().CreateSubtitlesFromAudio(settings_map)
        if not ok:
            raise TimelineError(
                "Auto-captions failed (requires Studio audio transcription support)"
            )
        return True

    def grab_still(self) -> str:
        still = self.timeline().GrabStill()
        if still is None:
            raise TimelineError("Failed to grab still from current frame")
        return "still grabbed to current gallery album"

    def grab_all_stills(self, use_middle_frame: bool = False) -> int:
        source = 2 if use_middle_frame else 1
        stills = self.timeline().GrabAllStills(source)
        return len(self._safe_list(stills))

    def get_timeline_setting(self, setting_name: str) -> str:
        return str(self.timeline().GetSetting(setting_name))

    def set_timeline_setting(self, setting_name: str, value: str) -> bool:
        ok = self.timeline().SetSetting(setting_name, value)
        if not ok:
            raise TimelineError(
                f'Failed to set timeline setting "{setting_name}"="{value}"'
            )
        return True

    def start_frame(self) -> int:
        return int(self.timeline().GetStartFrame())

    def end_frame(self) -> int:
        return int(self.timeline().GetEndFrame())

    def place_media(self, placements: list[dict[str, Any]]) -> bool:
        """Place media into the current timeline (three-point editing).

        Each placement dict supports:
          - item_id (required): media pool item unique id
          - source_in / source_out: source extents in frames
          - record_frame: timeline frame to land the clip at
          - track_index: destination track
          - media_type: "video" or "audio" — placing them separately with
            offset record frames is how J-cuts / L-cuts are constructed.
        """
        infos: list[dict[str, Any]] = []
        for placement in placements:
            info: dict[str, Any] = {
                "mediaPoolItem": self.find_media_pool_item(
                    str(placement["item_id"])
                )
            }
            if placement.get("source_in") is not None \
                    and placement.get("source_out") is not None:
                info["startFrame"] = int(placement["source_in"])
                info["endFrame"] = int(placement["source_out"])
            if placement.get("record_frame") is not None:
                info["recordFrame"] = int(placement["record_frame"])
            if placement.get("track_index") is not None:
                info["trackIndex"] = int(placement["track_index"])
            media_type = placement.get("media_type")
            if media_type == "video":
                info["mediaType"] = 1
            elif media_type == "audio":
                info["mediaType"] = 2
            infos.append(info)
        ok = self.media_pool().AppendToTimeline(infos)
        if not ok:
            raise TimelineError(
                "Failed to place media on timeline "
                "(check track indexes and that a timeline is open)"
            )
        return True

    def create_timeline_from_media(self, name: str,
                                   item_ids: list[str]) -> TimelineInfo:
        items = [self.find_media_pool_item(item_id) for item_id in item_ids]
        tl = self.media_pool().CreateTimelineFromClips(name, items)
        if tl is None:
            raise TimelineError(f'Failed to create timeline "{name}"')
        return self._tl_info(tl)


def _marker_from_dict(frame: Any, data: dict) -> MarkerInfo:
    return MarkerInfo(
        frame=int(frame),
        color=str(data.get("color", "")),
        name=str(data.get("name", "")),
        note=str(data.get("note", "")),
        duration=int(data.get("duration", 1)),
        custom_data=str(data.get("customData", "")),
    )
