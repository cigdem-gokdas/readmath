import json, subprocess, sys, unittest
from pathlib import Path
SERVER = Path(__file__).resolve().parent.parent / "skills/readmath/scripts/mcp_server.py"


class Mcp(unittest.TestCase):
    def test_session(self):
        ask = [{"id": 1, "method": "initialize", "params": {"protocolVersion": "2025-06-18"}}, {"method": "notifications/initialized"}, {"id": 2, "method": "tools/list"},
               {"id": 3, "method": "tools/call", "params": {"name": "guide", "arguments": {"topic": "start"}}}, {"id": 4, "method": "tools/call", "params": {"name": "nope"}}, {"id": 5, "method": "nope"}]
        out = subprocess.run([sys.executable, SERVER], input="\n".join(json.dumps({"jsonrpc": "2.0", **a}) for a in ask), capture_output=True, text=True, timeout=30).stdout
        r = {m["id"]: m for m in map(json.loads, out.splitlines())}
        self.assertEqual(sorted(r), [1, 2, 3, 4, 5])
        self.assertIn("guide", [t["name"] for t in r[2]["result"]["tools"]])
        self.assertIn("readmath", r[3]["result"]["content"][0]["text"])
        self.assertTrue(r[4]["result"]["isError"]); self.assertEqual(r[5]["error"]["code"], -32601)
