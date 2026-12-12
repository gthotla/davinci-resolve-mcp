"""Project management tools: lifecycle, folders, databases, settings."""

from __future__ import annotations

from typing import Any

from src.resolve import ResolveAPI
from src.tools._common import b, dataclass_list, lst, s, tool


def get_tools(api: ResolveAPI) -> list[dict[str, Any]]:
    return [
        tool(
            "list_projects",
            "List all Resolve projects in the current database folder, "
            "with the loaded project flagged.",
            None, None,
            lambda a: {"projects": dataclass_list(api.projects.list_projects())},
        ),
        tool(
            "open_project",
            "Open (load) an existing Resolve project by name.",
            {"name": {"type": "string", "description": "Project name"}},
            ["name"],
            lambda a: api.projects.open_project(s(a, "name", "")),
        ),
        tool(
            "get_current_project",
            "Get info about the currently open Resolve project.",
            None, None,
            lambda a: api.projects.get_current_project().__dict__,
        ),
        tool(
            "create_project",
            "Create a brand-new empty Resolve project.",
            {"name": {"type": "string"}},
            ["name"],
            lambda a: api.projects.create_project(s(a, "name", "")),
        ),
        tool(
            "delete_project",
            "Delete a project from the current folder. Fails if it is "
            "currently loaded.",
            {"name": {"type": "string"}},
            ["name"],
            lambda a: api.projects.delete_project(s(a, "name", "")),
        ),
        tool(
            "save_project",
            "Save the currently open project.",
            None, None,
            lambda a: {"saved": api.projects.save_project()},
        ),
        tool(
            "close_project",
            "Close the currently open project without saving.",
            None, None,
            lambda a: {"closed": api.projects.close_project()},
        ),
        tool(
            "archive_project",
            "Archive a project to a single .dra file (optionally including "
            "source media and render cache) for backup or transfer.",
            {
                "name": {"type": "string"},
                "file_path": {"type": "string"},
                "include_source_media": {"type": "boolean"},
                "include_render_cache": {"type": "boolean"},
                "include_proxy_media": {"type": "boolean"},
            },
            ["name", "file_path"],
            lambda a: {
                "archived": api.projects.archive_project(
                    s(a, "name", ""), s(a, "file_path", ""),
                    b(a, "include_source_media", True),
                    b(a, "include_render_cache", True),
                    b(a, "include_proxy_media"),
                )
            },
        ),
        tool(
            "export_project",
            "Export a project to a .drp file for sharing.",
            {
                "name": {"type": "string"},
                "file_path": {"type": "string"},
                "with_stills_and_luts": {"type": "boolean"},
            },
            ["name", "file_path"],
            lambda a: {
                "exported": api.projects.export_project(
                    s(a, "name", ""), s(a, "file_path", ""),
                    b(a, "with_stills_and_luts", True),
                )
            },
        ),
        tool(
            "import_project",
            "Import a project from a .drp file.",
            {
                "file_path": {"type": "string"},
                "project_name": {"type": "string"},
            },
            ["file_path"],
            lambda a: {
                "imported": api.projects.import_project(
                    s(a, "file_path", ""), s(a, "project_name")
                )
            },
        ),
        tool(
            "restore_project",
            "Restore a project from an archive (.dra) file.",
            {
                "file_path": {"type": "string"},
                "project_name": {"type": "string"},
            },
            ["file_path"],
            lambda a: {
                "restored": api.projects.restore_project(
                    s(a, "file_path", ""), s(a, "project_name")
                )
            },
        ),
        tool(
            "list_project_folders",
            "List subfolders of the current Project Manager folder.",
            None, None,
            lambda a: {"folders": api.projects.list_folders(),
                       "current": api.projects.current_folder()},
        ),
        tool(
            "create_project_folder",
            "Create a folder in the Project Manager for organizing projects.",
            {"name": {"type": "string"}}, ["name"],
            lambda a: {"created": api.projects.create_folder(s(a, "name", ""))},
        ),
        tool(
            "open_project_folder",
            "Navigate the Project Manager into a named folder.",
            {"name": {"type": "string"}}, ["name"],
            lambda a: {"opened": api.projects.open_folder(s(a, "name", ""))},
        ),
        tool(
            "list_databases",
            "List available project databases (Disk/PostgreSQL).",
            None, None,
            lambda a: {
                "databases": [
                    d.__dict__ for d in api.projects.list_databases()
                ],
                "current": api.projects.current_database().__dict__,
            },
        ),
        tool(
            "switch_database",
            "Switch to another project database. Closes any open project.",
            {
                "db_type": {"type": "string",
                             "enum": ["Disk", "PostgreSQL"]},
                "db_name": {"type": "string"},
                "ip_address": {"type": "string"},
            },
            ["db_type", "db_name"],
            lambda a: {
                "switched": api.projects.set_database(
                    s(a, "db_type", ""), s(a, "db_name", ""),
                    s(a, "ip_address"),
                )
            },
        ),
        tool(
            "get_project_setting",
            "Read a project setting by key "
            "(e.g. timelineFrameRate, timelineResolutionWidth, superScale).",
            {"setting": {"type": "string"}}, ["setting"],
            lambda a: {s(a, "setting", ""):
                       api.projects.get_project_setting(s(a, "setting", ""))},
        ),
        tool(
            "set_project_setting",
            "Write a project setting by key. Values are strings, exactly as "
            "shown in Resolve's Project Settings UI.",
            {
                "setting": {"type": "string"},
                "value": {"type": "string"},
            },
            ["setting", "value"],
            lambda a: {
                "set": api.projects.set_project_setting(
                    s(a, "setting", ""), s(a, "value", "")
                )
            },
        ),
        tool(
            "switch_page",
            "Switch the Resolve UI to a page (media/cut/edit/fusion/color/"
            "fairlight/deliver).",
            {"page": {"type": "string",
                       "enum": ["media", "cut", "edit", "fusion", "color",
                                "fairlight", "deliver"]}},
            ["page"],
            lambda a: {"page": api.open_page(s(a, "page", ""))},
        ),
    ]
