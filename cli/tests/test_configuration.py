import json
import os
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path

import configuration
import deployment
import project
from pricing import Usage

CLI = project.ROOT / "cli/cloudbloc"


class ConfigurationTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.addCleanup(os.chdir, Path.cwd())
        os.chdir(temp.name)
        project.initialize(None)
        project.add(project.Workload("notes", project.DEMO, 8080))
        self.base = project.CONFIG.read_bytes()
        self.override = configuration.OVERRIDE
        self.override.parent.mkdir()

    def test_inspection_and_plan_share_values_without_writing_state(self):
        self.override.write_text('{"memory_mib":1024,"container_port":9000,"health_path":"/ready"}')
        info = json.loads(subprocess.check_output([CLI, "inspect", "appbloc", "--json"]))
        self.assertEqual(info["sources"]["app_name"], "cloudbloc.json")
        self.assertEqual(info["sources"]["memory_mib"], str(self.override))
        self.assertEqual(info["appbloc"]["memory_mib"], 1024)
        plan = json.loads(subprocess.check_output([CLI, "plan"]))["services"]["web"]
        self.assertEqual(plan["mem_limit"], "1024m")
        self.assertEqual(plan["ports"], ["127.0.0.1:8080:9000"])
        preview = subprocess.check_output([CLI, "plan", "--offline", "--project", "example-project"], text=True)
        self.assertIn("1024 MiB", preview)
        self.assertIn("9000 at /ready", preview)
        self.assertFalse(project.WORK.exists())
        self.assertEqual(project.CONFIG.read_bytes(), self.base)

    def test_inherits_new_default_while_preserving_custom_values(self):
        self.override.write_text('{"health_path":"/custom"}')
        self.assertNotIn("memory_mib", json.loads(self.base)["appbloc"])
        # Simulate installing a later CLI with a different default in an isolated copy.
        upgraded = shutil.copytree(CLI.parent, Path("new-cli"), ignore=shutil.ignore_patterns("__pycache__"))
        # Inspection also identifies the Cloud Run template in the installed checkout.
        template = Path("blocs/appbloc/terraform/cloud-run/service.tf")
        template.parent.mkdir(parents=True)
        shutil.copyfile(project.ROOT / template, template)
        model = upgraded / "project.py"
        model.write_text(model.read_text().replace("DEFAULT_MEMORY_MIB = 512", "DEFAULT_MEMORY_MIB = 1024"))
        for cli, expected in ((CLI, 512), (upgraded / "cloudbloc", 1024)):
            info = json.loads(subprocess.check_output([cli, "inspect", "appbloc", "--json"]))
            self.assertEqual(info["appbloc"]["health_path"], "/custom")
            self.assertEqual(info["appbloc"]["memory_mib"], expected)
            self.assertEqual(info["sources"]["memory_mib"], "default")
        self.assertEqual(project.CONFIG.read_bytes(), self.base)
        self.assertEqual(self.override.read_text(), '{"health_path":"/custom"}')

    def test_render_updates_only_resolved_inputs(self):
        command = [CLI, "render", "--project", "example-project"]
        inputs = project.WORK / "gcp/workload.auto.tfvars.json"
        subprocess.run(command, check=True)
        original = json.loads(inputs.read_text())
        self.override.write_text('{"memory_mib":2048}')
        subprocess.run(command, check=True)
        self.assertEqual(json.loads(inputs.read_text()), original | {"memory_mib": 2048})
        self.override.unlink()
        subprocess.run(command, check=True)
        self.assertEqual(json.loads(inputs.read_text()), original)

    def test_invalid_overrides_fail_closed(self):
        for bad in ('null', '{', '{"image":"other"}', '{"memory_mib":true}', '{"memory_mib":1024.0}',
                    '{"container_port":-1}', '{"health_path":"bad"}', '{"memory_mib":512,"memory_mib":1024}'):
            with self.subTest(bad=bad):
                self.override.write_text(bad)
                with self.assertRaisesRegex(ValueError, "overrides/appbloc.json"):
                    configuration.resolve(json.loads(self.base)["appbloc"])
        self.override.unlink()
        self.override.symlink_to(project.CONFIG.absolute())
        with self.assertRaisesRegex(ValueError, "linked"):
            configuration.resolve(json.loads(self.base)["appbloc"])
        self.assertFalse(project.WORK.exists())

    def test_old_release_is_explicitly_512(self):
        record = Path("legacy.json")
        app = dict(app_name="notes", container_port=8080, health_path="/", dockerfile="Dockerfile")
        record.write_text(json.dumps(dict(app=app, port=8081, image="cloudbloc-local:" + "a"*64)))
        self.override.write_text('{"memory_mib":2048}')
        self.assertEqual(deployment.read_release(record).app.memory_mib, 512)
        self.assertEqual(configuration.resolve(app).app.memory_mib, 2048)

    def test_budget_uses_effective_memory(self):
        usage = Usage(0, 100000, "2.60")
        usage.check("us-central1", 512)
        with self.assertRaisesRegex(ValueError, "exceeds"):
            usage.check("us-central1", 2048)

    def test_deploy_rejects_invalid_override_before_starting(self):
        self.override.write_text('{"memory_mib":5120}')
        result = subprocess.run([CLI, "deploy"], capture_output=True, text=True, env={"PATH": "/usr/bin"})
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("memory_mib", result.stderr)
        self.assertFalse(project.WORK.exists())

    def test_removed_up_command_is_rejected(self):
        result = subprocess.run([CLI, "up", "--help"], capture_output=True, text=True)
        self.assertEqual(result.returncode, 2)
        self.assertIn("invalid choice", result.stderr)
        self.assertIn("deploy", result.stderr)
