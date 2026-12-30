import unittest

from sidecar import create_app
from toolkit import Toolkit


class ToolkitTests(unittest.TestCase):
    def test_discovery_and_validated_dispatch(self):
        adapter = Toolkit()
        calls = []

        @adapter.tool("lookup", value={"type": "integer"})
        def lookup(value):
            """Read a record."""
            calls.append(value)
            return value

        client = create_app(adapter).test_client()
        tool, = client.get("/tools").json
        self.assertEqual(tool["description"], "Read a record.")
        self.assertEqual(tool["inputSchema"]["properties"]["value"], {"type": "integer"})
        for value in [True, 4]:
            result = client.post("/call", json={"name": "lookup", "arguments": {"value": value}})
            self.assertIn("error" if value is True else "result", result.json)
        self.assertEqual(calls, [4])
        self.assertEqual(lookup(5), 5)

    def test_registration_errors(self):
        adapter = Toolkit()

        def read(key):
            """Look up one key."""

        for name in ["bad/name", "missing"]:
            with self.assertRaises(ValueError):
                adapter.tool(name)(read)
        adapter.tool("read", key={"type": "string"})(read)
        with self.assertRaises(ValueError):
            adapter.tool("read", key={"type": "string"})(read)
