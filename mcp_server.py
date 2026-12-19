"""Kyoudai Browser MCP server — stdio JSON-RPC (MCP 2024-11-05), stdlib only.

Lets any MCP-capable agent drive Kyoudai Browser through the same
BrowserProxyPilot the harness kernel uses: search, open, read, fill,
click, plus lease management (acquire/release/takeover) so agents and
the human can hand the browser back and forth safely.

Run:  kyoudai-browser-mcp [--base-url URL]
Env:  KYOUDAI_BROWSER_URL — browser server base (default
      http://127.0.0.1:7613; start it with `python3 server.py`)
"""

from __future__ import annotations

import argparse
import json
import os
import sys

try:
    from browser_pilot import BrowserProxyPilot
except ImportError:  # package-style fallback
    from .browser_pilot import BrowserProxyPilot  # type: ignore[no-redef]

SERVER_NAME = "kyoudai-browser"
SERVER_VERSION = "0.1.0"
SUPPORTED_PROTOCOL = "2024-11-05"
DEFAULT_BASE_URL = "http://127.0.0.1:7613"

TOOLS = [
    {
        "name": "browser_search",
        "description": "Search the web (DuckDuckGo by default). Returns result refs you can open with browser_open.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "query": {"type": "string"},
                "engine": {"type": "string", "default": "duckduckgo"},
                "timeout_s": {"type": "number"},
            },
            "required": ["query"],
        },
    },
    {
        "name": "browser_open",
        "description": "Open a search result by ref, or a URL directly. Returns the opened page with a fresh observation.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "ref": {"type": "string", "description": "Ref from a search/read observation."},
                "url": {"type": "string", "description": "URL to open when no ref is given."},
            },
        },
    },
    {
        "name": "browser_read",
        "description": "Fetch a URL and return its cleaned text plus observation (headings, interactive elements with refs, partiality).",
        "inputSchema": {
            "type": "object",
            "properties": {
                "url": {"type": "string"},
                "timeout_s": {"type": "number"},
            },
            "required": ["url"],
        },
    },
    {
        "name": "browser_fill",
        "description": "Fill a form field identified by its ref from the page observation.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "ref": {"type": "string"},
                "value": {"type": "string"},
            },
            "required": ["ref", "value"],
        },
    },
    {
        "name": "browser_click",
        "description": "Click an element by ref (link refs navigate; button refs activate).",
        "inputSchema": {
            "type": "object",
            "properties": {"ref": {"type": "string"}},
            "required": ["ref"],
        },
    },
    {
        "name": "browser_lease",
        "description": "Control who drives the browser: action acquire|release|takeover|status, with optional owner and ttl_ms for acquire.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "action": {"type": "string", "enum": ["acquire", "release", "takeover", "status"]},
                "owner": {"type": "string", "default": "mcp-agent"},
                "ttl_ms": {"type": "integer", "default": 120000},
                "force": {"type": "boolean", "default": False},
            },
            "required": ["action"],
        },
    },
]


def _result(rid, result):
    return {"jsonrpc": "2.0", "id": rid, "result": result}


def _error(rid, code, message):
    return {"jsonrpc": "2.0", "id": rid, "error": {"code": code, "message": message}}


def call_tool(pilot, name, args):
    """Dispatch one tools/call to the pilot. Raises on bad input."""
    args = args or {}
    if name == "browser_search":
        return pilot.dispatch("browser_search", {
            "query": args.get("query", ""),
            "timeout_s": args.get("timeout_s"),
        })
    if name == "browser_open":
        ref = args.get("ref")
        if isinstance(ref, str) and ref:
            return pilot.dispatch("browser_open", {"ref": ref})
        url = args.get("url")
        if not isinstance(url, str) or not url:
            raise ValueError("browser_open requires a ref or a url")
        return pilot.read(url)
    if name == "browser_read":
        return pilot.dispatch("browser_read", {
            "url": args.get("url", ""),
            "timeout_s": args.get("timeout_s"),
        })
    if name == "browser_fill":
        return pilot.dispatch("browser_fill", {
            "ref": args.get("ref", ""),
            "value": args.get("value", ""),
        })
    if name == "browser_click":
        return pilot.dispatch("browser_click", {"ref": args.get("ref", "")})
    if name == "browser_lease":
        action = args.get("action", "status")
        owner = args.get("owner", "mcp-agent")
        if action == "acquire":
            return pilot.acquire_lease(
                owner, ttl_ms=args.get("ttl_ms", 120000),
                force=bool(args.get("force", False)))
        if action == "release":
            return pilot.release_lease(owner)
        if action == "takeover":
            return pilot.takeover(owner)
        if action == "status":
            return pilot.lease()
        raise ValueError(f"unknown lease action: {action}")
    raise ValueError(f"unknown tool: {name}")


def handle_request(req, pilot):
    """One JSON-RPC request -> response dict, or None for notifications."""
    if not isinstance(req, dict) or "id" not in req:
        return None
    rid = req.get("id")
    method = req.get("method")
    params = req.get("params") or {}

    if method == "initialize":
        requested = params.get("protocolVersion")
        version = requested if requested == SUPPORTED_PROTOCOL else SUPPORTED_PROTOCOL
        return _result(rid, {
            "protocolVersion": version,
            "capabilities": {"tools": {}},
            "serverInfo": {"name": SERVER_NAME, "version": SERVER_VERSION},
        })
    if method == "ping":
        return _result(rid, {})
    if method == "tools/list":
        return _result(rid, {"tools": TOOLS})
    if method == "tools/call":
        name = params.get("name", "")
        try:
            result = call_tool(pilot, name, params.get("arguments") or {})
            text = json.dumps(result, default=str)
            return _result(rid, {
                "content": [{"type": "text", "text": text}],
                "isError": False,
            })
        except Exception as exc:
            return _result(rid, {
                "content": [{"type": "text", "text": str(exc)}],
                "isError": True,
            })
    return _error(rid, -32601, f"method not found: {method}")


def main(argv=None):
    parser = argparse.ArgumentParser(description="Kyoudai Browser MCP server (stdio)")
    parser.add_argument(
        "--base-url",
        default=os.environ.get("KYOUDAI_BROWSER_URL", DEFAULT_BASE_URL),
        help="Kyoudai Browser server base URL (default: $KYOUDAI_BROWSER_URL or "
             + DEFAULT_BASE_URL + ")",
    )
    args = parser.parse_args(argv)
    pilot = BrowserProxyPilot(base_url=args.base_url)
    for line in sys.stdin:
        line = line.strip()
        if not line:
            continue
        try:
            req = json.loads(line)
        except Exception:
            sys.stdout.write(json.dumps(
                _error(None, -32700, "parse error")) + "\n")
            sys.stdout.flush()
            continue
        resp = handle_request(req, pilot)
        if resp is not None:
            sys.stdout.write(json.dumps(resp, default=str) + "\n")
            sys.stdout.flush()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
