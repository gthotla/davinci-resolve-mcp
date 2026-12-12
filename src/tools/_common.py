"""Shared helpers for MCP tool modules."""

from __future__ import annotations

import asyncio
from typing import Any, Callable

from src.utils.exceptions import ResolveMCPError
from src.utils.logger import setup_logger

logger = setup_logger(__name__)

SyncHandler = Callable[[dict], Any]


def tool(name: str, description: str, properties: dict | None,
         required: list[str] | None, fn: SyncHandler) -> dict[str, Any]:
    """Register a tool from a plain (sync) handler function.

    The returned handler is async (MCP servers await it) and converts
    typed exceptions into structured ``{"ok": False}`` responses instead
    of crashing the protocol stream.
    """

    async def handler(arguments: dict) -> dict:
        try:
            result = fn(arguments or {})
            if asyncio.iscoroutine(result):
                result = await result
            if isinstance(result, dict):
                result.setdefault("ok", True)
                return result
            return {"ok": True, "result": result}
        except ResolveMCPError as e:
            logger.warning("tool %s failed: %s", name, e)
            return {"ok": False, "error": str(e)}
        except Exception as e:
            logger.exception("unexpected tool error in %s", name)
            return {"ok": False, "error": f"{type(e).__name__}: {e}"}

    return {
        "name": name,
        "description": description,
        "inputSchema": {
            "type": "object",
            "properties": properties or {},
            "required": required or [],
        },
        "handler": handler,
    }


def s(args: dict, key: str, default: str | None = None) -> str | None:
    value = args.get(key)
    return default if value is None else str(value)


def i(args: dict, key: str, default: int | None = None) -> int | None:
    value = args.get(key)
    if value is None:
        return default
    return int(value)


def f(args: dict, key: str, default: float | None = None) -> float | None:
    value = args.get(key)
    if value is None:
        return default
    return float(value)


def b(args: dict, key: str, default: bool = False) -> bool:
    value = args.get(key)
    return default if value is None else bool(value)


def lst(args: dict, key: str) -> list[str]:
    value = args.get(key) or []
    return [str(v) for v in value]


def dataclass_list(items: list[Any]) -> list[dict]:
    from dataclasses import asdict

    return [asdict(item) for item in items]
