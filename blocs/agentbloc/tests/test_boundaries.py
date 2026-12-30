import unittest
from unittest.mock import Mock

from agentbloc import ToolError, tool
from agentbloc.core.interfaces import ApprovalStore
from agentbloc.runtime.sidecar import create_app
from contract import ToolError as LegacyError
from sidecar import create_app as legacy_app


class BoundaryTests(unittest.TestCase):
    def test_legacy_imports_share_types(self):
        self.assertIs(LegacyError, ToolError)
        self.assertIs(legacy_app, create_app)

    def test_store_can_be_injected_without_sqlite(self):
        class Inventory:
            @tool(approval_required=True)
            def archive(self, sku: str):
                """Archive a product."""
                raise AssertionError("Must wait for approval")

        store = Mock(spec=ApprovalStore)
        store.submit.return_value = "example"
        client = create_app(Inventory(), queue=store).test_client()
        request = {"name": "archive", "arguments": {"sku": "demo"}}
        response = client.post("/call", json=request)
        self.assertEqual(response.json["result"], {
            "status": "pending_approval", "request_id": "example",
        })
        store.submit.assert_called_once_with("archive", {"sku": "demo"})
        store.consume.assert_not_called()
