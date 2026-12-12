from __future__ import annotations

from unittest.mock import MagicMock

import pytest

from src.resolve.models import ColorGrade
from src.utils.exceptions import ClipError, ColorGradeError, FusionError
from tests.conftest import make_clip, track_counts


class TestColorAPI:
    @pytest.fixture
    def color(self, connected) -> tuple:
        api, _, _, _, timeline = connected
        clip = make_clip("clip-1")
        track_counts(timeline, video=1)
        timeline.GetItemListInTrack.return_value = [clip]
        node_graph = MagicMock()
        node_graph.GetNumNodes.return_value = 2
        node_graph.GetNodeLabel.side_effect = lambda i: "Look" if i == 1 else ""
        clip.GetNodeGraph.return_value = node_graph
        return api, clip, node_graph

    def test_apply_cdl_payload(self, color) -> None:
        api, clip, _ = color
        grade = ColorGrade(lift=[0.02, 0.01, 0.0], gamma=[1.1, 1.0, 0.95],
                           gain=[1.0, 1.0, 0.98], saturation=0.85)
        assert api.color.apply_cdl("clip-1", grade) is True
        cdl = clip.SetCDL.call_args[0][0]
        assert cdl["NodeIndex"] == "1"
        assert cdl["Saturation"] == "0.85"
        assert cdl["Slope"] == "1.0 1.0 0.98"
        assert cdl["Offset"] == "0.02 0.01 0.0"

    def test_apply_cdl_rejected(self, color) -> None:
        api, clip, _ = color
        clip.SetCDL.return_value = False
        with pytest.raises(ColorGradeError):
            api.color.apply_cdl("clip-1", ColorGrade())

    def test_copy_grades(self, color) -> None:
        api, clip, _ = color
        target = make_clip("clip-2")
        # add second item to track
        timeline = api.timelines.timeline()
        timeline.GetItemListInTrack.return_value = [clip, target]
        clip.CopyGrades.return_value = True
        count = api.color.copy_grades("clip-1", ["clip-2"])
        assert count == 1

    def test_list_nodes(self, color) -> None:
        api, _, ng = color
        nodes = api.color.list_nodes("clip-1")
        assert len(nodes) == 2
        assert nodes[0].label == "Look"
        assert nodes[1].index == 2

    def test_set_lut_failure(self, color) -> None:
        api, _, ng = color
        ng.SetLUT.return_value = False
        with pytest.raises(ColorGradeError, match="LUT"):
            api.color.set_lut("clip-1", 1, "Missing.cube")

    def test_reset_grades(self, color) -> None:
        api, _, ng = color
        ng.ResetAllGrades.return_value = True
        assert api.color.reset_all_grades("clip-1")

    def test_color_groups(self, color) -> None:
        api, _, _ = color
        group = MagicMock()
        group.GetName.return_value = "Night"
        project = api.projects.project()
        project.GetColorGroupsList.return_value = [group]
        assert api.color.list_color_groups() == [{"name": "Night"}]

        project.AddColorGroup.return_value = None
        with pytest.raises(ColorGradeError):
            api.color.create_color_group("Dup")

    def test_assign_to_group_missing(self, color) -> None:
        api, _, _ = color
        project = api.projects.project()
        project.GetColorGroupsList.return_value = []
        with pytest.raises(ColorGradeError, match="not found"):
            api.color.assign_to_color_group("clip-1", "Ghost")

    def test_gallery_albums(self, color) -> None:
        api, _, _ = color
        gallery = MagicMock()
        album = MagicMock()
        album.GetName.return_value = "Refs"
        album.GetStills.return_value = [MagicMock(), MagicMock()]
        gallery.GetGalleryStillAlbums.return_value = [album]
        gallery.GetCurrentStillAlbum.return_value = album
        album.ExportStills.return_value = True
        project = api.projects.project()
        project.GetGallery.return_value = gallery

        albums = api.color.list_gallery_albums()
        assert albums == [{"name": "Refs", "still_count": 2}]
        exported = api.color.export_gallery_stills(
            "C:/out", "ref", "png"
        )
        assert exported == 2


class TestFusionAPI:
    @pytest.fixture
    def fusion(self, connected) -> tuple:
        api, _, _, _, timeline = connected
        clip = make_clip("clip-1")
        track_counts(timeline, video=1)
        timeline.GetItemListInTrack.return_value = [clip]
        comp = MagicMock()
        tool_text = MagicMock()
        tool_text.Name = "TextPlus1"
        tool_text.GetAttrs.return_value = {"TOOLS_RegID": "TextPlus"}
        comp.GetToolList.return_value = {3: tool_text}
        comp.FindTool.return_value = tool_text
        clip.GetFusionCompByIndex.return_value = comp
        clip.GetFusionCompCount.return_value = 1
        return api, clip, comp, tool_text

    def test_list_tools(self, fusion) -> None:
        api, _, _, _ = fusion
        tools = api.fusion.list_tools("clip-1")
        assert tools == [{"id": "3", "name": "TextPlus1",
                          "regid": "TextPlus"}]

    def test_find_tool_missing(self, fusion) -> None:
        api, _, comp, _ = fusion
        comp.FindTool.return_value = None
        with pytest.raises(FusionError, match="not found"):
            api.fusion.find_tool("clip-1", "Ghost")

    def test_add_tool_failure(self, fusion) -> None:
        api, _, comp, _ = fusion
        comp.AddTool.return_value = None
        with pytest.raises(FusionError):
            api.fusion.add_tool("clip-1", "Blur")

    def test_delete_tool(self, fusion) -> None:
        api, _, _, tool_text = fusion
        tool_text.Delete.return_value = True
        assert api.fusion.delete_tool("clip-1", "TextPlus1")

    def test_set_and_get_input(self, fusion) -> None:
        api, _, _, tool_text = fusion
        input_obj = {1: MagicMock()}
        input_obj[1].GetAttrs.return_value = {"INPS_Name": "StyledText"}
        tool_text.GetInputList.return_value = input_obj

        assert api.fusion.set_input("clip-1", "TextPlus1", "StyledText",
                                    "HELLO") is True
        input_obj[1].__setitem__.assert_called_with(0, "HELLO")

        input_obj[1].__getitem__.return_value = "WORLD"
        assert api.fusion.get_input("clip-1", "TextPlus1",
                                    "StyledText") == "WORLD"

    def test_set_input_missing_input(self, fusion) -> None:
        api, _, _, tool_text = fusion
        tool_text.GetInputList.return_value = {}
        with pytest.raises(FusionError):
            api.fusion.set_input("clip-1", "TextPlus1", "Nope", 1)

    def test_set_expression(self, fusion) -> None:
        api, _, _, tool_text = fusion
        input_obj = {4: MagicMock()}
        input_obj[4].GetAttrs.return_value = {"INPS_Name": "Blend"}
        tool_text.GetInputList.return_value = input_obj
        assert api.fusion.set_expression("clip-1", "Merge2_1", "Blend",
                                         "clamp(time,0,1)") is True
        input_obj[4].SetExpression.assert_called_once()

    def test_import_comp(self, fusion) -> None:
        api, clip, comp, _ = fusion
        before = ["Comp1"]
        after = ["Comp1", "Imported"]
        clip.GetFusionCompNameList.side_effect = [before, after]
        comp2 = MagicMock()
        clip.ImportFusionComp.return_value = comp2

        result = api.fusion.import_comp("clip-1", "title.comp")
        assert result["comp_name"] == "Imported"
        assert result["total_comps"] == 2

    def test_import_comp_failure(self, fusion) -> None:
        api, clip, _, _ = fusion
        clip.ImportFusionComp.return_value = None
        with pytest.raises(FusionError):
            api.fusion.import_comp("clip-1", "bad.comp")

    def test_run_lua(self, fusion) -> None:
        api, _, comp, _ = fusion
        result = api.fusion.run_lua("clip-1", "comp:FindTool('X')")
        assert result["status"] == "executed"


class TestDeliverAPI:
    @pytest.fixture
    def deliver(self, connected) -> tuple:
        api, _, _, project, _ = connected
        return api, project

    def test_formats_codecs(self, deliver) -> None:
        api, project = deliver
        project.GetRenderFormats.return_value = {"MP4": "mp4"}
        project.GetRenderCodecs.return_value = {"H.264": "H264"}
        assert api.deliver.list_render_formats() == {"MP4": "mp4"}
        codecs = api.deliver.list_render_codecs("mp4")
        assert codecs == {"H.264": "H264"}

    def test_codec_unknown_format(self, deliver) -> None:
        api, project = deliver
        project.GetRenderCodecs.return_value = None
        from src.utils.exceptions import ExportError

        with pytest.raises(ExportError):
            api.deliver.list_render_codecs("nope")

    def test_configure_render_marks(self, deliver) -> None:
        api, project = deliver
        project.SetRenderSettings.return_value = True
        assert api.deliver.configure_render("C:/out", "master", mark_in=10,
                                            mark_out=100)
        settings = project.SetRenderSettings.call_args[0][0]
        assert settings["SelectAllFrames"] == 0
        assert settings["MarkIn"] == 10
        assert settings["MarkOut"] == 100

    def test_add_job_requires_id(self, deliver) -> None:
        api, project = deliver
        project.AddRenderJob.return_value = "job-1"
        assert api.deliver.add_render_job() == "job-1"
        project.AddRenderJob.return_value = None
        from src.utils.exceptions import ExportError

        with pytest.raises(ExportError):
            api.deliver.add_render_job()

    def test_job_status(self, deliver) -> None:
        api, project = deliver
        project.GetRenderJobStatus.return_value = {
            "JobName": "master", "Status": "Rendering",
            "CompletionPercentage": 40,
        }
        status = api.deliver.get_job_status("job-1")
        assert status.status == "Rendering"
        assert status.completion == 40.0

    def test_job_status_missing(self, deliver) -> None:
        api, project = deliver
        project.GetRenderJobStatus.return_value = {}
        from src.utils.exceptions import ExportError

        with pytest.raises(ExportError, match="not found"):
            api.deliver.get_job_status("ghost")

    def test_quick_export_dict_result(self, deliver) -> None:
        api, project = deliver
        project.RenderWithQuickExport.return_value = {"Status": "Done"}
        result = api.deliver.quick_export("H.264 Social")
        assert result["Status"] == "Done"

    def test_still_extension_validation(self, deliver) -> None:
        api, _ = deliver
        from src.utils.exceptions import ValidationError

        with pytest.raises(ValidationError):
            api.deliver.export_current_frame_as_still("frame.txt")


class TestSmartOps:
    def test_magic_mask_modes(self, connected) -> None:
        api, _, _, _, timeline = connected
        clip = make_clip("clip-1")
        track_counts(timeline, video=1)
        timeline.GetItemListInTrack.return_value = [clip]
        clip.CreateMagicMask.return_value = True
        assert api.clips.create_magic_mask("clip-1", "BI")
        clip.CreateMagicMask.assert_called_with("BI")

    def test_stabilize_failure(self, connected) -> None:
        api, _, _, _, timeline = connected
        clip = make_clip("clip-1")
        track_counts(timeline, video=1)
        timeline.GetItemListInTrack.return_value = [clip]
        clip.Stabilize.return_value = False
        from src.utils.exceptions import ClipError

        with pytest.raises(ClipError):
            api.clips.stabilize("clip-1")
