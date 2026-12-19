"""MCP server: stub-pilot dispatch + stdio subprocess initialize/list."""
import json
import subprocess
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from mcp_server import TOOLS, handle_request  # noqa: E402


class FakePilot:
    def __init__(self):
        self.calls = []

    def dispatch(self, tool, args):
        self.calls.append(("dispatch", tool, args))
        return {"ok": True, "tool": tool, "echo": args}

    def read(self, url, timeout=None):
        self.calls.append(("read", url))
        return {"url": url, "title": "Example", "text": "hello"}

    def acquire_lease(self, owner="kyoudai", ttl_ms=120_000, force=False):
        self.calls.append(("acquire_lease", owner, ttl_ms, force))
        return {"acquired": True, "owner": owner}

    def release_lease(self, owner="kyoudai"):
        self.calls.append(("release_lease", owner))
        return {"released": owner}

    def takeover(self, owner="user"):
        self.calls.append(("takeover", owner))
        return {"owner": owner}

    def lease(self):
        return {"owner": "kyoudai"}


class TestHandleRequest(unittest.TestCase):
    def setUp(self):
        self.pilot = FakePilot()

    def _call(self, name, args):
        return handle_request(
            {"jsonrpc": "2.0", "id": 7, "method": "tools/call",
             "params": {"name": name, "arguments": args}},
            self.pilot,
        )

    def test_initialize(self):
        resp = handle_request(
            {"jsonrpc": "2.0", "id": 1, "method": "initialize",
             "params": {"protocolVersion": "2024-11-05"}},
            self.pilot,
        )
        self.assertEqual(resp["result"]["serverInfo"]["name"], "kyoudai-browser")

    def test_tools_list(self):
        resp = handle_request(
            {"jsonrpc": "2.0", "id": 1, "method": "tools/list"}, self.pilot)
        names = [t["name"] for t in resp["result"]["tools"]]
        self.assertEqual(names, [t["name"] for t in TOOLS])
        self.assertEqual(len(names), 6)

    def test_search_dispatches(self):
        resp = self._call("browser_search", {"query": "kyoudai"})
        self.assertFalse(resp["result"]["isError"])
        self.assertEqual(
            self.pilot.calls,
            [("dispatch", "browser_search", {"query": "kyoudai", "timeout_s": None})],
        )

    def test_open_by_ref_and_by_url(self):
        self._call("browser_open", {"ref": "r1"})
        self.assertEqual(self.pilot.calls[-1], ("dispatch", "browser_open", {"ref": "r1"}))
        self._call("browser_open", {"url": "https://example.com"})
        self.assertEqual(self.pilot.calls[-1], ("read", "https://example.com"))

    def test_fill_click_read_dispatch(self):
        self._call("browser_fill", {"ref": "r9", "value": "x"})
        self.assertEqual(self.pilot.calls[-1][1], "browser_fill")
        self._call("browser_click", {"ref": "r9"})
        self.assertEqual(self.pilot.calls[-1][1], "browser_click")
        self._call("browser_read", {"url": "https://example.com"})
        self.assertEqual(self.pilot.calls[-1][1], "browser_read")

    def test_lease_actions(self):
        self._call("browser_lease", {"action": "acquire", "owner": "me"})
        self.assertEqual(self.pilot.calls[-1][:2], ("acquire_lease", "me"))
        resp = self._call("browser_lease", {"action": "status"})
        self.assertFalse(resp["result"]["isError"])
        self.assertIn("kyoudai", resp["result"]["content"][0]["text"])

    def test_errors_are_results(self):
        resp = self._call("browser_open", {})
        self.assertTrue(resp["result"]["isError"])
        bad = handle_request(
            {"jsonrpc": "2.0", "id": 3, "method": "nope"}, self.pilot)
        self.assertEqual(bad["error"]["code"], -32601)


class TestStdioSubprocess(unittest.TestCase):
    def test_initialize_and_list_over_stdio(self):
        lines = [
            {"jsonrpc": "2.0", "id": 1, "method": "initialize",
             "params": {"protocolVersion": "2024-11-05"}},
            {"jsonrpc": "2.0", "method": "notifications/initialized"},
            {"jsonrpc": "2.0", "id": 2, "method": "tools/list"},
            {"jsonrpc": "2.0", "id": 3, "method": "ping"},
        ]
        payload = "\n".join(json.dumps(x) for x in lines) + "\n"
        proc = subprocess.run(
            [sys.executable, "-m", "mcp_server"],
            input=payload, capture_output=True, text=True, timeout=30,
            cwd=str(Path(__file__).resolve().parent.parent),
        )
        self.assertEqual(proc.returncode, 0, proc.stderr)
        by_id = {r["id"]: r for r in
                 (json.loads(x) for x in proc.stdout.splitlines() if x.strip())}
        self.assertEqual(by_id[1]["result"]["serverInfo"]["name"], "kyoudai-browser")
        self.assertEqual(len(by_id[2]["result"]["tools"]), 6)
        self.assertEqual(by_id[3]["result"], {})


if __name__ == "__main__":
    unittest.main()
