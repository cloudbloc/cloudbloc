"""Exercise the demo client without a cluster or real credentials."""

import unittest
from unittest.mock import patch

import smoke


class SmokeTests(unittest.TestCase):
    @patch("smoke.request")
    def test_seed_then_query(self, request):
        request.side_effect = [
            {"status": "available"}, {}, {"taskUid": 7},
            {"status": "succeeded"}, {"hits": smoke.DOCUMENTS[:1]},
        ]
        smoke.check("fixture", write=True)
        self.assertEqual(request.call_args_list[1].kwargs, {"expected": 401})
        self.assertEqual(request.call_args_list[3].args[0], "/tasks/7")

    @patch("smoke.request")
    def test_verify_does_not_seed_missing_records(self, request):
        request.side_effect = [{"status": "available"}, {}, {"hits": []}]
        with self.assertRaisesRegex(RuntimeError, "missing"):
            smoke.check("fixture", write=False)
        self.assertEqual(request.call_count, 3)

    @patch("smoke.HTTPConnection")
    def test_unprotected_index_aborts_before_using_key(self, connect):
        client = connect.return_value
        response = client.getresponse.return_value
        response.status = 200
        response.read.return_value = b'{"status":"available"}'
        with self.assertRaisesRegex(RuntimeError, "401"):
            smoke.check("fixture", write=True)
        self.assertEqual(client.request.call_count, 2)
        for call in client.request.call_args_list:
            self.assertNotIn("Authorization", call.args[-1])

    @patch("smoke.request")
    def test_failed_task_stops_search(self, request):
        request.side_effect = [{"status": "available"}, {}, {"taskUid": 9}, {"status": "failed"}]
        with self.assertRaisesRegex(RuntimeError, "Indexing failed"):
            smoke.check("fixture", write=True)
        self.assertEqual(request.call_count, 4)
