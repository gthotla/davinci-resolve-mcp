from __future__ import annotations

import sys
from pathlib import Path
from typing import Any

from src.config import settings
from src.utils.exceptions import ResolveConnectionError
from src.utils.logger import setup_logger

logger = setup_logger(__name__)


class ResolveConnection:
    """Lazy connection to a running DaVinci Resolve instance.

    The underlying ``DaVinciResolveScript`` module is only imported on first
    use so the package can be imported (and unit-tested) without Resolve
    running.
    """

    def __init__(self) -> None:
        self._resolve: Any = None
        self._project_manager: Any = None

    def _module_search_path(self) -> Path:
        return Path(settings.resolve_script_path)

    def _ensure_connected(self) -> None:
        if self._resolve is not None:
            return
        module_path = self._module_search_path()
        if str(module_path) not in sys.path and module_path.exists():
            sys.path.insert(0, str(module_path))
        try:
            import importlib

            module = importlib.import_module("DaVinciResolveScript")
            self._resolve = module.scriptapp("Resolve")
        except ImportError:
            self._resolve = None
        if self._resolve is None:
            raise ResolveConnectionError(
                "DaVinci Resolve is not running or the Python API module is not "
                "available. Make sure Resolve Studio is open and scripting is "
                "enabled in Preferences > System > General > External scripting."
            )
        self._project_manager = self._resolve.GetProjectManager()
        logger.info("Connected to DaVinci Resolve %s", self.version_string())

    @property
    def resolve(self) -> Any:
        self._ensure_connected()
        return self._resolve

    @property
    def project_manager(self) -> Any:
        self._ensure_connected()
        return self._project_manager

    def version_string(self) -> str:
        try:
            return str(self._resolve.GetVersionString())
        except Exception:
            return "unknown"

    def open_page(self, page: str) -> bool:
        valid = {"media", "cut", "edit", "fusion", "color", "fairlight", "deliver"}
        if page not in valid:
            raise ValueError(f"page must be one of {sorted(valid)}, got '{page}'")
        return bool(self.resolve.OpenPage(page))

    def current_page(self) -> str | None:
        page = self.resolve.GetCurrentPage()
        return str(page) if page else None
