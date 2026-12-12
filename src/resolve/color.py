from __future__ import annotations

from typing import Any

from src.resolve.base import DomainAPI
from src.resolve.models import ColorGrade, NodeInfo
from src.utils.exceptions import ClipError, ColorGradeError

VALID_COLORS = {
    "Apricot", "Berry", "Blue", "Brown", "Charcoal", "Cocoa", "Cream",
    "Desert Sand", "Forest", "Green", "Ivory", "Lavender", "Leather",
    "Lilac", "Mint", "Olive", "Orange", "Peach", "Pink", "Plum", "Purple",
    "Red", "Rose", "Rose Gold", "Sand", "Sky", "Slate", "Tan", "Teal",
    "Wheat", "White", "Yellow",
}


class ColorAPI(DomainAPI):
    """Color page: CDL grades, per-node LUTs/labels/enable/cache,
    grade reset/copy, color groups."""

    def _node_graph(self, clip_id: str) -> Any:
        item = self.find_timeline_item(clip_id)
        ng = None
        try:
            ng = item.GetNodeGraph()
        except Exception:
            ng = None
        if ng is None:
            raise ColorGradeError(
                f'No node graph for clip "{clip_id}" (is it a video clip?)'
            )
        return ng

    def apply_cdl(self, clip_id: str, grade: ColorGrade,
                  node_index: int = 1) -> bool:
        item = self.find_timeline_item(clip_id)
        try:
            ok = bool(item.SetCDL(grade.to_cdl(node_index)))
        except Exception as e:
            raise ColorGradeError(f"Failed to apply CDL: {e}") from e
        if not ok:
            raise ColorGradeError(
                f"SetCDL rejected the grade for clip {clip_id} "
                f"(node {node_index} may not exist)"
            )
        return True

    def copy_grades(self, source_clip_id: str, target_clip_ids: list[str]) -> int:
        source = self.find_timeline_item(source_clip_id)
        targets = [self.find_timeline_item(tid) for tid in target_clip_ids]
        ok = source.CopyGrades(targets)
        if not ok:
            raise ColorGradeError("Failed to copy grade to one or more targets")
        return len(targets)

    def list_nodes(self, clip_id: str) -> list[NodeInfo]:
        ng = self._node_graph(clip_id)
        num = ng.GetNumNodes() or 0
        nodes = []
        for i in range(1, num + 1):
            label = ""
            try:
                label = str(ng.GetNodeLabel(i) or "")
            except Exception:
                pass
            enabled = True
            try:
                enabled = bool(ng.GetNodeEnabled(i)) if hasattr(
                    ng, "GetNodeEnabled"
                ) else True
            except Exception:
                pass
            lut = None
            try:
                lut = str(ng.GetLUT(i) or "") or None
            except Exception:
                pass
            tools: list[str] = []
            try:
                tools = [str(t) for t in (ng.GetToolsInNode(i) or [])]
            except Exception:
                pass
            nodes.append(
                NodeInfo(index=i, label=label or f"node {i}", enabled=enabled,
                         lut=lut, tools=tools)
            )
        return nodes

    def set_lut(self, clip_id: str, node_index: int, lut_path: str) -> bool:
        ng = self._node_graph(clip_id)
        ok = ng.SetLUT(node_index, lut_path)
        if not ok:
            raise ColorGradeError(
                f'Failed to set LUT "{lut_path}" on node {node_index} '
                "(LUT must already be discovered by Resolve; "
                "refresh LUT list first)"
            )
        return True

    def get_lut(self, clip_id: str, node_index: int) -> str:
        return str(self._node_graph(clip_id).GetLUT(node_index) or "")

    def refresh_lut_list(self) -> bool:
        return bool(self.project().RefreshLUTList())

    def set_node_enabled(self, clip_id: str, node_index: int,
                         enabled: bool) -> bool:
        ok = self._node_graph(clip_id).SetNodeEnabled(node_index, enabled)
        if not ok:
            raise ColorGradeError(f"Failed to toggle node {node_index}")
        return enabled

    def reset_all_grades(self, clip_id: str) -> bool:
        ok = self._node_graph(clip_id).ResetAllGrades()
        if not ok:
            raise ColorGradeError("Failed to reset grades")
        return True

    def apply_arri_cdl_lut(self, clip_id: str) -> bool:
        ok = self._node_graph(clip_id).ApplyArriCdlLut()
        if not ok:
            raise ColorGradeError("ApplyArriCdlLut failed")
        return True

    def apply_grade_from_drx(self, drx_path: str, clip_ids: list[str],
                             grade_mode: int = 0) -> bool:
        tl = self.timeline()
        items = [self.find_timeline_item(cid) for cid in clip_ids]
        ok = tl.ApplyGradeFromDRX(drx_path, grade_mode, items)
        if not ok:
            raise ColorGradeError(
                f'Failed to apply grade from DRX "{drx_path}" '
                f"(mode={grade_mode})"
            )
        return True

    def export_lut(self, clip_id: str, file_path: str,
                   size: str = "33ptcube") -> bool:
        size_map = {
            "17ptcube": "EXPORT_LUT_17PTCUBE",
            "33ptcube": "EXPORT_LUT_33PTCUBE",
            "65ptcube": "EXPORT_LUT_65PTCUBE",
        }
        key = size.lower()
        if key not in size_map:
            raise ColorGradeError(f"size must be one of {sorted(size_map)}")
        ok = self.find_timeline_item(clip_id).ExportLUT(
            getattr(self.resolve, size_map[key]), file_path
        )
        if not ok:
            raise ColorGradeError(f"Failed to export LUT to {file_path}")
        return True

    def list_color_groups(self) -> list[dict[str, Any]]:
        groups = self.project().GetColorGroupsList() or []
        result = []
        for g in groups:
            try:
                result.append({"name": str(g.GetName()), "object": g})
            except Exception:
                continue
        return [{"name": r["name"]} for r in result]

    def create_color_group(self, name: str) -> str:
        group = self.project().AddColorGroup(name)
        if group is None:
            raise ColorGradeError(
                f'Failed to create color group "{name}" (may already exist)'
            )
        return name

    def delete_color_group(self, name: str) -> bool:
        for entry in self.project().GetColorGroupsList() or []:
            try:
                if str(entry.GetName()) == name:
                    ok = self.project().DeleteColorGroup(entry)
                    if not ok:
                        raise ColorGradeError(
                            f'Failed to delete color group "{name}"'
                        )
                    return True
            except Exception:
                continue
        raise ColorGradeError(f'Color group "{name}" not found')

    def assign_to_color_group(self, clip_id: str, group_name: str) -> bool:
        item = self.find_timeline_item(clip_id)
        for entry in self.project().GetColorGroupsList() or []:
            try:
                if str(entry.GetName()) == group_name:
                    ok = item.AssignToColorGroup(entry)
                    if not ok:
                        raise ColorGradeError(
                            f"Failed to assign {clip_id} to group "
                            f'"{group_name}"'
                        )
                    return True
            except ColorGradeError:
                raise
            except Exception:
                continue
        raise ColorGradeError(f'Color group "{group_name}" not found')

    def remove_from_color_group(self, clip_id: str) -> bool:
        ok = self.find_timeline_item(clip_id).RemoveFromColorGroup()
        if not ok:
            raise ClipError("Clip is not in a color group")
        return True

    def _still_albums(self) -> list[Any]:
        gallery = self.project().GetGallery()
        return self._safe_list(gallery.GetGalleryStillAlbums())

    def list_gallery_albums(self) -> list[dict[str, Any]]:
        result = []
        for album in self._still_albums():
            try:
                result.append({
                    "name": str(album.GetName()),
                    "still_count": len(self._safe_list(album.GetStills())),
                })
            except Exception:
                continue
        return result

    def create_gallery_album(self, name: str | None = None) -> dict[str, Any]:
        gallery = self.project().GetGallery()
        album = gallery.CreateGalleryStillAlbum()
        if album is None:
            raise ColorGradeError("Failed to create gallery album")
        if name:
            gallery.SetAlbumName(album, name)
        return {"name": str(album.GetName())}

    def export_gallery_stills(self, folder_path: str, prefix: str,
                              fmt: str = "png",
                              album_name: str | None = None) -> int:
        supported = {"dpx", "cin", "tif", "jpg", "png", "ppm", "bmp", "xpm",
                     "drx"}
        key = fmt.lower()
        if key not in supported:
            raise ColorGradeError(
                f"format must be one of {sorted(supported)}"
            )
        gallery = self.project().GetGallery()
        album = None
        if album_name:
            for candidate in self._still_albums():
                try:
                    if str(candidate.GetName()) == album_name:
                        album = candidate
                        break
                except Exception:
                    continue
            if album is None:
                raise ColorGradeError(
                    f'Album "{album_name}" not found'
                )
        else:
            album = gallery.GetCurrentStillAlbum()
        stills = self._safe_list(album.GetStills())
        if not stills:
            raise ColorGradeError("Album has no stills to export")
        ok = album.ExportStills(stills, folder_path, prefix, key)
        if not ok:
            raise ColorGradeError(f"Failed to export stills to {folder_path}")
        return len(stills)
