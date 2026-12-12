from src.utils.exceptions import ValidationError


def require_non_empty(value: str, name: str = "value") -> str:
    if not value or not value.strip():
        raise ValidationError(f"{name} must not be empty")
    return value.strip()


def require_positive_int(value: int, name: str = "value") -> int:
    if not isinstance(value, int) or value < 0:
        raise ValidationError(f"{name} must be a non-negative integer")
    return value


def require_in_range(
    value: float, lo: float, hi: float, name: str = "value"
) -> float:
    if value < lo or value > hi:
        raise ValidationError(f"{name} must be between {lo} and {hi}")
    return value


FRAME_RATES = {23.98, 24, 25, 29.97, 30, 50, 59.94, 60}
RESOLUTIONS = {(1920, 1080), (3840, 2160), (4096, 2160), (2048, 1080)}


def validate_frame_rate(fps: float) -> float:
    if fps not in FRAME_RATES:
        raise ValidationError(
            f"Unsupported frame rate {fps}. Supported: {sorted(FRAME_RATES)}"
        )
    return fps
