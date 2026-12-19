# Kyoudai Browser

[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE)

Our browser surface, built for agents — no Chromium, no screenshots-to-the-model. Perception is DOM/text/metadata only.

- Tabs, omnibox, and DuckDuckGo-only search
- Copied + direct page modes, agent cursor, lease/takeover for human↔agent control
- **DNS-pinned fetching with egress denial** — hostnames resolve once and are pinned, defeating DNS-rebinding/redirect escapes (redirect hops are re-pinned too)
- Observation extraction: headings, interactive elements, partiality markers

`browser_pilot.py` is the agent-side pilot used by the Kyoudai harness (redaction included); `server.py` is the standalone browser server and UI.

## Quickstart

```sh
python3 server.py        # http://127.0.0.1:7613/browser/index.html
python3 -m pytest tests -q
```

Pure Python stdlib (≥3.11) for the pilot; the server/UI need no build step.

## MCP server (for AI agents)

`mcp_server.py` exposes the pilot to any MCP-capable agent (Claude Code, Codex, OpenCode, …) over stdio:

```sh
python3 server.py &                 # browser server on :7613 first
kyoudai-browser-mcp                 # or: python3 -m mcp_server
```

Tools: `browser_search`, `browser_open` (by ref or URL), `browser_read`, `browser_fill`, `browser_click`, `browser_lease` (acquire/release/takeover/status — hand the browser between agent and human safely). Override the server URL with `--base-url` or `KYOUDAI_BROWSER_URL`.

Keyboard (daily-driver): `Ctrl/Cmd+T` or `Alt+T` new tab · `Ctrl/Cmd+W` or `Alt+W` close tab · `Ctrl/Cmd+L` address bar · `Ctrl/Cmd+R` reload · `Ctrl+Tab`/`Ctrl+Shift+Tab` switch tabs · `Alt+1–9` jump to tab · `Alt+←/→` back/forward. (Browsers reserve some Ctrl combos at chrome level — the Alt twins always reach the page.)

Full usage — server run book, shortcuts, MCP client setup (Claude Code/Codex/OpenCode), lease etiquette, security model: **[MANUAL.md](MANUAL.md)**.

## License

MIT — see [LICENSE](LICENSE).
