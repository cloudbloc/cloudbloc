"""Exercise the Cloud Run service from the same commands a project uses."""

import importlib.util
import json
import os
import subprocess
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import cloud_run
import lockfile
import project
import rendering
from targets import CLOUD_RUN

CLI = project.ROOT / "cli/cloudbloc"


@unittest.skipUnless(importlib.util.find_spec("hcl2"), "requires cli/requirements-customize.txt")
class CustomizationTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.addCleanup(os.chdir, Path.cwd())
        os.chdir(temp.name)
        self.app = project.Workload("orders", project.DEMO, 80)
        self.cloud = project.cloud_settings("example-project", "us-central1", False)
        project.initialize(None)
        project.add(self.app)
        self.file = CLOUD_RUN.override
        self.command = ("customize", "appbloc", "--target", "cloud-run")

    def call(self, *args, fails=False):
        result = subprocess.run([CLI, *args], input="", capture_output=True, text=True)
        self.assertEqual(result.returncode != 0, fails, result.stderr)
        return result.stderr if fails else result.stdout

    def test_customize_render_twice_and_reset(self):
        local = self.call("plan")
        self.call("lock")
        self.assertEqual(lockfile.read()["schema"], 1)
        self.call(*self.command)
        self.assertEqual(self.file.read_bytes(), rendering.SERVICE.read_bytes())
        self.assertEqual(lockfile.read()["schema"], 2)
        modified = self.file.read_text().replace("  template {", '  template {\n    timeout = "60s"')
        self.file.write_text(modified)
        self.call(*self.command, fails=True)
        selected = json.loads(self.call("inspect", "appbloc", "--json"))["service"]
        self.assertEqual(selected["settings"]["timeout"], "60s")
        args = ("--project", "example-project")
        preview = self.call("plan", "--offline", "--json", *args)
        self.assertEqual(json.loads(preview)["service"], selected)
        self.assertEqual(self.call("plan"), local)
        self.assertFalse(project.WORK.exists())
        rendered = project.WORK / "gcp/appbloc/service.tf"
        for _ in range(2):
            self.call("render", *args)
            self.assertEqual(rendered.read_text(), modified)
        self.call(*self.command, "--reset")
        self.call("render", *args)
        self.assertEqual(rendered.read_bytes(), rendering.SERVICE.read_bytes())
        self.assertEqual(self.file.read_text(), modified)

    def test_refuse_links_and_missing_sources(self):
        Path("overrides").symlink_to(Path.cwd())
        self.call(*self.command, fails=True)
        Path("overrides").unlink()
        self.call(*self.command)
        self.file.unlink()
        args = ("render", "--project", "example-project")
        self.call(*args, fails=True)
        self.file.symlink_to(rendering.SERVICE)
        self.call(*args, fails=True)
        self.file.unlink()
        self.file.write_text(rendering.SERVICE.read_text().replace("INTERNAL_ONLY", "ALL"))
        self.call(*args, fails=True)
        self.assertFalse(project.WORK.exists())

    def test_noop_also_requires_a_valid_custom_plan(self):
        self.call(*self.command)

        def terraform(args, **kwargs):
            if args[2] == "plan":
                Path(args[-1].split("=", 1)[1]).touch()
            return subprocess.CompletedProcess(args, 0)

        with patch("subprocess.run", side_effect=terraform), patch(
            "subprocess.check_output", return_value=b'{"resource_changes":[]}'
        ), self.assertRaises(ValueError):
            cloud_run.run("deploy", self.app, self.cloud)

    def test_edits_during_review_stop_apply(self):
        self.call(*self.command)
        plan = None

        def terraform(args, **kwargs):
            nonlocal plan
            if args[2] == "plan":
                plan = Path(args[-1].split("=", 1)[1])
                plan.write_bytes(b"reviewed")
                return subprocess.CompletedProcess(args, 2)
            self.assertEqual(args[2], "init")
            return subprocess.CompletedProcess(args, 0)

        def confirm(prompt):
            plan.write_bytes(b"changed")
            return self.cloud["project_id"]

        with patch("subprocess.run", side_effect=terraform), patch("customization.service_plan.review"), patch(
            "subprocess.check_output", return_value=b'{"resource_changes":[]}'
        ), patch("builtins.input", side_effect=confirm), self.assertRaisesRegex(ValueError, "Review changed"):
            cloud_run.run("deploy", self.app, self.cloud)
