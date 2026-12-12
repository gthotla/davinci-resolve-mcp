from __future__ import annotations

from unittest.mock import MagicMock

import pytest

from src.utils.exceptions import TimelineError
from tests.conftest import make_clip, track_counts


class TestTimelinesAPI:
    def test_list_timelines(self, connected) -> None:
        api, _, _, project, _ = connected
        tl = MagicMock()
        tl.GetName.return_value = "Main"
        tl.GetStartTimecode.return_value = "01:00:00:00"
        tl.GetSetting.side_effect = lambda k: {"timelineFrameRate": "24"}.get(k)
        project.GetTimelineCount.return_value = 1
        project.GetTimelineByIndex.return_value = tl
        track_counts(tl, video=1, audio=1)
        tl.GetItemListInTrack.return_value = [make_clip()]

        timelines = api.timelines.list_timelines()
        assert len(timelines) == 1
        info = timelines[0]
        assert info.name == "Main"
        assert info.fps == 24.0
        assert info.clip_count == 2  # one video + one audio item

    def test_set_current_timeline_by_name(self, connected) -> None:
        api, _, _, project, _ = connected
        tl = MagicMock()
        tl.GetName.return_value = "Target"
        project.GetTimelineCount.return_value = 1
        project.GetTimelineByIndex.return_value = tl
        track_counts(tl)

        project.SetCurrentTimeline.return_value = True
        assert api.timelines.set_current_timeline("Target").name == "Target"

    def test_set_current_timeline_not_found(self, connected) -> None:
        api, _, _, project, _ = connected
        project.GetTimelineCount.return_value = 0
        with pytest.raises(TimelineError, match="not found"):
            api.timelines.set_current_timeline("Ghost")

    def test_create_timeline(self, connected) -> None:
        api, _, _, project, _ = connected
        media_pool = MagicMock()
        new_tl = MagicMock()
        new_tl.GetName.return_value = "Fresh"
        media_pool.CreateEmptyTimeline.return_value = new_tl
        project.GetMediaPool.return_value = media_pool
        track_counts(new_tl)

        assert api.timelines.create_timeline("Fresh").name == "Fresh"

    def test_export_timeline_validates_format(self, connected) -> None:
        api, resolve, _, _, timeline = connected
        with pytest.raises(TimelineError):
            api.timelines.export_timeline("out.xyz", "xyz")

    def test_export_timeline_edl_with_subtype(self, connected) -> None:
        api, resolve, _, _, timeline = connected
        timeline.Export.return_value = True
        ok = api.timelines.export_timeline("cut.edl", "edl", "cdl")
        assert ok is True
        args = timeline.Export.call_args[0]
        assert args[1] == resolve.EXPORT_EDL
        assert args[2] == resolve.EXPORT_CDL

    def test_tracks_listing(self, connected) -> None:
        api, _, _, _, timeline = connected
        track_counts(timeline, video=1, audio=2)
        timeline.GetTrackName.return_value = "A1"
        timeline.GetTrackSubType.return_value = "stereo"
        timeline.GetIsTrackEnabled.return_value = True
        timeline.GetIsTrackLocked.return_value = False
        timeline.GetItemListInTrack.return_value = []

        tracks = api.timelines.list_tracks("audio")
        assert len(tracks) == 2
        assert tracks[0].subtype == "stereo"
        assert tracks[0].enabled

    def test_add_track_audio_subtype(self, connected) -> None:
        api, _, _, _, timeline = connected
        timeline.AddTrack.return_value = True
        assert api.timelines.add_track("audio", "stereo", 1) is True
        timeline.AddTrack.assert_called_once()

    def test_markers_roundtrip(self, connected) -> None:
        api, _, _, _, timeline = connected
        timeline.GetMarkers.return_value = {
            96.0: {"color": "Green", "duration": 12.0,
                    "note": "", "name": "Fix", "customData": ""}
        }
        markers = api.timelines.get_markers()
        assert markers[0].frame == 96 and markers[0].name == "Fix"

        timeline.AddMarker.return_value = True
        assert api.timelines.add_marker(10, "Blue", "n")

    def test_playhead(self, connected) -> None:
        api, _, _, _, timeline = connected
        timeline.GetCurrentTimecode.return_value = "01:00:05:00"
        assert api.timelines.current_timecode() == "01:00:05:00"
        timeline.SetCurrentTimecode.return_value = False
        with pytest.raises(TimelineError):
            api.timelines.set_playhead("bad")

    def test_detect_scene_cuts_failure(self, connected) -> None:
        api, _, _, _, timeline = connected
        timeline.DetectSceneCuts.return_value = False
        with pytest.raises(TimelineError):
            api.timelines.detect_scene_cuts()

    def test_place_media_builds_clip_infos(self, connected) -> None:
        api, _, _, project, _ = connected
        root = MagicMock()
        root.GetClipList.return_value = []
        root.GetSubFolderList.return_value = []
        mpi_item = MagicMock()
        mpi_item.GetUniqueId.return_value = "mp-7"
        sub = MagicMock()
        sub.GetClipList.return_value = [mpi_item]
        sub.GetSubFolderList.return_value = []
        root.GetSubFolderList.return_value = [sub]

        media_pool = MagicMock()
        media_pool.GetRootFolder.return_value = root
        media_pool.AppendToTimeline.return_value = True
        project.GetMediaPool.return_value = media_pool

        placements = [{
            "item_id": "mp-7",
            "source_in": 10,
            "source_out": 110,
            "record_frame": 200,
            "track_index": 2,
            "media_type": "video",
        }]
        assert api.timelines.place_media(placements) is True
        sent = media_pool.AppendToTimeline.call_args[0][0][0]
        assert sent["startFrame"] == 10
        assert sent["endFrame"] == 110
        assert sent["recordFrame"] == 200
        assert sent["trackIndex"] == 2
        assert sent["mediaType"] == 1

    def test_place_media_rejects_bad_item(self, connected) -> None:
        api, _, _, project, _ = connected
        root = MagicMock()
        root.GetClipList.return_value = []
        root.GetSubFolderList.return_value = []
        media_pool = MagicMock()
        media_pool.GetRootFolder.return_value = root
        project.GetMediaPool.return_value = media_pool
        from src.utils.exceptions import MediaPoolError

        with pytest.raises(MediaPoolError):
            api.timelines.place_media([{"item_id": "ghost"}])


class TestTimelineItemsAPI:
    @pytest.fixture
    def items(self, connected) -> tuple:
        api, _, _, _, timeline = connected
        clip = make_clip("clip-1")
        track_counts(timeline, video=1, audio=0)
        timeline.GetItemListInTrack.return_value = [clip]
        return api, timeline, clip

    def test_list_clips(self, items) -> None:
        api, _, _ = items
        clips = api.clips.list_clips()
        assert len(clips) == 1
        assert clips[0].id == "clip-1"
        assert clips[0].duration_frames == 100

    def test_delete_clips_ripple_flag(self, items) -> None:
        api, timeline, clip = items
        timeline.DeleteClips.return_value = True
        count = api.clips.delete_clips(["clip-1"], ripple=True)
        assert count == 1
        timeline.DeleteClips.assert_called_once()
        args = timeline.DeleteClips.call_args
        assert args[0][1] is True

    def test_delete_clips_missing_raises(self, items) -> None:
        api, _, _ = items
        from src.utils.exceptions import ClipError

        with pytest.raises(ClipError, match="not found"):
            api.clips.delete_clips(["ghost"])

    def test_transform_properties(self, items) -> None:
        api, _, clip = items
        clip.SetProperty.return_value = True
        results = api.clips.set_item_properties(
            "clip-1", {"Pan": 100.0, "ZoomX": 1.5}
        )
        assert results == {"Pan": True, "ZoomX": True}

    def test_transform_rejects_invalid(self, items) -> None:
        api, _, clip = items
        clip.SetProperty.side_effect = lambda k, v: k != "ZoomX"
        from src.utils.exceptions import ClipError

        with pytest.raises(ClipError, match="ZoomX"):
            api.clips.set_item_properties("clip-1", {"Pan": 0, "ZoomX": 1.5})

    def test_composite_mode_lookup(self, items) -> None:
        api, _, _ = items
        api.connection.resolve.COMPOSITE_MULTIPLY = 4
        value = api.clips.composite_mode_value("multiply")
        assert value == 4
        from src.utils.exceptions import ClipError

        api.connection.resolve.COMPOSITE_NOPE = None
        with pytest.raises(ClipError):
            api.clips.composite_mode_value("nope")

    def test_takes_flow(self, items) -> None:
        api, _, clip = items
        clip.GetTakesCount.return_value = 2
        take_a = MagicMock()
        take_b = MagicMock()
        take_b.GetUniqueId.return_value = "mp-b"
        clip.GetTakeByIndex.side_effect = lambda i: (
            {1: {"startFrame": 0, "endFrame": 50, "mediaPoolItem": take_a},
             2: {"startFrame": 0, "endFrame": 60,
                 "mediaPoolItem": take_b}}[i]
        )
        clip.GetSelectedTakeIndex.return_value = 2

        takes = api.clips.list_takes("clip-1")
        assert len(takes) == 2
        selected = [t for t in takes if t.selected]
        assert len(selected) == 1 and selected[0].index == 2
        assert takes[1].media_pool_item_id == "mp-b"

        clip.SelectTakeByIndex.return_value = True
        clip.FinalizeTake.return_value = True
        assert api.clips.select_take("clip-1", 1, finalize=True)

    def test_fusion_comp_listing(self, items) -> None:
        api, _, clip = items
        comp = MagicMock()
        comp.GetToolList.return_value = {1: MagicMock(), 2: MagicMock()}
        clip.GetFusionCompCount.return_value = 1
        clip.GetFusionCompNameList.return_value = ["Composition1"]
        clip.GetFusionCompByIndex.return_value = comp

        comps = api.clips.list_fusion_comps("clip-1")
        assert comps[0].name == "Composition1"
        assert comps[0].tool_count == 2

    def test_magic_mask_mode_validation(self, items) -> None:
        api, _, _ = items
        from src.utils.exceptions import ClipError

        with pytest.raises(ClipError):
            api.clips.create_magic_mask("clip-1", mode="XX")
