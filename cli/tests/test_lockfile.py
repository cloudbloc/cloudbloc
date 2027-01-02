"""Exercise installed-bundle changes without calling Docker, Terraform or a cluster."""

import json
import os
import subprocess
import tempfile
import unittest
from argparse import Namespace
from pathlib import Path
from unittest.mock import patch

import configuration
import lockfile
import project

CLI = project.ROOT / "cli/cloudbloc"


class LockTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.addCleanup(os.chdir, Path.cwd())
        os.chdir(temp.name)
        project.initialize(None)
        project.add(project.Workload("notes", project.DEMO, 8080))

    def invoke(self, *args, fails=False, answer=""):
        result = subprocess.run([CLI, *args], input=answer, capture_output=True, text=True)
        self.assertEqual(result.returncode != 0, fails, result.stderr)
        return result.stderr if fails else result.stdout

    def test_lock_covers_customization_code_and_ignores_tests(self):
        root = Path.cwd()
        for name in ("cloudbloc", "requirements-customize.txt", "project.py",
                     "customization/source.py", "tests/test_example.py"):
            file = root / "cli" / name
            file.parent.mkdir(parents=True, exist_ok=True)
            file.write_text("original")
        with patch.object(project, "ROOT", root):
            before = lockfile.fingerprint("cli")
            (root / "cli/tests/test_example.py").write_text("test change")
            self.assertEqual(before, lockfile.fingerprint("cli"))
            (root / "cli/customization/source.py").write_text("source change")
            self.assertNotEqual(before, lockfile.fingerprint("cli"))

    def simulate_previous_version(self):
        self.invoke("lock")
        old = lockfile.read()
        old["components"]["cli"] = "0" * 64
        old["defaults"]["memory_mib"] = 1024
        lockfile.LOCK.write_text(json.dumps(old))

    def test_upgrade_keeps_overrides_and_config(self):
        configuration.OVERRIDE.parent.mkdir()
        configuration.OVERRIDE.write_text('{"memory_mib":2048}')
        files = [project.CONFIG, configuration.OVERRIDE]
        original = [path.read_bytes() for path in files]
        self.simulate_previous_version()
        before = lockfile.LOCK.read_bytes()
        diff = json.loads(self.invoke("diff", "--json"))
        self.assertEqual(diff, json.loads(self.invoke("upgrade", "--plan", "--json")))
        self.assertEqual(diff["overrides"], ["memory_mib"])
        self.assertEqual(diff["memory_mib"]["source"], str(configuration.OVERRIDE))
        self.assertIn("cancelled", self.invoke("upgrade", fails=True, answer="no\n"))
        self.assertEqual(before, lockfile.LOCK.read_bytes())
        self.invoke("upgrade", answer="upgrade\n")
        self.assertEqual(original, [path.read_bytes() for path in files])
        self.assertFalse(json.loads(self.invoke("diff", "--json"))["changed"])
        self.assertIn("No component changes", self.invoke("upgrade"))
        self.invoke("plan")

    def test_incompatible_override_stops_upgrade_before_lock_replacement(self):
        configuration.OVERRIDE.parent.mkdir()
        configuration.OVERRIDE.write_text('{"memory_mib":2048}')
        self.simulate_previous_version()
        files = (project.CONFIG, configuration.OVERRIDE, lockfile.LOCK)
        original = [path.read_bytes() for path in files]

        # A candidate release no longer permits this previously valid field.
        with patch.object(configuration, "EDITABLE", configuration.EDITABLE - {"memory_mib"}):
            with patch("builtins.input") as confirm:
                with self.assertRaisesRegex(ValueError, "overrides/appbloc.json"):
                    lockfile.run(Namespace(action="upgrade", plan=False, json=False))
                confirm.assert_not_called()

        self.assertEqual(original, [path.read_bytes() for path in files])
        self.assertFalse(project.WORK.exists())

    def test_default_and_stale_guards_before_dispatch(self):
        self.simulate_previous_version()
        self.assertIn("1024 -> 512 MiB (current source: default)", self.invoke("diff"))
        for args in [("plan",), ("deploy", "agentbloc"), ("rotate", "agentbloc", "--apply")]:
            self.assertIn("upgrade --plan", self.invoke(*args, fails=True))
        self.assertIn("Already locked", self.invoke("lock", fails=True))

    def test_agent_registration_and_template_drift(self):
        self.invoke("lock")
        self.invoke("add", "agentbloc", "--hostname", "agent.example.invalid")
        changes = json.loads(self.invoke("diff", "--json"))["changes"]
        self.assertIsNone(changes["agentbloc"]["before"])
        self.invoke("upgrade", answer="upgrade\n")
        self.invoke("plan", "agentbloc")
        original = Path.read_bytes

        def modified(path):
            return original(path) + (b"# edit" if path.suffix == ".tmpl" else b"")

        with patch.object(Path, "read_bytes", modified):
            self.assertEqual(list(lockfile.review()[1]["changes"]), ["agentbloc"])

    def test_refuse_changed_review(self):
        self.simulate_previous_version()
        before = lockfile.LOCK.read_bytes()

        def confirm(prompt):
            configuration.OVERRIDE.parent.mkdir()
            configuration.OVERRIDE.write_text('{"memory_mib":2048}')
            return "upgrade"

        with patch("builtins.input", confirm), self.assertRaisesRegex(ValueError, "Review changed"):
            lockfile.run(Namespace(action="upgrade", plan=False, json=False))
        self.assertEqual(before, lockfile.LOCK.read_bytes())

    def test_missing_invalid_or_linked_lock(self):
        self.assertIn("lock first", self.invoke("upgrade", fails=True))
        for bad in ["null", "{}", '{"schema":1,"components":[]}', "{"]:
            lockfile.LOCK.write_text(bad)
            self.assertIn("Invalid", self.invoke("plan", fails=True))
        lockfile.LOCK.unlink()
        lockfile.LOCK.symlink_to("missing")
        self.assertIn("linked", self.invoke("lock", fails=True))
