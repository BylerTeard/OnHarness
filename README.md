<div align="center">

## OnHarness — Harness the model. Own the loop.

Desktop AI agent harness built from scratch in Python. Bring your own model and let the agent work alongside you.

<p>
  <img src="https://img.shields.io/badge/Python-3.11%2B-3776AB?logo=python&amp;logoColor=white&amp;style=flat-square" alt="Python 3.11+">
  <img src="https://img.shields.io/badge/Flet-1.2%2B-02569B?style=flat-square" alt="Flet 1.2+">
  <img src="https://img.shields.io/badge/API-OpenAI--compatible-412991?style=flat-square" alt="OpenAI-compatible APIs">
  <img src="https://img.shields.io/badge/Shell-sandboxed-0F766E?style=flat-square" alt="Sandboxed shell">
  <img src="https://img.shields.io/badge/Features-MCP%20%C2%B7%20Skills%20%C2%B7%20Memory-0891B2?style=flat-square" alt="MCP, Skills, Memory">
  <img src="https://img.shields.io/badge/License-MIT-green?style=flat-square" alt="MIT License">
  <img src="https://img.shields.io/badge/status-early%20development-orange?style=flat-square" alt="Early development">
</p>

[Getting started](#getting-started) · [Architecture](#architecture) · [Features](#features)

<br>

<img src="docs/assets/demo-app.jpg" alt="OnHarness writing index.html" width="860">

<br>

<img src="docs/assets/demo-result.jpg" alt="Generated pelican bicycle animation" width="860">

</div>

## Getting started

**Prerequisite:** [Python 3.11+](https://www.python.org/downloads/)

### Quick start

1. **Start the app**

   | macOS | Windows | Linux |
   | :---: | :---: | :---: |
   | `start_on_mac.command` | `start_on_win.bat` | `start_on_linux.sh` |

   Or run `python start.py`.

2. **Configure on first run**

   - **Connection:** Open **Settings → Connection** and add a provider.
   - **Permissions** *(optional)*: Edit shell rules in **Settings → Permissions**.

<details>
<summary>Or set up manually</summary>

1. **Create a virtual environment & install dependencies**

   ```bash
   # macOS / Linux
   python3 -m venv .venv
   .venv/bin/python -m pip install -r requirements.txt
   ```

   ```powershell
   # Windows
   py -3 -m venv .venv
   .venv\Scripts\python.exe -m pip install -r requirements.txt
   ```

2. **Launch the app**

   ```bash
   # macOS / Linux
   .venv/bin/python src/main.py
   ```

   ```powershell
   # Windows
   .venv\Scripts\python.exe src\main.py
   ```

</details>

### Data directory

- **App data** (`<repo>/.on-harness/` in dev; platform user data dir when packaged):
  - `config.json`, `desktop.json`, `mcp.json`, `permissions.json`
  - `memories/`, `skills/`, `sessions/`
  - `bin/wxc-exec.exe` *(Windows only — auto-downloaded MXC sandbox)*
- **Project data** (`<project>/.on-harness/`): `memories/`, `skills/`

## Architecture

```text
+----------------------------------------------------------+
|                   Host / Desktop / TUI                   |
+--------------------+----------------+--------------------+
                     |                ^
   Engine / Session  |                |  events / requests
   views.*Spec       |                |  (on_core.events)
                     v                |
+----------------------------------------------------------+
|  on_core (public API: Engine, Session, events, views)    |
|                                                          |
|       +------------------------------------------+       |
|       |         Engine (app coordinator)         |       |
|       +--------------------+---------------------+       |
|                            | creates                     |
|                            v                             |
|       +------------------------------------------+       |
|       |      Session (conversation handle)       |       |
|       +------------------------------------------+       |
+----------------------------+-----------------------------+
                             |
                             v
+----------------------------------------------------------+
|  on_core/_internal                                       |
|                                                          |
|  primitives -> state -> actions/model -> input           |
|                             -> guards -> loop            |
|                            |                             |
|                            v                             |
|  LLM · Messages · Schemas · Memory · Tools · Permissions |
|  Skills · MCP · Hooks · Subagent · Queue · Persistence   |
+----------------------------------------------------------+
```

`on_core` is UI-agnostic and exposes `Engine`, `Session`, `events`, `views`,
and `__version__` from its root package. It runs a local persisted engine
(per-session ephemeral connections remain available for one-off API keys);
runtime source lives under `src/` (`src/on_core`, `src/on_desktop`, `src/assets`,
`src/main.py`) with core internals under `src/on_core/_internal`. See
[ARCHITECTURE.md](docs/ARCHITECTURE.md) or [ARCHITECTURE.zh-CN.md](docs/ARCHITECTURE.zh-CN.md)
for details.

## Features

- **Agent loop & tools.** Streaming agent loop with built-in tools grouped by
  purpose (`files`, `web`, `shell`, `mcp`, `context`, `agent`).
- **Modes & permissions.**
  - `plan`: read-only (`READ` tools only).
  - `build`: default when a shell sandbox is active; runs `READ`,
    workspace-scoped `WRITE`, enabled MCP servers, and sandboxed `shell`
    (subject to static `deny` / `confirm` rules).
  - **Shell sandbox:** Seatbelt (macOS), Bubblewrap (Linux), MXC (Windows,
    auto-downloaded and Authenticode-verified). Always on when available;
    otherwise locked to `plan`.
- **Memory & skills.** User/project long-term memory, project instructions,
  and on-demand skills.
- **Subagents & hooks.** Read-only `explore` subagent and app-global lifecycle
  hooks.
- **MCP & web access.** External MCP servers and opt-in web search/fetch.
- **Desktop UI & persistence.** Multi-conversation desktop app with streaming
  transcript, settings, and atomic JSON session persistence.

## License

MIT — see [LICENSE](LICENSE) for details.
