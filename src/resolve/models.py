from __future__ import annotations

from dataclasses import dataclass, field


@dataclass
class ProjectInfo:
    name: str
    timeline_count: int = 0
    is_loaded: bool = False


@dataclass
class DatabaseInfo:
    db_type: str
    db_name: str
    ip_address: str | None = None


@dataclass
class TimelineInfo:
    name: str
    track_count: int
    clip_count: int
    start_timecode: str
    fps: float
    resolution: tuple[int, int]
    unique_id: str | None = None


@dataclass
class TrackInfo:
    track_type: str
    index: int
    name: str | None = None
    subtype: str | None = None
    enabled: bool = True
    locked: bool = False
    clip_count: int = 0


@dataclass
class ClipInfo:
    id: str
    name: str
    track_type: str
    track_index: int
    start_frame: int
    end_frame: int
    duration_frames: int


@dataclass
class ClipProperties:
    id: str
    name: str
    duration_frames: int
    fps: float
    resolution: tuple[int, int]
    color_space: str
    reel_name: str
    raw_properties: dict = field(default_factory=dict)


@dataclass
class MarkerInfo:
    frame: int
    color: str
    name: str
    note: str
    duration: int
    custom_data: str = ""


@dataclass
class NodeInfo:
    index: int
    label: str
    enabled: bool
    cache_mode: int | None = None
    lut: str | None = None
    tools: list[str] = field(default_factory=list)


@dataclass
class ColorGrade:
    lift: list[float] = field(default_factory=lambda: [0.0, 0.0, 0.0])
    gamma: list[float] = field(default_factory=lambda: [1.0, 1.0, 1.0])
    gain: list[float] = field(default_factory=lambda: [1.0, 1.0, 1.0])
    offset: list[float] = field(default_factory=lambda: [0.0, 0.0, 0.0])
    contrast: float = 1.0
    saturation: float = 1.0

    def to_cdl(self, node_index: int = 1) -> dict[str, str]:
        return {
            "NodeIndex": str(node_index),
            "Slope": f"{self.gain[0]} {self.gain[1]} {self.gain[2]}",
            "Offset": f"{self.lift[0]} {self.lift[1]} {self.lift[2]}",
            "Power": f"{self.gamma[0]} {self.gamma[1]} {self.gamma[2]}",
            "Saturation": str(self.saturation),
        }


@dataclass
class MediaPoolItemInfo:
    id: str
    name: str
    file_path: str | None = None
    duration_frames: int | None = None
    fps: float | None = None
    clip_color: str | None = None
    flags: list[str] = field(default_factory=list)
    properties: dict = field(default_factory=dict)


@dataclass
class BinInfo:
    name: str
    clip_count: int
    subfolder_count: int
    unique_id: str | None = None


@dataclass
class RenderJobInfo:
    job_id: str
    name: str
    status: str
    timeline_name: str | None = None
    target_dir: str | None = None
    completion: float | None = None


@dataclass
class TakeInfo:
    index: int
    start_frame: int
    end_frame: int
    media_pool_item_id: str | None = None
    selected: bool = False


@dataclass
class FusionCompInfo:
    name: str
    index: int
    tool_count: int = 0
