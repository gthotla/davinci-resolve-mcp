# DaVinci Resolve MCP Server

A Model Context Protocol (MCP) server and typed Python automation toolkit that bridges AI coding/editing assistants with **DaVinci Resolve Studio 20**.

It exposes **154 MCP tools**, **6 editorial workflow prompts**, and **174 typed wrapper methods** across 7 DaVinci Resolve domains—allowing an AI agent to manage projects, organize media, assemble timelines, perform primary color grading, build expression-driven Fusion compositions, generate subtitles, and render exports.

---

## Features

- **154 MCP Tools** ([`src/tools/`](src/tools/)) across 9 modules:
  - **Timeline Editing** (`28`): track management, three-point/place media edits, J/L-cuts, markers, scene cut detection, timeline export
  - **Media Pool** (`26`): bin organization, media import/relink, transcription, metadata export
  - **Clips & Timeline Items** (`26`): clip inspection, transforms, composite/scaling modes, takes, ripple deletes
  - **Projects & Databases** (`19`): project lifecycle, database switching, project settings, save/export
  - **Color Grading** (`19`): ASC CDL grading, LUTs, node inspection, grade copying, color groups, gallery stills
  - **Deliver & Render** (`16`): format/codec discovery, render presets, job queue management, quick export
  - **Fusion** (`13`): node/tool creation, input/expression control, Lua `RunScript` execution, comp import
  - **Smart Ops** (`4`) & **Audio/Subtitles** (`3`): Magic Mask, stabilization, smart reframe, audio-to-subtitles
- **6 Built-in MCP Prompts & Playbook Resource** ([`src/server.py`](src/server.py)):
  - Prompts: `edit_grammar`, `rough_cut`, `fine_cut`, `picture_lock`, `color_pass`, `finish_and_deliver`
  - Resource: `edit-grammar://playbook` ([`docs/editing_playbook.md`](docs/editing_playbook.md))
- **Lazy-Loaded Resolve Bindings** ([`src/resolve/connection.py`](src/resolve/connection.py)):
  - `DaVinciResolveScript` is imported lazily on first use, so the server, CLI, and unit tests can be imported and tested without DaVinci Resolve running.

---

## Architecture

```mermaid
flowchart LR
    Client["MCP Client (OpenCode / Claude)"] -->|stdio / HTTP| Server["ResolveMCPServer (src/server.py)"]
    Server --> Tools["MCP Tool Modules (src/tools/)"]
    Tools --> API["ResolveAPI Facade (src/resolve/)"]
    API --> Conn["ResolveConnection (lazy DaVinciResolveScript)"]
    Conn --> Resolve["DaVinci Resolve Studio 20"]
```

---

## Project Structure

```text
davinci/
├── main.py                  # CLI entry point (`stdio` and `http` MCP modes)
├── opencode.json            # MCP client config (`python main.py stdio`)
├── requirements.txt         # Python dependencies
├── setup.py                 # Package configuration
├── pytest.ini               # Pytest configuration
├── src/
│   ├── config.py            # Environment & Resolve script path settings
│   ├── server.py            # MCP server, prompts, and playbook resource
│   ├── resolve_api.py       # Back-compat shim re-exporting src.resolve
│   ├── resolve/             # Typed domain wrappers (projects, media_pool, timelines,
│   │                        # timeline_items, color, fusion, deliver, models)
│   ├── tools/               # 9 MCP tool modules (154 tools total)
│   └── utils/               # Constants, typed exceptions, logger, parsers, validators
├── tests/                   # Mocked unit test suite (99 tests)
├── docs/
│   ├── editing_playbook.md  # Editorial grammar & workflow guide (MCP resource)
│   ├── tools-reference.md   # Auto-generated reference of all 154 MCP tools
│   └── archive/             # Legacy planning & session handoff docs
├── examples/
│   ├── scripts/             # Standalone grading & Fusion automation scripts
│   ├── example_outputs/     # Sample outputs
│   └── sample_videos/       # Sample media
└── docker/                  # Container configuration
```

---

## Prerequisites

- **DaVinci Resolve Studio 20** (running locally)
- **External Scripting enabled** in DaVinci Resolve:
  `Preferences > System > General > External scripting using > Local`
- **Python 3.12+** (tested on Windows with Python 3.12)

---

## Quick Start

1. **Install dependencies:**
   ```powershell
   pip install -r requirements.txt
   ```

2. **Configure environment (optional):**
   Copy `.env.example` to `.env` if you need to override the default `DaVinciResolveScript` module path.

3. **Run the MCP server:**
   - Over `stdio` (for MCP clients like OpenCode / Claude):
     ```powershell
     python main.py stdio
     ```
   - Over `http`:
     ```powershell
     python main.py http --host 127.0.0.1 --port 8000
     ```

4. **Connect any MCP-compatible agent:**

   This server uses the standard **MCP `stdio` transport** (`python main.py stdio`) and works with any MCP client.

   - **Standard MCP (`mcpServers`)** — Claude Desktop, Claude Code, Cursor, Windsurf, Antigravity:
     ```json
     {
       "mcpServers": {
         "resolve-mcp": {
           "command": "python",
           "args": ["main.py", "stdio"],
           "cwd": "/path/to/davinci"
         }
       }
     }
     ```
   - **OpenCode** — already configured in [`opencode.json`](opencode.json).
   - **VS Code / GitHub Copilot (`.vscode/mcp.json`)**:
     ```json
     {
       "servers": {
         "resolve-mcp": {
           "type": "stdio",
           "command": "python",
           "args": ["main.py", "stdio"]
         }
       }
     }
     ```

   See [`docs/tools-reference.md`](docs/tools-reference.md) for the full list of 154 tools, and [`AGENTS.md`](AGENTS.md) for agent coding guidelines.

---

## Running Example Scripts

With DaVinci Resolve Studio open and a project loaded, run any standalone script from the repo root:

```powershell
python -m examples.scripts.grade_cinematic
python -m examples.scripts.create_text_morph
```

---

## Running Tests

All unit tests mock `DaVinciResolveScript` and run without DaVinci Resolve open:

```powershell
python -m pytest tests/ -v
```

---

## Known DaVinci Resolve API Limitations

These constraints are imposed by DaVinci Resolve's Python scripting API itself:

- **Color grading**: Only ASC CDL (`SetCDL`) and LUTs are exposed via Python; creating new serial/parallel nodes, power windows, or qualifiers is not supported by the API.
- **Fusion animation**: `SetInput()` sets static values only and cannot create keyframes. Animated comps use `SetExpression()` or Lua scripts via `RunScript()`.
- **No real-time playback**: Agents inspect timelines via clip metadata, markers, and exported frame stills (`export_frame_still`).
