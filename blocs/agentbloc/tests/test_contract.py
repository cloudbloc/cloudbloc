import unittest
from unittest.mock import Mock

from jsonschema.exceptions import SchemaError

from contract import ToolError
from sidecar import create_app


class Example:
    tools = {"count": ("Count", ["value"]), "label": ("Label", ["value"])}

    def field_schema(self, name, field):
        if name == "count":
            return {"type": "integer", "minimum": 1}
        return {"type": "string", "pattern": "^[a-z]+$"}


class ContractTests(unittest.TestCase):
    def setUp(self):
        self.adapter = Example()
        self.adapter.run = Mock(return_value="ok")
        self.client = create_app(self.adapter).test_client()

    def call(self, name, args):
        return self.client.post("/call", json={"name": name, "arguments": args}).json

    def test_same_field_distinct_contracts(self):
        tools = self.client.get("/tools").json
        fields = {t["name"]: t["inputSchema"]["properties"]["value"] for t in tools}
        self.assertEqual(fields["count"]["minimum"], 1)
        self.assertEqual(fields["label"]["pattern"], "^[a-z]+$")
        self.assertEqual(self.call("count", {"value": 1}), {"result": "ok"})
        self.assertEqual(self.call("label", {"value": "a"}), {"result": "ok"})

    def test_rejection_before_dispatch(self):
        for args in [None, [], {}, {"value": 1, "extra": 2},
                     {"value": True}, {"value": 0}, {"value": "a"}]:
            self.assertIn("error", self.call("count", args))
        self.assertIn("error", self.call("label", {"value": "123"}))
        self.assertIn("error", self.call("unknown", {}))
        self.assertIn("error", self.client.post("/call", json=[]).json)
        self.adapter.run.assert_not_called()

    def test_only_deliberate_errors_are_public(self):
        for error in [ValueError, RuntimeError]:
            self.adapter.run.side_effect = error("backend detail")
            self.assertNotIn("backend detail", self.call("count", {"value": 1})["error"])
        self.adapter.run.side_effect = ToolError("Refresh first")
        self.assertEqual(self.call("count", {"value": 1}), {"error": "Refresh first"})

    def test_invalid_declaration_fails_at_startup(self):
        self.adapter.field_schema = lambda name, field: {"type": "invalid"}
        with self.assertRaises(SchemaError):
            create_app(self.adapter)
