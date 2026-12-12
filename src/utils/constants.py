from pathlib import Path

PACKAGE_DIR = Path(__file__).resolve().parent.parent
PROJECT_DIR = PACKAGE_DIR.parent

DEFAULT_RESOLVE_SCRIPT_PATH = Path(
    "C:/ProgramData/Blackmagic Design/DaVinci Resolve/Support/Developer/Scripts"
)

RESOLVE_API_MODULE = "DaVinciResolveScript"

FRAME_RATES = [23.98, 24, 25, 29.97, 30, 50, 59.94, 60]

RESOLUTIONS = {
    "HD": (1920, 1080),
    "UHD_4K": (3840, 2160),
    "DCI_4K": (4096, 2160),
    "DCI_2K": (2048, 1080),
}

COLOR_SPACES = ["Rec.709", "DCI P3", "Rec.2020", "Linear", "Log"]

CODEC_OPTIONS = {
    "editing": ["ProRes", "DNxHD", "DNxHR"],
    "web": ["H.264", "H.265"],
    "cinema": ["DCI Interop", "ProRes"],
}

AUDIO_CODECS = ["AAC", "PCM", "AC3", "Dolby Digital Plus"]
AUDIO_SAMPLE_RATES = [44100, 48000, 96000]
AUDIO_CHANNEL_CONFIGS = ["Mono", "Stereo", "5.1", "7.1"]

LIFT_DEFAULT = 0.0
GAMMA_DEFAULT = 1.0
GAIN_DEFAULT = 1.0
