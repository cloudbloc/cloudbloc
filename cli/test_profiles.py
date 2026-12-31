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
        inputs = json.loads((project.WORK / "gcp/workload.auto.tfvars.json").read_text())
        self.assertEqual(inputs["project_id"], "example-project")
        self.assertEqual(inputs["memory_mib"], 1024)
        self.assertFalse(json.loads(self.call("diff", "--json"))["changed"])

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
