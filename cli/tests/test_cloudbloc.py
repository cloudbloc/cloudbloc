import json
import os
import subprocess
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import doctor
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

    def test_demo_preview_ignores_project_and_writes_no_state(self):
        project.CONFIG.write_text("invalid")
        cli = project.ROOT / "cli/cloudbloc"
        output = subprocess.check_output([cli, "demo", "--dry-run", "--port", "8090"])
        self.assertEqual(json.loads(output)["services"]["web"]["ports"], ["127.0.0.1:8090:80"])
        self.assertFalse(project.WORK.exists())
        self.assertEqual(project.CONFIG.read_text(), "invalid")

    @patch("local.wait_ready")
    @patch("local.subprocess.run")
    def test_demo_stop_is_isolated(self, run, ready):
        local.run("deploy", self.app, 8081)
        local.run("deploy", self.app, 8080, demo=True)
        local.run("down", self.app, 8080, demo=True)
        regular, demo, stop = [call.args[0] for call in run.call_args_list]
        self.assertNotEqual(regular[3], demo[3])
        self.assertNotEqual(regular[5], demo[5])
        self.assertEqual(stop, demo[:6] + ["down"])
        ready.assert_called_with(8080, "/")

    @patch("doctor.probe", return_value="--wait-timeout")
    def test_old_compose_is_rejected(self, probe):
        with self.assertRaisesRegex(RuntimeError, "Upgrade"):
            doctor.check()
        probe.assert_called_once()

    def test_install_is_repeatable_and_preserves_other_commands(self):
        installer = project.ROOT / "cli/install"
        with patch.dict(os.environ, HOME=str(Path.cwd())):
            target = Path.home() / ".local/bin/cloudbloc"
            for _ in range(2):
                subprocess.check_output([installer])
            self.assertEqual(target.resolve(), project.ROOT / "cli/cloudbloc")
            target.unlink()
            target.write_text("existing")
            result = subprocess.run([installer], capture_output=True)
            self.assertNotEqual(result.returncode, 0)
            self.assertEqual(target.read_text(), "existing")

    def test_offline_plan_is_deterministic_and_creates_no_workspace(self):
        project.initialize(None)
        project.add(self.app)
        command = [project.ROOT / "cli/cloudbloc", "plan", "--offline", "--project", "demo-project"]
        output = subprocess.check_output(command, text=True)
        self.assertEqual(output, subprocess.check_output(command, text=True))
        for field in (self.app.image, "Internal ingress", "Cost unknown", "require Run and IAM"):
            self.assertIn(field, output)
        self.assertFalse(project.WORK.exists())

    def test_reject_unrecognized_deployment_settings(self):
        for data in ({"gcp": None, "volumes": []}, {"gcp": dict(self.cloud, public=True)}):
            project.CONFIG.write_text(json.dumps(data))
            with self.assertRaises(ValueError):
                project.settings()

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
            cloud_run.run("deploy", self.app, self.cloud)
        self.assertEqual([call.args[0][2] for call in run.call_args_list], ["init", "plan"])

    @patch.dict(os.environ, {}, clear=True)
    @patch("builtins.input", return_value="demo-project")
    @patch("subprocess.check_output", return_value=b'{"resource_changes":[]}')
    @patch("subprocess.run")
    def test_apply_uses_reviewed_plan(self, run, show, answer):
        run.return_value.returncode = 2
        cloud_run.run("deploy", self.app, self.cloud)
        apply = run.call_args.args[0]
        self.assertEqual(apply[2], "apply")
        self.assertEqual(apply[-1], show.call_args.args[0][-1])
