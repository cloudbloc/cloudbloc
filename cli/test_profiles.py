"""Offline journeys for projects with explicit deployment targets."""

import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

import project


class ProfileTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.addCleanup(os.chdir, Path.cwd())
        os.chdir(temp.name)
        self.call("init", "--gcp", "--project", "old-project")
        self.call("add", "appbloc", "--demo")

    def call(self, *args, fails=False, path=None):
        env = dict(os.environ, PYTHONDONTWRITEBYTECODE="1")
        if path is not None:
            env["PATH"] = path
        result = subprocess.run([sys.executable, project.ROOT / "cli/cloudbloc", *args],
                                text=True, capture_output=True, env=env, input="")
        self.assertEqual(result.returncode != 0, fails, result.stderr)
        return result.stderr or result.stdout

    def test_promote_with_shared_override_and_lock(self):
        Path("overrides").mkdir()
        Path("overrides/appbloc.json").write_text('{"memory_mib":1024}')
        self.call("lock")
        self.call("env", "add", "local", "--local", "--local-port", "9000")
        self.call("env", "add", "production", "--project", "example-project", "--region", "us-east1")
        self.assertIn("production appbloc cloud-run", self.call("env", "list"))
        local = json.loads(self.call("plan", "--env", "local"))["services"]["web"]
        self.assertEqual(local["ports"], ["127.0.0.1:9000:80"])
        self.assertEqual(local["mem_limit"], "1024m")
        preview = self.call("plan", "--env", "production", "--offline")
        self.assertIn("example-project / us-east1", preview)
        self.assertIn("1024 MiB", preview)
        self.assertFalse(project.WORK.exists())
        self.call("render", "--env", "production")
        target = project.WORK / "targets/example-project/gcp"
        inputs = json.loads((target / "workload.auto.tfvars.json").read_text())
        self.assertEqual(inputs["project_id"], "example-project")
        self.assertEqual(inputs["memory_mib"], 1024)
        self.assertFalse(json.loads(self.call("diff", "--json"))["changed"])

    def test_distinct_cloud_projects_keep_state_and_backends_separate(self):
        config = json.loads(project.CONFIG.read_text())
        config["promotion"] = {"state_bucket": "example-state"}
        project.CONFIG.write_text(json.dumps(config))
        for name in ("staging", "production"):
            self.call("env", "add", name, "--project", f"example-{name}")
            self.call("render", "--env", name)
            target = project.WORK / "targets" / f"example-{name}" / "gcp"
            backend = json.loads((target / "backend.tf.json").read_text())
            prefix = backend["terraform"]["backend"]["gcs"]["prefix"]
            self.assertEqual(prefix, f"cloudbloc/example-{name}/us-central1/demo")
            self.assertIn(prefix, self.call("plan", "--offline", "--env", name))
            (target / "marker").write_text(name)
        self.call("render", "--env", "staging")
        self.assertFalse((project.WORK / "gcp").exists())
        self.assertEqual((project.WORK / "targets/example-production/gcp/marker").read_text(), "production")
        self.call("env", "add", "second", "--project", "example-production", "--region", "us-east1", fails=True)

    def test_existing_state_survives_adoption_and_rename(self):
        self.call("render")
        legacy = project.WORK / "gcp"
        state = legacy / "terraform.tfstate"
        state.write_text("fixture")
        self.call("env", "add", "production", "--project", "old-project")
        self.call("env", "add", "staging", "--project", "new-project")
        self.call("render", "--env", "staging")
        self.call("render", "--env", "production")
        self.assertEqual(state.read_text(), "fixture")
        self.assertFalse((project.WORK / "targets/old-project").exists())
        config = json.loads(project.CONFIG.read_text())
        envs = config["environments"]
        envs["test"] = envs.pop("staging")
        project.CONFIG.write_text(json.dumps(config))
        self.assertIn("targets/new-project/gcp", self.call("render", "--env", "test"))
        (project.WORK / "targets/old-project/gcp").mkdir(parents=True)
        self.assertIn("Conflicting", self.call("render", "--env", "production", fails=True))
        (legacy / "workload.auto.tfvars.json").unlink()
        self.assertIn("Restore", self.call("render", "--env", "production", fails=True))

    def test_linked_target_cannot_alias_another_environment(self):
        self.call("env", "add", "staging", "--project", "example-staging")
        targets = project.workspace() / "targets"
        targets.mkdir()
        (targets / "example-staging").symlink_to(Path.cwd())
        self.assertIn("linked", self.call("render", "--env", "staging", fails=True))
        self.assertFalse(Path("gcp").exists())

    def test_refuse_ambiguous_or_conflicting_routes(self):
        self.call("env", "add", "local", "--local")
        saved = project.CONFIG.read_bytes()
        for args in [("deploy",), ("deploy", "--env", "typo"), ("plan", "agentbloc", "--env", "local"),
                     ("plan", "--env", "local", "--region", "us-central1"),
                     ("plan", "--env", "local", "--project", "example-project"),
                     ("env", "add", "local", "--k3s"), ("env", "add", "extra", "--local"),
                     ("env", "add", "extra", "--local", "--local-port", "0")]:
            self.call(*args, fails=True)
        self.assertEqual(saved, project.CONFIG.read_bytes())
        self.assertFalse(project.WORK.exists())

    def test_mixed_gateway_and_app(self):
        self.call("add", "agentbloc", "--hostname", "agent.example.invalid")
        self.call("adapter", "add", "orders", "--typed")
        self.call("env", "add", "gateway", "--k3s")
        self.call("env", "add", "local", "--local")
        self.assertIn("local K3s", self.call("plan", "--env", "gateway", "--offline"))
        info = json.loads(self.call("inspect", "agentbloc", "--json"))
        self.assertEqual(info["suggested_command"][-2:], ["--env", "gateway"])
        self.assertIn("services", json.loads(self.call("plan", "--env", "local")))
        self.call("down", "--env", "gateway", fails=True)
        self.call("rotate", "agentbloc", "--env", "local", fails=True)
        self.assertNotIn("agent.example.invalid", project.CONFIG.read_text())
        self.assertFalse(Path("cloudbloc-agentbloc/.agentbloc").exists())

    def test_offline_tool_check_for_automation(self):
        self.call("env", "add", "production", "--project", "example-project")
        args = ("doctor", "--env", "production", "--json")
        report = json.loads(self.call(*args, fails=True, path="."))
        self.assertEqual(report["missing"], ["terraform"])
        self.assertFalse(report["verified_live"])
        Path("terraform").touch(mode=0o700)
        self.assertEqual(json.loads(self.call(*args, path="."))["missing"], [])

    def test_invalid_manual_profiles_are_rejected(self):
        config = json.loads(project.CONFIG.read_text())
        for invalid in [None, {}, {"local": {"runtime": "compose", "port": True}},
                        {"cloud": {"runtime": "missing"}}, {"local": {"runtime": "compose", "extra": 42}}]:
            project.CONFIG.write_text(json.dumps(dict(config, environments=invalid)))
            self.call("plan", "--env", "local", fails=True)
        project.CONFIG.write_text('{"gcp":null,"environments":{},"environments":{}}')
        self.assertIn("Duplicate", self.call("plan", fails=True))
