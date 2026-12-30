import os
import unittest
from unittest.mock import patch
from registry import Registry
from sidecar import create_app


class Demo:
    tools = {"double": ("Double an integer", ["x"])}

    def schema(self, field):
        return {"type": "integer"}

    def run(self, name, args):
        if type(args["x"]) is not int:
            raise ValueError("Expected integer")
        return args["x"] * 2


@patch.dict(os.environ, ADAPTERS='["demo"]')
class Tests(unittest.TestCase):
    def test_custom(self):
        client = create_app(Demo()).test_client()

        def exchange(adapter, body=None):
            self.assertEqual(adapter, "demo")
            if body is None:
                return client.get("/tools").json
            return client.post("/call", json=body).json

        with patch("agentbloc.runtime.registry.exchange", exchange):
            registry = Registry()
            schema = registry.catalog()["double"][1]["inputSchema"]
            self.assertEqual(schema["properties"]["x"]["type"], "integer")
            self.assertEqual(registry.run("double", {"x": 4}), 8)
            for args in [{"x": True}, {}, {"x": 1, "extra": 2}]:
                with self.assertRaises(ValueError):
                    registry.run("double", args)

    def test_invalid(self):
        os.environ["ADAPTERS"] = '["../unsafe"]'
        with self.assertRaises(RuntimeError):
            Registry()
        os.environ["ADAPTERS"] = '["one","two"]'
        with patch("agentbloc.runtime.registry.exchange", return_value=[{"name": "same"}]):
            with self.assertRaises(RuntimeError):
                Registry().catalog()
