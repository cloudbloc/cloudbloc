import json
import os
import subprocess
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import cloud_run
import local
import project


class CloudblocTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.addCleanup(os.chdir, Path.cwd())
        os.chdir(temp.name)
        self.app = project.Workload("demo", project.DEMO, 80)
        self.cloud = project.cloud_settings("demo-project", "us-central1", True)

    def test_promote_same_workload(self):
        cli = project.ROOT / "cli/cloudbloc"
        subprocess.run([cli, "init", "--local"], check=True)
        subprocess.run([cli, "add", "appbloc", "--demo"], check=True)
        service = json.loads(subprocess.check_output([cli, "plan"]))["services"]["web"]
        self.assertEqual(service["ports"], ["127.0.0.1:8080:80"])
        subprocess.run([cli, "render", "--project", "demo-project"], check=True)
        target = project.WORK / "gcp"
        inputs = json.loads((target / "workload.auto.tfvars.json").read_text())
        self.assertEqual(inputs["image"], service["image"])
        self.assertEqual(inputs["container_port"], 80)
        self.assertIn('"./appbloc"', (target / "main.tf").read_text())
        self.assertTrue((target / "appbloc/versions.tf").is_file())

    def test_refuse_overwriting_intent_or_state_identity(self):
        project.initialize(None)
        with self.assertRaises(FileExistsError):
            project.initialize(self.cloud)
        project.add(self.app)
        with self.assertRaises(ValueError):
            project.add(self.app)
        cloud_run.render(self.app, self.cloud)
        with self.assertRaises(ValueError):
            cloud_run.render(self.app, dict(self.cloud, project_id="other-project"))

    def test_reject_unsafe_inputs(self):
        for image in ("nginx:latest", "../bad", "nginx@sha256:a"):
            with self.assertRaises(ValueError):
                project.Workload("demo", image, 80)
        with self.assertRaises(ValueError):
            local.manifest(self.app, 65536)
        with self.assertRaises(ValueError):
            project.Workload("demo", project.DEMO, 0)

    def test_refuse_replacement(self):
        with self.assertRaises(ValueError):
            cloud_run.review({"resource_changes": [
                {"address": "service", "change": {"actions": ["delete", "create"]}}
            ]})

    @patch.dict(os.environ, {}, clear=True)
    @patch("builtins.input", return_value="wrong-project")
    @patch("subprocess.check_output", return_value=b'{"resource_changes":[]}')
    @patch("subprocess.run")
    def test_denied_approval_never_applies(self, run, show, answer):
        run.return_value.returncode = 2
        with self.assertRaisesRegex(ValueError, "Cancelled"):
            cloud_run.run("up", self.app, self.cloud)
        self.assertEqual([call.args[0][2] for call in run.call_args_list], ["init", "plan"])

    @patch.dict(os.environ, {}, clear=True)
    @patch("builtins.input", return_value="demo-project")
    @patch("subprocess.check_output", return_value=b'{"resource_changes":[]}')
    @patch("subprocess.run")
    def test_apply_uses_reviewed_plan(self, run, show, answer):
        run.return_value.returncode = 2
        cloud_run.run("up", self.app, self.cloud)
        apply = run.call_args.args[0]
        self.assertEqual(apply[2], "apply")
        self.assertEqual(apply[-1], show.call_args.args[0][-1])
