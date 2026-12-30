from __future__ import annotations

import tempfile
import unittest
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from threading import Barrier
from unittest.mock import patch

from agentbloc import bind, tool
from approvals import ApprovalQueue, decide
from contract import ToolError
from sidecar import create_app


class Orders:
    def __init__(self):
        self.cancelled = []

    @tool
    def get_order(self, order_id: int):
        """Find an order."""
        return {"id": order_id}

    @tool
    def search(self, filters: dict[str, list[str | None]]):
        """Search by attributes."""
        return filters

    @tool(approval_required=True)
    def cancel_order(self, order_id: int):
        """Cancel an order."""
        self.cancelled.append(order_id)

    def internal(self):
        raise AssertionError


class MethodTests(unittest.TestCase):
    def setUp(self):
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.queue = ApprovalQueue(Path(directory.name) / "queue")
        self.orders = Orders()
        self.adapter = bind(self.orders)
        self.client = create_app(self.orders, queue=self.queue).test_client()

    def call(self, name, **args):
        return self.client.post("/call", json={"name": name, "arguments": args}).json

    def pending(self):
        result = self.call("cancel_order", order_id=7)["result"]
        self.assertEqual(result["status"], "pending_approval")
        self.assertEqual(self.orders.cancelled, [])
        return result["request_id"]

    def test_discovery(self):
        catalog = {item["name"]: item for item in self.client.get("/tools").json}
        self.assertEqual(set(catalog), {"get_order", "cancel_order", "search"})
        self.assertEqual(catalog["get_order"]["description"], "Find an order.")
        self.assertIn("approval", catalog["cancel_order"]["description"])
        self.assertEqual(self.call("get_order", order_id=5), {"result": {"id": 5}})
        self.assertIn("result", self.call("search", filters={"k": ["abc", None]}))
        self.assertIn("error", self.call("search", filters={"k": [False]}))

    def test_caller_cannot_approve(self):
        for fields in [{"order_id": True}, {"order_id": 1, "approved": True}, {}]:
            self.assertIn("error", self.call("cancel_order", **fields))
        self.assertIn("error", self.call("approve", request_id=self.pending()))
        self.assertEqual(self.orders.cancelled, [])

    def test_confirmation_and_rejection(self):
        key = self.pending()
        with self.assertRaises(ToolError):
            decide(self.adapter, self.queue, key, True, lambda _: "yes")
        decide(self.adapter, self.queue, key, False, lambda _: "reject " + key)
        with self.assertRaises(ToolError):
            self.queue.preview(key)
        self.assertEqual(self.orders.cancelled, [])

    def test_expires_during_review(self):
        key = self.pending()
        def confirm(_):
            clock.return_value = 10**12
            return "approve " + key
        with patch("agentbloc.storage.sqlite.time.time", return_value=1) as clock, self.assertRaises(ToolError):
            decide(self.adapter, self.queue, key, True, confirm)
        self.assertEqual(self.orders.cancelled, [])

    def test_concurrent_review(self):
        key = self.pending()
        barrier = Barrier(2, timeout=5)
        def confirm(_):
            barrier.wait()
            return "approve " + key
        def review(_):
            try:
                decide(self.adapter, self.queue, key, True, confirm)
                return True
            except ToolError:
                return False
        with ThreadPoolExecutor(2) as pool:
            self.assertEqual(sum(pool.map(review, range(2))), 1)
        self.assertEqual(self.orders.cancelled, [7])

    def test_failure_is_consumed(self):
        key = self.pending()
        with patch.object(self.adapter, "run", side_effect=RuntimeError("private")):
            with self.assertRaisesRegex(ToolError, "Verify backend"):
                decide(self.adapter, self.queue, key, True, lambda _: "approve " + key)
        with self.assertRaises(ToolError):
            self.queue.preview(key)

    def test_bad_method_fails_at_startup(self):
        class MissingType:
            @tool
            def read(self, key):
                """Fetch a value."""
        with self.assertRaisesRegex(TypeError, "Missing input type"):
            create_app(MissingType())
