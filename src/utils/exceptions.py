class ResolveMCPError(Exception):
    """Base exception for all Resolve MCP errors."""


class ResolveConnectionError(ResolveMCPError):
    """DaVinci Resolve is not running or the API is unavailable."""


class ProjectError(ResolveMCPError):
    """Project-level operation failed (not found, not open, etc.)."""


class TimelineError(ResolveMCPError):
    """Timeline-level operation failed."""


class ClipError(ResolveMCPError):
    """Clip-level operation failed."""


class MediaPoolError(ResolveMCPError):
    """Media pool / bin operation failed."""


class ColorGradeError(ResolveMCPError):
    """Color grading operation failed."""


class FusionError(ResolveMCPError):
    """Fusion composition operation failed."""


class ExportError(ResolveMCPError):
    """Render/export operation failed."""


class ValidationError(ResolveMCPError):
    """Input validation failed."""
