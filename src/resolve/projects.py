from __future__ import annotations

from typing import Any

from src.resolve.base import DomainAPI
from src.resolve.models import DatabaseInfo, ProjectInfo
from src.utils.exceptions import ProjectError


class ProjectsAPI(DomainAPI):
    """Project lifecycle: create, load, save, archive, import/export, databases."""

    def list_projects(self) -> list[ProjectInfo]:
        names = self.project_manager.GetProjectListInCurrentFolder() or []
        current_name = None
        current = self.project_manager.GetCurrentProject()
        if current is not None:
            current_name = current.GetName()
        result = []
        for name in names:
            tl_count = 0
            if name == current_name:
                tl_count = current.GetTimelineCount() or 0
            result.append(
                ProjectInfo(name=str(name), timeline_count=tl_count,
                            is_loaded=(name == current_name))
            )
        return result

    def open_project(self, name: str) -> ProjectInfo:
        project = self.project_manager.LoadProject(name)
        if project is None:
            raise ProjectError(f'Failed to load project "{name}"')
        return ProjectInfo(
            name=str(project.GetName()),
            timeline_count=project.GetTimelineCount() or 0,
            is_loaded=True,
        )

    def get_current_project(self) -> ProjectInfo:
        project = self.project()
        return ProjectInfo(
            name=str(project.GetName()),
            timeline_count=project.GetTimelineCount() or 0,
            is_loaded=True,
        )

    def create_project(self, name: str) -> ProjectInfo:
        project = self.project_manager.CreateProject(name)
        if project is None:
            raise ProjectError(
                f'Failed to create project "{name}" (name may already exist)'
            )
        return ProjectInfo(name=name, timeline_count=0, is_loaded=True)

    def delete_project(self, name: str) -> bool:
        ok = self.project_manager.DeleteProject(name)
        if not ok:
            raise ProjectError(
                f'Failed to delete project "{name}" (it may be currently loaded)'
            )
        return True

    def close_project(self) -> bool:
        project = self.project_manager.GetCurrentProject()
        if project is None:
            raise ProjectError("No project is currently open")
        ok = self.project_manager.CloseProject(project)
        if not ok:
            raise ProjectError("Failed to close project")
        return True

    def save_project(self) -> bool:
        try:
            ok = self.project_manager.SaveProject()
        except Exception as e:
            raise ProjectError(f"Failed to save project: {e}") from e
        if not ok:
            raise ProjectError("Failed to save project")
        return True

    def archive_project(self, name: str, file_path: str,
                        include_src_media: bool = True,
                        include_render_cache: bool = True,
                        include_proxy_media: bool = False) -> bool:
        ok = self.project_manager.ArchiveProject(
            name, file_path, include_src_media, include_render_cache,
            include_proxy_media,
        )
        if not ok:
            raise ProjectError(f'Failed to archive project "{name}"')
        return True

    def export_project(self, name: str, file_path: str,
                       with_stills_and_luts: bool = True) -> bool:
        ok = self.project_manager.ExportProject(name, file_path,
                                                with_stills_and_luts)
        if not ok:
            raise ProjectError(f'Failed to export project "{name}"')
        return True

    def import_project(self, file_path: str, project_name: str | None = None) -> bool:
        args: tuple[Any, ...] = (file_path,)
        if project_name:
            args += (project_name,)
        ok = self.project_manager.ImportProject(*args)
        if not ok:
            raise ProjectError(f'Failed to import project from "{file_path}"')
        return True

    def restore_project(self, file_path: str, project_name: str | None = None) -> bool:
        args: tuple[Any, ...] = (file_path,)
        if project_name:
            args += (project_name,)
        ok = self.project_manager.RestoreProject(*args)
        if not ok:
            raise ProjectError(f'Failed to restore project from "{file_path}"')
        return True

    def list_folders(self) -> list[str]:
        return [str(f) for f in
                (self.project_manager.GetFolderListInCurrentFolder() or [])]

    def create_folder(self, name: str) -> bool:
        ok = self.project_manager.CreateFolder(name)
        if not ok:
            raise ProjectError(f'Failed to create folder "{name}"')
        return True

    def delete_folder(self, name: str) -> bool:
        ok = self.project_manager.DeleteFolder(name)
        if not ok:
            raise ProjectError(f'Failed to delete folder "{name}"')
        return True

    def open_folder(self, name: str) -> bool:
        ok = self.project_manager.OpenFolder(name)
        if not ok:
            raise ProjectError(f'Failed to open folder "{name}"')
        return True

    def goto_root_folder(self) -> bool:
        return bool(self.project_manager.GotoRootFolder())

    def goto_parent_folder(self) -> bool:
        return bool(self.project_manager.GotoParentFolder())

    def current_folder(self) -> str:
        return str(self.project_manager.GetCurrentFolder())

    def list_databases(self) -> list[DatabaseInfo]:
        raw = self.project_manager.GetDatabaseList() or []
        result = []
        for db in raw:
            result.append(
                DatabaseInfo(
                    db_type=str(db.get("DbType", "")),
                    db_name=str(db.get("DbName", "")),
                    ip_address=db.get("IpAddress"),
                )
            )
        return result

    def current_database(self) -> DatabaseInfo:
        raw = self.project_manager.GetCurrentDatabase() or {}
        return DatabaseInfo(
            db_type=str(raw.get("DbType", "")),
            db_name=str(raw.get("DbName", "")),
            ip_address=raw.get("IpAddress"),
        )

    def set_database(self, db_type: str, db_name: str,
                     ip_address: str | None = None) -> bool:
        info: dict[str, Any] = {"DbType": db_type, "DbName": db_name}
        if ip_address:
            info["IpAddress"] = ip_address
        ok = self.project_manager.SetCurrentDatabase(info)
        if not ok:
            raise ProjectError(f"Failed to switch database to {db_name}")
        return True

    def get_project_setting(self, setting_name: str) -> str:
        return str(self.project().GetSetting(setting_name))

    def set_project_setting(self, setting_name: str, value: str) -> bool:
        ok = self.project().SetSetting(setting_name, value)
        if not ok:
            raise ProjectError(
                f'Failed to set project setting "{setting_name}" to "{value}"'
            )
        return True

    def quit_resolve(self) -> None:
        self.resolve.Quit()
