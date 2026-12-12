from __future__ import annotations

from typing import Any

from src.resolve.base import DomainAPI
from src.utils.exceptions import FusionError


class FusionAPI(DomainAPI):
    """Fusion compositions: build tools, set inputs/expressions,
    import/export .comp files, run Lua snippets.

    Known Resolve limits honored here:
    - ``SetInput`` sets static values only (no keyframes)
    - animation must go through expressions or imported .comp files
    - ``fc.Execute`` / ``fc.RunScript`` return None
    """

    def get_comp_by_index(self, clip_id: str, comp_index: int = 1) -> Any:
        item = self.find_timeline_item(clip_id)
        comp = item.GetFusionCompByIndex(comp_index)
        if comp is None:
            raise FusionError(
                f'Clip "{clip_id}" has no Fusion composition at index '
                f"{comp_index}"
            )
        return comp

    def add_comp(self, clip_id: str) -> Any:
        item = self.find_timeline_item(clip_id)
        comp = item.AddFusionComp()
        if comp is None:
            raise FusionError("Failed to create a new Fusion composition")
        return comp

    def list_tools(self, clip_id: str, comp_index: int = 1) -> list[dict[str, str]]:
        comp = self.get_comp_by_index(clip_id, comp_index)
        result = []
        try:
            tool_list = comp.GetToolList() or {}
            for _id, tool in tool_list.items():
                name = ""
                reg_id = ""
                try:
                    name = str(tool.Name)
                except Exception:
                    pass
                try:
                    reg_id = str(tool.GetAttrs()["TOOLS_RegID"])
                except Exception:
                    pass
                result.append({"id": str(_id), "name": name, "regid": reg_id})
        except Exception as e:
            raise FusionError(f"Failed to list tools: {e}") from e
        return result

    def find_tool(self, clip_id: str, tool_name: str,
                  comp_index: int = 1) -> Any:
        comp = self.get_comp_by_index(clip_id, comp_index)
        try:
            tool = comp.FindTool(tool_name)
        except Exception as e:
            raise FusionError(f"FindTool failed: {e}") from e
        if tool is None:
            raise FusionError(f'Tool "{tool_name}" not found in comp')
        return tool

    def add_tool(self, clip_id: str, reg_id: str,
                 comp_index: int = 1) -> dict[str, str]:
        comp = self.get_comp_by_index(clip_id, comp_index)
        tool = comp.AddTool(reg_id)
        if tool is None:
            raise FusionError(f'Failed to add tool with RegID "{reg_id}"')
        name = ""
        try:
            name = str(tool.Name)
        except Exception:
            pass
        return {"name": name, "regid": reg_id}

    def delete_tool(self, clip_id: str, tool_name: str,
                    comp_index: int = 1) -> bool:
        tool = self.find_tool(clip_id, tool_name, comp_index)
        ok = bool(tool.Delete())
        if not ok:
            raise FusionError(f'Failed to delete tool "{tool_name}"')
        return True

    @staticmethod
    def _input(tool: Any, input_name: str) -> Any:
        inp = tool.GetInputList().get(input_name)
        if inp is None:
            for _iid, candidate in (tool.GetInputList() or {}).items():
                try:
                    if candidate.GetAttrs()["INPS_Name"] == input_name:
                        return candidate
                except Exception:
                    continue
        if inp is None:
            raise FusionError(
                f'Input "{input_name}" not found on tool {tool.Name}'
            )
        return inp

    def set_input(self, clip_id: str, tool_name: str, input_name: str,
                  value: Any, comp_index: int = 1) -> bool:
        tool = self.find_tool(clip_id, tool_name, comp_index)
        inp = self._input(tool, input_name)
        try:
            inp[0] = value
            return True
        except Exception:
            try:
                inp.SetInput(value)
                return True
            except Exception as e:
                raise FusionError(f"SetInput failed: {e}") from e

    def set_expression(self, clip_id: str, tool_name: str, input_name: str,
                       expression: str, comp_index: int = 1) -> bool:
        tool = self.find_tool(clip_id, tool_name, comp_index)
        inp = self._input(tool, input_name)
        try:
            inp.SetExpression(expression)
            return True
        except Exception as e:
            raise FusionError(f"SetExpression failed: {e}") from e

    def get_input(self, clip_id: str, tool_name: str, input_name: str,
                  comp_index: int = 1) -> Any:
        tool = self.find_tool(clip_id, tool_name, comp_index)
        inp = self._input(tool, input_name)
        try:
            return inp[0]
        except Exception:
            return None

    def connect_tools(self, clip_id: str, source_tool: str, dest_tool: str,
                      dest_input: str = "Input",
                      comp_index: int = 1) -> bool:
        """Wire a source tool's output into a named image input of dest.

        ``dest_input`` is the Fusion input attribute, e.g. "Input" for
        Merge's background chain, "Foreground" for Merge's top layer.
        """
        src = self.find_tool(clip_id, source_tool, comp_index)
        dst = self.find_tool(clip_id, dest_tool, comp_index)
        try:
            setattr(dst, dest_input, src)
            return True
        except Exception as e:
            raise FusionError(
                f'Connect "{source_tool}" -> "{dest_tool}.{dest_input}" '
                f"failed: {e}"
            ) from e

    def export_comp(self, clip_id: str, file_path: str,
                    comp_index: int = 1) -> bool:
        item = self.find_timeline_item(clip_id)
        ok = item.ExportFusionComp(file_path, comp_index)
        if not ok:
            raise FusionError(f"Failed to export comp to {file_path}")
        return True

    def import_comp(self, clip_id: str, file_path: str) -> dict[str, Any]:
        item = self.find_timeline_item(clip_id)
        before = [str(n) for n in (item.GetFusionCompNameList() or [])]
        comp = item.ImportFusionComp(file_path)
        if comp is None:
            raise FusionError(
                f'Failed to import Fusion comp from "{file_path}" '
                "(file must be a valid .comp)"
            )
        after = [str(n) for n in (item.GetFusionCompNameList() or [])]
        new_names = [n for n in after if n not in before]
        return {"comp_name": new_names[0] if new_names else None,
                "total_comps": len(after)}

    def delete_comp(self, clip_id: str, comp_name: str) -> bool:
        item = self.find_timeline_item(clip_id)
        try:
            ok = item.DeleteFusionCompByName(comp_name)
        except Exception as e:
            raise FusionError(f"DeleteFusionCompByName failed: {e}") from e
        if not ok:
            raise FusionError(
                f'Failed to delete comp "{comp_name}" '
                "(known Resolve quirk when comp names are None)"
            )
        return True

    def run_lua(self, clip_id: str, lua_code: str,
                comp_index: int = 1) -> dict[str, Any]:
        """Run Lua inside the comp context. Returns are lost (Resolve
        limitation); use only for side effects like adding modifiers."""
        comp = self.get_comp_by_index(clip_id, comp_index)
        try:
            comp.RunScript(lua_code)
        except Exception as e:
            raise FusionError(f"RunScript failed: {e}") from e
        return {
            "status": "executed",
            "note": "Lua return values are discarded by Resolve",
        }
