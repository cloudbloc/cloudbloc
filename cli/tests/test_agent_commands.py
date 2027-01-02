"""Fresh Cloudbloc projects require no live credentials for gateway inspection."""

import json
import os
import subprocess
import tempfile
import unittest
from pathlib import Path

import project

CLI = project.ROOT / "cli/cloudbloc"


class AgentCommandsTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.addCleanup(os.chdir, Path.cwd())
        os.chdir(temp.name)
        self.call("init")
        self.call("add", "agentbloc", "--hostname", "agent.example.invalid")

    def call(self, *args, success=True):
        result = subprocess.run([CLI, *args], text=True, capture_output=True, input="",
                                env={"PATH": os.environ["PATH"], "PYTHONDONTWRITEBYTECODE": "1"})
        self.assertEqual(result.returncode == 0, success, result.stderr)
        return result.stdout if success else result.stderr

    def test_offline_journey(self):
        initial = json.loads(self.call("inspect", "agentbloc", "--json"))
        self.assertEqual(initial["next_step"], "add_adapter")
        self.assertEqual(initial["suggested_command"][:3], ["cloudbloc", "adapter", "add"])
        self.call("adapter", "add", "orders", "--typed")
        info = json.loads(self.call("inspect", "agentbloc", "--json"))
        self.assertEqual(info["next_step"], "bootstrap")
        self.assertEqual(info["adapters"], ["orders"])
        self.assertFalse(info["enabled"])
        self.assertFalse(info["verified_live"])
        self.assertTrue(info["requires_operator"])
        self.assertEqual(info["suggested_command"], ["cloudbloc", "deploy", "agentbloc"])
        self.assertIn("Offline", self.call("plan", "--offline"))
        self.assertIn("@tool", Path("cloudbloc-agentbloc/adapters/orders/plugin.py").read_text())
        self.assertFalse(Path("cloudbloc-agentbloc/.agentbloc").exists())
        self.assertNotIn("agent.example.invalid", project.CONFIG.read_text())

    def test_explicit_targets_and_no_accidental_cloud_deploy(self):
        self.call("add", "appbloc", "--demo")
        for action in ("deploy", "plan"):
            self.assertIn("explicitly", self.call(action, success=False))
        self.assertIn("local K3s", self.call("deploy", "agentbloc", "--project", "other-project", success=False))
        self.assertIn("services", json.loads(self.call("plan", "appbloc")))
        self.assertIn("add_adapter", self.call("plan", "agentbloc"))
        self.assertIn("already exists", self.call("add", "agentbloc", "--hostname", "other.example.invalid", success=False))

    def test_refuse_missing_adapter_and_unmanaged_rotation(self):
        self.assertIn("adapter add", self.call("deploy", "agentbloc", success=False))
        self.assertIn("bootstrap", self.call("rotate", "agentbloc", success=False))
