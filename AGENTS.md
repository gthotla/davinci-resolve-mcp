# AGENTS.md — DaVinci Resolve MCP Server & Automation

This file follows the open [AGENTS.md](https://agents.md/) standard and provides project context, commands, and constraints for any AI coding agent.

## Project Overview
Python MCP (Model Context Protocol) server and typed automation wrapper (`ResolveAPI`) for **DaVinci Resolve Studio 20**.

## Quick Start
```powershell
# Run the MCP server (standard stdio transport)
python main.py stdio

# Run standalone example scripts (requires Resolve Studio open)
python -m examples.scripts.grade_cinematic
python -m examples.scripts.grade_village_cinematic
python -m examples.scripts.create_text_morph
```

## Key Files

| Path | Purpose |
|------|---------|
| `main.py` | CLI entry point (`stdio` and `http` MCP transports) |
| `src/server.py` | `ResolveMCPServer` — registers 154 tools, 6 prompts, and playbook resource |
| `src/resolve/` | Typed domain wrappers (`projects`, `media_pool`, `timelines`, `clips`, `color`, `fusion`, `deliver`) |
| `src/resolve_api.py` | Back-compat shim re-exporting `src.resolve` for standalone scripts |
| `src/tools/` | 9 MCP tool modules exposing `ResolveAPI` over MCP |
| `docs/editing_playbook.md` | Editorial grammar and workflow guide (served as `edit-grammar://playbook`) |
| `docs/tools-reference.md` | Reference of all 154 MCP tools |
| `tests/` | Unit tests (mocked `DaVinciResolveScript`, 99 tests) |
| `opencode.json` | MCP client configuration (`python main.py stdio`) |

## Commands
- **Run tests**: `python -m pytest tests/ -v`
- **Run MCP server**: `python main.py stdio`
- **Run an example script**: `python -m examples.scripts.<script_name>`
- **Check wrapper import**: `python -c "from src.resolve import ResolveAPI; api = ResolveAPI()"`

## Conventions
- **All Resolve API calls go through `src/resolve/`** — never import `DaVinciResolveScript` directly in tools or scripts.
- **API wrapper methods return Python dataclasses** — `ProjectInfo`, `TimelineInfo`, `ClipInfo`, etc. (see `src/resolve/models.py`).
- **Error handling** — All failures raise typed exceptions from `src/utils/exceptions.py`.
- **MCP `stdio` hygiene** — Never write logs to `stdout`; `src/utils/logger.py` logs strictly to `sys.stderr`.
- **Fusion comps use expressions** — `SetExpression()` on Input objects (keyframes not supported by API).

## Critical Resolve 20 API Context
- **Resolve Studio 20.0.0.49**, Python 3.12
- **Module path**: `C:\ProgramData\Blackmagic Design\DaVinci Resolve\Support\Developer\Scripting\Modules`
- **ASC CDL** is the only color grading method via Python API (`SetCDL()` dict format)
- **No API method** to create additional serial color nodes, qualifiers, or power windows
- **GetItemListInTrack()** replaces deprecated `GetClips()` for clip enumeration
- **GetNumNodes()/GetNodeLabel()** moved from `TimelineItem` to `NodeGraph` in Resolve 20
- **AddRenderJob()** returns string job ID (not `bool`) in Resolve 20
- **SaveProject()** is on `ProjectManager`, not `Project`

## Fusion Comp Limitations
- `SetInput()` sets static values only — cannot create keyframes
- `tool.Size[0] = value` fails silently (no keyframes created)
- Use `input.SetExpression("expr")` for animation
- `tool.AddModifier("Follower")` returns `None` — use `fc.RunScript(Lua)` instead
- `tool.Delete()` works for removing tools
- `fc.Execute()` and `fc.RunScript()` return `None` (Lua return values lost)

## When Running Scripts
- Always check that DaVinci Resolve Studio is running with External Scripting enabled and a project is loaded
- `api.connection._resolve` and `api.connection._project_manager` are lazy-initialized on first call
- Scripts typically call `api.projects.save_project()` at the end
