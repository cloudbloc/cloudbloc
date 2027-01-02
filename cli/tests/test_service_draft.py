"""Stage and review a simulated upstream release in an ordinary local Git repo."""

import argparse
import contextlib
import importlib.util
import io
import os
import subprocess
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import lockfile
import project
import rendering
from customization import service_draft, source
from targets import CLOUD_RUN


@unittest.skipUnless(importlib.util.find_spec("hcl2"), "requires cli/requirements-customize.txt")
class UpgradeTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.addCleanup(os.chdir, Path.cwd())
        os.chdir(temp.name)
        project.initialize(None)
        project.add(project.Workload("orders", project.DEMO, 80))
        self.source = CLOUD_RUN.override
        self.source.parent.mkdir(parents=True)
        self.git("init", "-q")
        self.upstream = rendering.SERVICE.read_bytes()

    @staticmethod
    def git(*args):
        return subprocess.check_output(["git", *args])

    def previous_release(self, base, local):
        locked = lockfile.candidate(project.settings()[0])
        locked["components"]["appbloc"] = "a" * 64
        locked.update(schema=2, service=source.snapshot(base, "a" * 64))
        lockfile.save(locked)
        self.source.write_bytes(local)
        self.git("add", ".")
        self.git("-c", "user.name=Example", "-c", "user.email=test@example.invalid",
                 "-c", "commit.gpgsign=false", "commit", "-qm", "previous release")

    @staticmethod
    def upgrade(*, stage=False, answer="upgrade"):
        args = argparse.Namespace(action="upgrade", plan=False, stage=stage, json=False)
        with patch("builtins.input", return_value=answer), contextlib.redirect_stdout(io.StringIO()):
            lockfile.run(args)

    def test_stage_clean_merge_then_accept(self):
        base = self.upstream.replace(b"period_seconds    = 5", b"period_seconds    = 4")
        local = base.replace(b"  template {", b'  template {\n    timeout = "45s"')
        self.previous_release(base, local)
        locked = lockfile.LOCK.read_bytes()
        _, report = lockfile.review()
        self.assertEqual(report["service"]["merge_status"], "clean")
        self.assertEqual(report["next_action"], "cloudbloc upgrade --stage")
        self.assertFalse(project.WORK.exists())
        self.assertEqual(self.source.read_bytes(), local)
        with self.assertRaisesRegex(ValueError, "stage"):
            self.upgrade()
        self.upgrade(stage=True, answer="stage")
        self.assertIn(b'    timeout = "45s"', self.source.read_bytes())
        self.assertIn(b"period_seconds    = 5", self.source.read_bytes())
        self.assertEqual(lockfile.LOCK.read_bytes(), locked)
        self.assertFalse(self.git("diff", "--cached"))
        with self.assertRaisesRegex(ValueError, "cancelled"):
            self.upgrade(answer="cancel")
        self.assertEqual(lockfile.LOCK.read_bytes(), locked)
        self.upgrade()
        lockfile.enforce()
        self.assertEqual(lockfile.service().edits, {"timeout": "45s"})
        self.assertFalse(service_draft.RECEIPT.exists())
        self.assertFalse(lockfile.review()[1]["changed"])

    def test_resume_after_upgrading_with_override_disabled(self):
        base = self.upstream.replace(b"period_seconds    = 5", b"period_seconds    = 4")
        local = base.replace(b"  template {", b'  template {\n    timeout = "90s"')
        self.previous_release(base, local)
        with contextlib.redirect_stdout(io.StringIO()):
            lockfile.customize(reset=True)
            self.upgrade()
            self.assertIsNone(lockfile.service().edits)
            lockfile.customize(reset=False)
        self.assertEqual(self.source.read_bytes(), local)
        with self.assertRaisesRegex(ValueError, "Upstream service changed"):
            lockfile.service()
        self.assertEqual(lockfile.review()[1]["next_action"], "cloudbloc upgrade --stage")
        self.git("add", str(lockfile.LOCK))
        self.git("-c", "user.name=Example", "-c", "user.email=test@example.invalid",
                 "-c", "commit.gpgsign=false", "commit", "-qm", "resume customization")
        self.upgrade(stage=True, answer="stage")
        self.upgrade()
        self.assertEqual(lockfile.service().edits, {"timeout": "90s"})
        self.assertIn(b"period_seconds    = 5", self.source.read_bytes())

    def test_local_only_review_and_same_key_race(self):
        self.previous_release(self.upstream, self.upstream)
        lockfile.save({**lockfile.candidate(project.settings()[0]), "schema": 2,
                       "service": lockfile.read()["service"]})
        self.assertFalse(lockfile.review()[1]["changed"])
        self.source.write_bytes(self.upstream.replace(b"  template {", b'  template {\n    timeout = "60s"'))
        self.assertTrue(lockfile.review()[1]["service"]["local_changed"])
        self.upgrade()
        self.assertFalse(lockfile.review()[1]["changed"])
        override = Path("overrides/appbloc.json")
        override.write_text('{"memory_mib":1024}')
        self.source.write_bytes(self.upstream)
        def confirm(prompt):
            override.write_text('{"memory_mib":2048}')
            return "upgrade"

        args = argparse.Namespace(action="upgrade", plan=False, stage=False, json=False)
        with patch("builtins.input", side_effect=confirm), contextlib.redirect_stdout(io.StringIO()):
            with self.assertRaisesRegex(ValueError, "Review changed"):
                lockfile.run(args)

    def test_dirty_and_conflicted_files(self):
        anchor = b"  template {"
        base = self.upstream.replace(anchor, anchor + b'\n    timeout = "30s"')
        local = base.replace(b"30s", b"60s")
        self.previous_release(base, local)
        self.source.write_bytes(local + b"\n")
        with self.assertRaisesRegex(ValueError, "Commit"):
            self.upgrade(stage=True, answer="stage")
        self.source.write_bytes(local)
        self.upgrade(stage=True, answer="stage")
        self.assertIn(b"<<<<<<< project", self.source.read_bytes())
        with self.assertRaisesRegex(ValueError, "conflict"):
            self.upgrade()
        self.source.write_bytes(local.replace(b"INTERNAL_ONLY", b"ALL"))
        with self.assertRaises(ValueError):
            self.upgrade()
        self.source.write_bytes(local)
        with patch("lockfile.fingerprint", return_value="b" * 64):
            with self.assertRaisesRegex(ValueError, "Stale draft"):
                self.upgrade()
        self.upgrade()
        self.assertEqual(lockfile.service().edits, {"timeout": "60s"})
