# Kyoudai Browser

[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE)

A browser built for agents, with no Chromium and no screenshots sent to the model. The agent sees DOM, text and metadata only.

- Tabs, omnibox and DuckDuckGo search
- Copied and direct page modes
- Agent cursor with lease/takeover so a human and an agent can share control
- DNS-pinned fetching with egress denial: each hostname is resolved once and pinned, and redirect hops are re-pinned
- Observation extraction: headings, interactive elements, partiality markers

`browser_pilot.py` is the pilot used by the Kyoudai harness (with redaction). `server.py` is the standalone browser server and UI.

## Quickstart

```sh
python3 server.py        # http://127.0.0.1:7613/browser/index.html
python3 -m pytest tests -q
```

Python 3.11+, standard library only. The server and UI have no build step.

## MCP server

`mcp_server.py` exposes the pilot over stdio:

```sh
python3 server.py &                 # browser server on :7613 first
kyoudai-browser-mcp                 # or: python3 -m mcp_server
```

Tools: `browser_search`, `browser_open`, `browser_read`, `browser_fill`, `browser_click`, `browser_lease`. Override the server URL with `--base-url` or `KYOUDAI_BROWSER_URL`.

Keyboard shortcuts: `Ctrl/Cmd+T` or `Alt+T` new tab, `Ctrl/Cmd+W` or `Alt+W` close tab, `Ctrl/Cmd+L` address bar, `Ctrl/Cmd+R` reload, `Ctrl+Tab` and `Ctrl+Shift+Tab` switch tabs, `Alt+1-9` jump to a tab, `Alt+Left/Right` back and forward. Some Ctrl combos are reserved by the browser chrome, so the Alt twins are also bound.

The full run book, MCP client setup, lease rules and security model are in [MANUAL.md](MANUAL.md).

## How this was built

I build with AI coding agents. A model drafts code and commit messages; I review the result, fix what is broken, run the tests, and decide what ships. The public history is squashed because the repo was extracted from Kyoudai after it was working.

## License

MIT. See [LICENSE](LICENSE).
