from __future__ import annotations

import time
from pathlib import Path
from typing import Any

from src.resolve.base import DomainAPI
from src.resolve.models import RenderJobInfo
from src.utils.exceptions import ExportError, ValidationError


class DeliverAPI(DomainAPI):
    """Deliver page: render settings with dynamic format/codec validation,
    render job queue management, presets, quick export."""

    def list_render_formats(self) -> dict[str, str]:
        return {str(k): str(v)
                for k, v in (self.project().GetRenderFormats() or {}).items()}

    def list_render_codecs(self, render_format: str) -> dict[str, str]:
        codecs = self.project().GetRenderCodecs(render_format) or {}
        if not codecs:
            raise ExportError(
                f'Unknown render format "{render_format}". '
                f"Available: {sorted(self.list_render_formats())}"
            )
        return {str(k): str(v) for k, v in codecs.items()}

    def set_format_and_codec(self, render_format: str, codec: str) -> bool:
        codecs = self.list_render_codecs(render_format)
        codec_name = codecs.get(codec, codec)
        ok = self.project().SetCurrentRenderFormatAndCodec(render_format,
                                                           codec_name)
        if not ok:
            raise ExportError(
                f"Failed to set render format '{render_format}' "
                f"codec '{codec}'"
            )
        return True

    def current_format_and_codec(self) -> dict[str, str]:
        raw = self.project().GetCurrentRenderFormatAndCodec() or {}
        return {"format": str(raw.get("format", "")),
                "codec": str(raw.get("codec", ""))}

    def configure_render(self, target_directory: str, filename: str,
                         resolution: tuple[int, int] | None = None,
                         frame_rate: float | None = None,
                         quality: int | str = "High",
                         export_video: bool = True,
                         export_audio: bool = True,
                         mark_in: int | None = None,
                         mark_out: int | None = None,
                         replace_existing: bool = False) -> bool:
        render_settings: dict[str, Any] = {
            "TargetDir": str(Path(target_directory)),
            "CustomName": filename,
            "ExportVideo": export_video,
            "ExportAudio": export_audio,
            "ReplaceExistingFilesInPlace": replace_existing,
        }
        if mark_in is not None and mark_out is not None:
            render_settings["SelectAllFrames"] = 0
            render_settings["MarkIn"] = mark_in
            render_settings["MarkOut"] = mark_out
        else:
            render_settings["SelectAllFrames"] = 1
        if resolution:
            render_settings["FormatWidth"] = resolution[0]
            render_settings["FormatHeight"] = resolution[1]
        if frame_rate:
            render_settings["FrameRate"] = frame_rate
        render_settings["VideoQuality"] = quality
        project = self.project()
        try:
            project.LoadRenderPreset("")
        except Exception:
            pass
        ok = project.SetRenderSettings(render_settings)
        if not ok:
            raise ExportError(
                "Resolve rejected render settings "
                f"(keys: {sorted(render_settings)})"
            )
        return True

    def add_render_job(self) -> str:
        job_id = self.project().AddRenderJob()
        if not job_id:
            raise ExportError("Failed to add render job")
        return str(job_id)

    def start_rendering(self, job_ids: list[str] | None = None,
                        interactive: bool = False) -> bool:
        project = self.project()
        if job_ids:
            ok = project.StartRendering(job_ids, interactive)
        else:
            ok = project.StartRendering(interactive)
        if not ok:
            raise ExportError("Failed to start rendering")
        return True

    def stop_rendering(self) -> None:
        self.project().StopRendering()

    def is_rendering(self) -> bool:
        return bool(self.project().IsRenderingInProgress())

    def wait_for_job(self, job_id: str, timeout_s: float = 600.0,
                     poll_interval_s: float = 2.0) -> RenderJobInfo:
        deadline = time.monotonic() + timeout_s
        while time.monotonic() < deadline:
            status = self.get_job_status(job_id)
            if status.status.lower() in ("done", "complete", "completed",
                                         "success", "failed", "cancelled"):
                return status
            time.sleep(poll_interval_s)
        raise ExportError(
            f"Render job {job_id} still not finished after {timeout_s}s"
        )

    def get_job_status(self, job_id: str) -> RenderJobInfo:
        raw = self.project().GetRenderJobStatus(job_id) or {}
        if not raw:
            raise ExportError(f'Render job "{job_id}" not found')
        completion = raw.get("CompletionPercentage")
        return RenderJobInfo(
            job_id=job_id,
            name=str(raw.get("JobName", "")),
            status=str(raw.get("Status", "")),
            target_dir=str(raw.get("TargetDir", "")) or None,
            completion=float(completion) if completion is not None else None,
        )

    def list_render_jobs(self) -> list[RenderJobInfo]:
        jobs = self.project().GetRenderJobList() or []
        result = []
        for j in jobs:
            if isinstance(j, dict):
                completion = j.get("CompletionPercentage")
                result.append(
                    RenderJobInfo(
                        job_id=str(j.get("JobId", "")),
                        name=str(j.get("JobName", "")),
                        status=str(j.get("Status", "")),
                        timeline_name=str(j.get("TimelineName", "")) or None,
                        target_dir=str(j.get("TargetDir", "")) or None,
                        completion=(
                            float(completion)
                            if completion is not None else None
                        ),
                    )
                )
        return result

    def delete_render_job(self, job_id: str) -> bool:
        ok = self.project().DeleteRenderJob(job_id)
        if not ok:
            raise ExportError(f'Failed to delete render job "{job_id}"')
        return True

    def clear_render_queue(self) -> bool:
        return bool(self.project().DeleteAllRenderJobs())

    def list_render_presets(self) -> list[dict[str, Any]]:
        presets = self.project().GetRenderPresetList() or []
        return [p for p in presets if isinstance(p, dict)]

    def load_render_preset(self, preset_name: str) -> bool:
        ok = self.project().LoadRenderPreset(preset_name)
        if not ok:
            raise ExportError(f'Render preset "{preset_name}" not found')
        return True

    def quick_export(self, preset_name: str, target_directory: str | None = None,
                     filename: str | None = None) -> dict[str, Any]:
        params: dict[str, Any] = {}
        if target_directory:
            params["TargetDir"] = str(Path(target_directory))
        if filename:
            params["CustomName"] = filename
        result = self.project().RenderWithQuickExport(preset_name,
                                                      params or None)
        if isinstance(result, dict):
            return result
        raise ExportError(f"Quick export '{preset_name}' failed: {result}")

    def export_current_frame_as_still(self, file_path: str) -> bool:
        if not file_path.lower().endswith((".png", ".jpg", ".jpeg", ".tif",
                                           ".tiff", ".dpx", ".bmp")):
            raise ValidationError(
                "file_path must end in an image extension "
                "(png/jpg/tif/dpx/bmp)"
            )
        ok = self.project().ExportCurrentFrameAsStill(file_path)
        if not ok:
            raise ExportError(f"Failed to export still to {file_path}")
        return True
