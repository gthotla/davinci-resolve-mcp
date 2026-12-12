from __future__ import annotations

from unittest.mock import MagicMock

import pytest

from src.utils.exceptions import ProjectError


class TestProjectsAPI:
    def test_list_projects_flags_current(self, connected) -> None:
        api, _, pm, project, _ = connected
        pm.GetProjectListInCurrentFolder.return_value = ["A", "B"]
        project.GetName.return_value = "A"
        project.GetTimelineCount.return_value = 3

        projects = api.projects.list_projects()
        assert len(projects) == 2
        assert projects[0].name == "A" and projects[0].is_loaded
        assert projects[0].timeline_count == 3
        assert not projects[1].is_loaded

    def test_list_projects_empty(self, connected) -> None:
        api, _, pm, _, _ = connected
        pm.GetProjectListInCurrentFolder.return_value = None
        assert api.projects.list_projects() == []

    def test_open_project_success(self, connected) -> None:
        api, _, pm, project, _ = connected
        pm.LoadProject.return_value = project
        project.GetName.return_value = "Loaded"
        project.GetTimelineCount.return_value = 2

        info = api.projects.open_project("Loaded")
        pm.LoadProject.assert_called_once_with("Loaded")
        assert info.is_loaded and info.timeline_count == 2

    def test_open_project_failure(self, connected) -> None:
        api, _, pm, _, _ = connected
        pm.LoadProject.return_value = None
        with pytest.raises(ProjectError, match="Failed to load"):
            api.projects.open_project("Missing")

    def test_create_project_failure(self, connected) -> None:
        api, _, pm, _, _ = connected
        pm.CreateProject.return_value = None
        with pytest.raises(ProjectError):
            api.projects.create_project("Dup")

    def test_delete_project_failure_when_loaded(self, connected) -> None:
        api, _, pm, _, _ = connected
        pm.DeleteProject.return_value = False
        with pytest.raises(ProjectError):
            api.projects.delete_project("X")

    def test_save_project_roundtrip(self, connected) -> None:
        api, _, pm, _, _ = connected
        pm.SaveProject.return_value = True
        assert api.projects.save_project() is True

    def test_save_project_raises_on_false(self, connected) -> None:
        api, _, pm, _, _ = connected
        pm.SaveProject.return_value = False
        with pytest.raises(ProjectError):
            api.projects.save_project()

    def test_close_project_no_project(self, mock_dvr_module) -> None:
        from tests.conftest import _make_api

        api, _, pm = _make_api()
        pm.GetCurrentProject.return_value = None
        with pytest.raises(ProjectError):
            api.projects.close_project()

    def test_export_import_restore(self, connected) -> None:
        api, _, pm, _, _ = connected
        pm.ExportProject.return_value = True
        pm.ImportProject.return_value = True
        pm.RestoreProject.return_value = True
        assert api.projects.export_project("A", "a.drp")
        assert api.projects.import_project("b.drp", "B")
        pm.ImportProject.assert_called_with("b.drp", "B")
        assert api.projects.restore_project("c.dra")

    def test_databases(self, connected) -> None:
        api, _, pm, _, _ = connected
        pm.GetDatabaseList.return_value = [
            {"DbType": "Disk", "DbName": "Local"},
            {"DbType": "PostgreSQL", "DbName": "Studio",
             "IpAddress": "10.0.0.5"},
        ]
        pm.GetCurrentDatabase.return_value = {
            "DbType": "Disk", "DbName": "Local"
        }
        dbs = api.projects.list_databases()
        assert dbs[1].ip_address == "10.0.0.5"
        assert api.projects.current_database().db_name == "Local"
        pm.SetCurrentDatabase.return_value = True
        assert api.projects.set_database("Disk", "Other")

    def test_settings(self, connected) -> None:
        api, _, _, project, _ = connected
        project.GetSetting.return_value = "24"
        assert api.projects.get_project_setting("timelineFrameRate") == "24"
        project.SetSetting.return_value = True
        assert api.projects.set_project_setting("superScale", "2")
        project.SetSetting.return_value = False
        with pytest.raises(ProjectError):
            api.projects.set_project_setting("badKey", "1")

    def test_folders(self, connected) -> None:
        api, _, pm, _, _ = connected
        pm.GetFolderListInCurrentFolder.return_value = ["Work", "Archive"]
        pm.GetCurrentFolder.return_value = "Root"
        assert api.projects.list_folders() == ["Work", "Archive"]
        assert api.projects.current_folder() == "Root"
        pm.CreateFolder.return_value = False
        with pytest.raises(ProjectError):
            api.projects.create_folder("Dup")


class TestMediaPoolAPI:
    @pytest.fixture
    def pool(self, connected) -> tuple:
        api, resolve, _, project, _ = connected
        media_pool = MagicMock()
        root = MagicMock()
        media_pool.GetRootFolder.return_value = root
        media_pool.GetCurrentFolder.return_value = root
        project.GetMediaPool.return_value = media_pool

        item = MagicMock()
        item.GetUniqueId.return_value = "mp-1"
        item.GetName.return_value = "shot_a.mp4"
        item.GetClipProperty.return_value = {
            "FPS": "24", "File Path": "C:/media/shot_a.mp4",
        }
        item.GetFlagList.return_value = ["Blue"]
        item.GetClipColor.return_value = ""
        root.GetClipList.return_value = [item]
        root.GetSubFolderList.return_value = []
        return api, media_pool, root, item

    def test_list_clips_maps_properties(self, pool) -> None:
        api, _, _, item = pool
        clips = api.media_pool.list_clips()
        assert len(clips) == 1
        clip = clips[0]
        assert clip.id == "mp-1"
        assert clip.fps == 24.0
        assert clip.file_path == "C:/media/shot_a.mp4"

    def test_create_bin_failure(self, pool) -> None:
        api, media_pool, _, _ = pool
        media_pool.AddSubFolder.return_value = None
        from src.utils.exceptions import MediaPoolError

        with pytest.raises(MediaPoolError):
            api.media_pool.create_bin("NewBin")

    def test_set_metadata_success_and_failure(self, pool) -> None:
        api, _, _, item = pool
        item.SetMetadata.return_value = True
        assert api.media_pool.set_metadata("mp-1", {"Scene": "1"})
        item.SetMetadata.return_value = False
        from src.utils.exceptions import MediaPoolError

        with pytest.raises(MediaPoolError):
            api.media_pool.set_metadata("mp-1", {"Scene": "1"})

    def test_set_mark_in_out(self, pool) -> None:
        api, _, _, item = pool
        item.SetMarkInOut.return_value = True
        assert api.media_pool.set_mark_in_out("mp-1", 10, 50)
        item.SetMarkInOut.assert_called_with(10, 50, "all")
        item.SetMarkInOut.return_value = False
        from src.utils.exceptions import MediaPoolError

        with pytest.raises(MediaPoolError):
            api.media_pool.set_mark_in_out("mp-1", 60, 50)

    def test_transcribe_counts_successes(self, pool) -> None:
        api, _, _, item = pool
        item.TranscribeAudio.return_value = True
        assert api.media_pool.transcribe(["mp-1"]) == 1
        item.TranscribeAudio.return_value = False
        assert api.media_pool.transcribe(["mp-1"]) == 0

    def test_auto_sync_audio_requires_media(
        self, pool
    ) -> None:
        api, media_pool, _, _ = pool
        media_pool.AutoSyncAudio.return_value = False
        from src.utils.exceptions import MediaPoolError

        with pytest.raises(MediaPoolError):
            api.media_pool.auto_sync_audio(["mp-1", "mp-2"])

    def test_export_metadata_csv(self, pool) -> None:
        api, media_pool, _, _ = pool
        media_pool.ExportMetadata.return_value = True
        assert api.media_pool.export_metadata_csv("out.csv")
        media_pool.ExportMetadata.assert_called_once()

    def test_relink_unlink(self, pool) -> None:
        api, media_pool, _, _ = pool
        media_pool.RelinkClips.return_value = True
        media_pool.UnlinkClips.return_value = True
        assert api.media_pool.relink_media(["mp-1"], "C:/new") == 1
        assert api.media_pool.unlink_media(["mp-1"]) == 1
