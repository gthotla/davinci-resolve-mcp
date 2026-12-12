from __future__ import annotations

import asyncio
import sys

import click

from src.config import settings
from src.server import ResolveMCPServer
from src.utils.logger import setup_logger

logger = setup_logger(__name__)


@click.group()
def cli() -> None:
    """Resolve MCP Server - Bridge DaVinci Resolve with AI agents via MCP."""


@cli.command()
def stdio() -> None:
    """Run the MCP server over stdio (standard MCP transport)."""
    server = ResolveMCPServer()
    asyncio.run(server.run_stdio())


@cli.command()
@click.option("--host", default="127.0.0.1", help="HTTP host")
@click.option("--port", default=8000, type=int, help="HTTP port")
def http(host: str, port: int) -> None:
    """Run the MCP server over HTTP."""
    server = ResolveMCPServer()
    asyncio.run(server.run_http(host=host, port=port))


if __name__ == "__main__":
    cli()
