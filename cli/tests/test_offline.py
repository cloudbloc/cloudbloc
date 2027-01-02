"""Acceptance checks against the real CLI and sample, without provider tools."""

import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

import project

CLI = project.ROOT / "cli/cloudbloc"


class OfflineAcceptance(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.directory = shutil.copytree(project.ROOT / "examples/appbloc/python", Path(tmp.name) / "orders")
        self.config = self.directory / "cloudbloc.json"
        self.call("init")

    def call(self, *args, fails=False):
        result = subprocess.run(
            [sys.executable, "-B", "-S", CLI, *args], cwd=self.directory, capture_output=True, text=True,
            env={"PATH": str(self.directory / "no-tools")}, input="", timeout=10,
        )
        self.assertEqual(result.returncode != 0, fails, result.stderr)
        return result.stderr if fails else result.stdout

    def test_fresh_source_to_repeatable_review(self):
        self.call("add", "appbloc", "--health", "/healthz")
        self.call("env", "add", "local", "--local")
        self.call("env", "add", "pilot", "--project", "example-project")
        data = json.loads(self.config.read_text())
        data["promotion"] = {
            "repository": "apps",
            "usage": {"monthly_requests": 1000000, "active_seconds": 10000, "budget_usd": "1.00"},
        }
        self.config.write_text(json.dumps(data))
        self.call("lock")
        before = {p: p.read_bytes() for p in self.directory.iterdir()}
        local = json.loads(self.call("plan", "--env", "local", "--offline", "--json"))
        self.assertEqual(local["app"]["health_path"], "/healthz")
        command = ("plan", "--env", "pilot", "--offline")
        output = self.call(*command, "--json")
        self.assertEqual(output, self.call(*command, "--json"))
        plan = json.loads(output)
        self.assertEqual(plan["workload"], local["app"])
        self.assertEqual(plan["warnings"], {})
        self.assertEqual(plan["estimated_monthly_usd"], "0.66")
        self.assertIn(plan["cost_summary"], self.call(*command))
        self.assertEqual(plan["ingress"], "internal")
        self.assertFalse(plan["public_invoker_grant"])
        self.assertFalse(plan["health_verified"])
        self.assertIsNone(plan["resource_changes"])
        self.assertEqual(before, {p: p.read_bytes() for p in self.directory.iterdir()})
        data["promotion"]["usage"]["budget_usd"] = "0.50"
        self.config.write_text(json.dumps(data))
        self.assertIn("exceeds", self.call(*command, fails=True))

    def test_source_risks_and_missing_dockerfile(self):
        path = self.directory / "Dockerfile"
        path.write_text("FROM scratch AS base\nVOLUME /data\nFROM base\n")
        self.call("add", "appbloc")
        command = ("plan", "--project", "example-project", "--region", "fake-place9", "--offline")
        plan = json.loads(self.call(*command, "--json"))
        self.assertEqual(set(plan["warnings"]), {
            "root_probe", "region_unrecognized", "repository_missing", "volume_declared"
        })
        text = self.call(*command)
        for warning in plan["warnings"].values():
            self.assertIn(warning, text)
        path.write_text("FROM scratch AS builder\nVOLUME /build\nFROM scratch\n")
        self.assertNotIn("volume_declared", json.loads(self.call(*command, "--json"))["warnings"])
        path.unlink()
        self.assertIn("Dockerfile", self.call(*command, fails=True))

    def test_reject_invalid_intent_before_writing(self):
        self.call("add", "appbloc", "--image", "example:latest", fails=True)
        self.call("add", "appbloc", "--health", "", fails=True)
        self.call("add", "appbloc", "--demo")
        self.call("plan", "--project", "example-project", "--region", "BAD", "--offline", fails=True)
        self.call("plan", "--project", "example-project", "--json", fails=True)
        config = json.loads(self.config.read_text())
        for key in ("public", "volumes"):
            self.config.write_text(json.dumps(dict(config, **{key: True})))
            self.call("plan", "--project", "example-project", "--offline", fails=True)
        self.assertFalse((self.directory / ".cloudbloc").exists())

    def test_gateway_preview_is_offline_json(self):
        self.call("add", "agentbloc", "--hostname", "demo.example.invalid")
        report = json.loads(self.call("plan", "agentbloc", "--offline", "--json"))
        self.assertFalse(report["verified_live"])
        self.assertEqual(report["next_step"], "add_adapter")
