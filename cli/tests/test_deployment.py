"""Release compatibility and failure handling without a Docker daemon."""

import json
import tempfile
import unittest
from dataclasses import asdict
from pathlib import Path
from unittest.mock import call, patch

import deployment
from project import SourceApp


class ReleaseTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.work = Path(tmp.name)
        self.file = self.work / "compose.json"
        self.record = self.work / "source-release.json"
        self.app = SourceApp("example", 8080, "/health", "Dockerfile")
        self.old = deployment.Release(self.app, "cloudbloc-local:" + "a" * 64, 8080)
        self.new = deployment.Release(self.app, "cloudbloc-local:" + "b" * 64, 8081)
        self.record.write_text(json.dumps(asdict(self.old)))

    @patch("deployment.build_image")
    @patch("doctor.check_local_socket")
    def test_bad_records_stop_before_docker(self, check, build):
        invalid = ["{", "null", "[]", "{}"]
        for change in ({"port": True}, {"port": 80}, {"port": 65536}, {"image": "latest"},
                       {"app": None}, {"app": dict(asdict(self.app), health_path="bad")}):
            invalid.append(json.dumps(asdict(self.old) | change))
        with patch("deployment.workspace", return_value=self.work):
            for raw in invalid:
                with self.subTest(raw=raw):
                    self.record.write_text(raw)
                    with self.assertRaisesRegex(ValueError, "Invalid saved release"):
                        deployment.run("deploy", self.app, 8081)
                    self.assertEqual(self.record.read_text(), raw)
        check.assert_not_called()
        build.assert_not_called()

    @patch("deployment.start")
    def test_staging_failure_never_starts(self, start):
        with patch.object(Path, "write_text", side_effect=OSError("disk full")):
            with self.assertRaisesRegex(OSError, "disk full"):
                deployment.deploy(self.file, self.record, self.new, self.old)
        start.assert_not_called()
        self.assertEqual(list(self.work.iterdir()), [self.record])
        self.assertEqual(deployment.read_release(self.record), self.old)

    @patch("deployment.start")
    def test_publish_failure_restores_previous_release(self, start):
        with patch.object(Path, "replace", side_effect=OSError("read only")):
            with self.assertRaisesRegex(RuntimeError, "read only.*Restored"):
                deployment.deploy(self.file, self.record, self.new, self.old)
        self.assertEqual(start.call_args_list, [call(self.file, self.new), call(self.file, self.old)])
        self.assertEqual(deployment.read_release(self.record), self.old)
        self.assertEqual(list(self.work.iterdir()), [self.record])

    @patch("deployment.start", side_effect=RuntimeError("unhealthy"))
    def test_first_failure_leaves_no_record(self, start):
        self.record.unlink()
        with self.assertRaisesRegex(RuntimeError, "cloudbloc down"):
            deployment.deploy(self.file, self.record, self.new, None)
        start.assert_called_once()
        self.assertEqual(list(self.work.iterdir()), [])

    @patch("deployment.start", side_effect=[RuntimeError("unhealthy"), OSError("image missing")])
    def test_reports_both_failures(self, start):
        with self.assertRaisesRegex(RuntimeError, "unhealthy.*Rollback also failed.*image missing"):
            deployment.deploy(self.file, self.record, self.new, self.old)
        self.assertEqual(deployment.read_release(self.record), self.old)
