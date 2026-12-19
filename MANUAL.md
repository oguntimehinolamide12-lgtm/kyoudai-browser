# Kyoudai Browser — Instruction Manual

Kyoudai Browser is an agent-first browser surface: no Chromium, no screenshots-to-the-model. Agents perceive pages as **DOM/text/metadata with refs**; humans get a fast, lightweight daily-driver UI. It runs three ways:

1. **Standalone server + UI** — `python3 server.py` (tabs, bookmarks, history, reader, find)
2. **MCP server** — `kyoudai-browser-mcp` for any MCP-capable agent
3. **Photon app** — `apps/kybrowser` in the [Photon](https://github.com/oguntimehinolamide12-lgtm/photon) repo, driven by the daemon's `photon.browser.*` host API

## Run the server

```sh
git clone https://github.com/oguntimehinolamide12-lgtm/kyoudai-browser.git
cd kyoudai-browser
python3 server.py        # http://127.0.0.1:7613/browser/index.html
```

Loopback only (`127.0.0.1:7613`) — by design; do not bind it elsewhere. The `/api/*` routes are gated by the server's API gate; the UI is the intended client.

## Daily-driver UI

Tabs (persisted across reloads via session storage), per-tab back/forward history, bookmarks (star button), recent list on the home view, reader view, in-page find, and an omnibox that decides URL-vs-search for you.

| Shortcut | Action |
| --- | --- |
| `Ctrl/Cmd+T` or `Alt+T` | New tab |
| `Ctrl/Cmd+W` or `Alt+W` | Close active tab |
| `Ctrl/Cmd+L` | Focus address bar |
| `Ctrl/Cmd+R` | Reload |
| `Ctrl+Tab` / `Ctrl+Shift+Tab` | Cycle tabs |
| `Alt+1…9` | Jump to tab |
| `Alt+←` / `Alt+→` | Back / forward |

(Browsers reserve some Ctrl combos at chrome level — the Alt twins always reach the page. Search engine is DuckDuckGo-only by locked invariant.)

## MCP server (any AI agent)

Start the browser server first, then point your client at the MCP server:

```sh
kyoudai-browser-mcp      # or: python3 -m mcp_server
# env: KYOUDAI_BROWSER_URL=http://127.0.0.1:7613 (default)
```

### Claude Code

```json
{
  "mcpServers": {
    "kyoudai-browser": {
      "command": "kyoudai-browser-mcp"
    }
  }
}
```

### Codex

```toml
[mcp_servers.kyoudai_browser]
command = "kyoudai-browser-mcp"
```

### OpenCode

```json
{
  "mcp": {
    "kyoudai-browser": {
      "type": "local",
      "command": ["kyoudai-browser-mcp"],
      "enabled": true
    }
  }
}
```

### Tools reference

| Tool | Arguments | Notes |
| --- | --- | --- |
| `browser_search` | `query` (required), `engine`, `timeout_s` | Returns results **with refs** — open them with `browser_open` |
| `browser_open` | `ref` (from search/read) **or** `url` | Returns the opened page observation |
| `browser_read` | `url` (required), `timeout_s` | Cleaned text + observation (headings, interactive elements with refs, partiality) |
| `browser_fill` | `ref`, `value` | Fills a form field by ref |
| `browser_click` | `ref` | Link refs navigate; button refs activate |
| `browser_lease` | `action`: `acquire`/`release`/`takeover`/`status`, `owner`, `ttl_ms`, `force` | Who drives the browser right now |

Errors come back as structured envelopes (`SCHEMA_ERROR`, `REF_NOT_FOUND`, `FETCH_ERROR`, `LEASE_HELD`, …) — stale refs are normal: re-read the page to mint fresh ones.

### Lease etiquette

The browser is a shared surface between human and agent. Agents should `acquire` before driving when a human may be using it, `release` when done, and expect `LEASE_HELD` (with takeover guidance) when someone else holds it. `takeover` is a deliberate human-side action — agents shouldn't grab it unprompted.

## Photon app (KyBrowser)

```sh
photon serve    # from the photon root
# open http://127.0.0.1:7420/apps/kybrowser/
```

The AlloyScript backend (`main.as`) wraps the daemon host API:

| Action | Host call | Returns |
| --- | --- | --- |
| `search` | `photon.browser.search` | result records (title/url/snippet/source) |
| `open` | `photon.browser.read` + `photon.browser.links` | reader text + clickable links |
| `render` | `photon.browser.render` | rendered title/text/links (JS executed) |
| `shot` | `photon.browser.screenshot` | base64 PNG (human viewing mode) |

Tabs/bookmarks/history persist in browser `localStorage`
(`kybrowser.session.v1`); screenshots are view-only and never persisted.

## Perception & security model

- **DOM/text/metadata only to agents** — no screenshots to the model, ever (locked invariant). The Screenshot mode/button is for the human at the keyboard.
- **DNS-pinned fetching with egress denial** — hostnames are resolved once and pinned, redirect hops re-pinned, defeating DNS-rebinding escapes; private/loopback targets are refused by the fetcher.
- **Loopback server** — the standalone server binds `127.0.0.1` only; keep it that way.
- Refs are per-observation and go stale — treat `REF_NOT_FOUND` as “re-read and retry”, not as a crash.

## Troubleshooting

| Symptom | Fix |
| --- | --- |
| MCP tools error `FETCH_ERROR` / connection refused | Browser server isn't running — start `python3 server.py` (or set `KYOUDAI_BROWSER_URL`) |
| `LEASE_HELD` | A human (or another agent) holds the browser — check `browser_lease status`, coordinate or take over deliberately |
| Stale ref errors | Re-run `browser_read`/`browser_search` to mint fresh refs |
| Port 7613 in use | Another Kyoudai Browser server is already running — that's fine, use it |
| Photon KyBrowser: load works but search fails | The daemon resolves search engines server-side; check the daemon log / status line error text |
| A site renders blank in the Photon app | Try Rendered mode, then Screenshot mode — reader mode is text-only by design |
