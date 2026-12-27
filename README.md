# onHarness

**Harness the model. Own the loop.**

<p align="center">
  <img src="https://img.shields.io/badge/Python-3.11%2B-3776AB?logo=python&amp;logoColor=white&amp;style=flat-square" alt="Python 3.11+">
  <img src="https://img.shields.io/badge/Flet-1.x-02569B?style=flat-square" alt="Flet 1.x">
  <img src="https://img.shields.io/badge/API-OpenAI--compatible-412991?style=flat-square" alt="OpenAI-compatible APIs">
  <img src="https://img.shields.io/badge/License-MIT-green?style=flat-square" alt="MIT License">
  <img src="https://img.shields.io/badge/status-early%20development-orange?style=flat-square" alt="Early development">
</p>

onHarness is a desktop AI agent harness built from scratch. Bring your own
model and let the agent work alongside you.

*A hands-on learning project for an AI agent harness — still in early
development.*

<p align="center">
  <img src="docs/assets/home.png" alt="onHarness desktop app" width="860">
</p>

## Getting started

**Prerequisite:** Python 3.11+

1. **Install dependencies**

   ```bash
   python -m pip install -r requirements.txt
   ```

2. **Launch the app**

   ```bash
   python src/main.py
   ```

3. **Configure on first run**

   - **Connection:** Open **Settings → Connection** and add a provider
     (OpenCode, DeepSeek, OpenAI, or any OpenAI-compatible endpoint).
   - **Permissions** *(optional)*: Customize shell rules in
     **Settings → Permissions** (or edit `permissions.json`).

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
