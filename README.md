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

## License

MIT — see [LICENSE](LICENSE).
