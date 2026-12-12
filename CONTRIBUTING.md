# Contributing to DaVinci Resolve MCP

Thank you for your interest in contributing! This project bridges AI agents with DaVinci Resolve Studio 20 using the open Model Context Protocol (MCP) and `AGENTS.md` standards.

## Development Setup

1. **Fork & clone** the repository:
   ```bash
   git clone https://github.com/<your-username>/davinci-resolve-mcp.git
   cd davinci-resolve-mcp
   ```
2. **Install dependencies** (Python 3.12+ recommended):
   ```bash
   pip install -r requirements.txt
   ```
3. **Run the unit tests** (no DaVinci Resolve installation required):
   ```bash
   python -m pytest tests/ -v
   ```

## Project Conventions

Please follow the guidelines in [AGENTS.md](AGENTS.md):

- **Wrap all Resolve API calls in `src/resolve/`** — never import `DaVinciResolveScript` directly in MCP tool handlers or scripts.
- **Return typed dataclasses** from `src/resolve/models.py` and raise typed exceptions from `src/utils/exceptions.py`.
- **Keep MCP `stdio` clean** — never print or log to `stdout`; use `setup_logger()` from `src/utils/logger.py` (writes to `sys.stderr`).
- **Write unit tests** with mocked Resolve objects in `tests/` for any new wrapper methods or MCP tools.
- **Update documentation** — if you add or modify MCP tools, update [docs/tools-reference.md](docs/tools-reference.md).

## Submitting a Pull Request

1. Create a feature branch from `main` (e.g., `feat/add-fairlight-tools` or `fix/cdl-contrast`).
2. Ensure `python -m pytest tests/ -v` passes with zero failures.
3. Open a pull request describing what changed, why, and whether it was tested against a live DaVinci Resolve Studio instance or mocked tests.
