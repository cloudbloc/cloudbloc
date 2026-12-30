import contextlib
import hashlib
import io
import json
import os
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import deploy
import project


class ProjectTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.addCleanup(os.chdir, Path.cwd())
        os.chdir(temp.name)
        project.initialize(Path("sample"))
        os.chdir("sample")
        self.config = json.loads(project.CONFIG.read_text())
        self.config["edge"] = dict.fromkeys(self.config["edge"], "example")
        self.config["edge"]["hostname"] = "agent.example.invalid"
        project.CONFIG.write_text(json.dumps(self.config))

    def test_add_is_exclusive(self):
        project.add("books")
        with self.assertRaises(FileExistsError):
            project.add("books")
        with self.assertRaises(ValueError):
            project.add("../outside")
        self.assertEqual(project.adapters(), [Path("adapters/books")])

    def test_invite(self):
        output = io.StringIO()
        with contextlib.redirect_stdout(output):
            project.invite(project.settings(), "example-id", "example-password")
        folder = project.PRIVATE / "invite"
        client = folder / "client.json"
        token = json.loads(client.read_text())["AB_TOKEN"]
        gateway = (folder / "gateway.json").read_text()
        self.assertEqual(client.stat().st_mode & 0o777, 0o600)
        self.assertEqual(json.loads(gateway)["stringData"]["CLIENT_SHA256"],
                         hashlib.sha256(token.encode()).hexdigest())
        for value in [token, "example-password", "example-id"]:
            self.assertNotIn(value, output.getvalue() + gateway)
        with self.assertRaises(FileExistsError):
            project.invite(self.config, "other", "other")

    def test_render(self):
        deploy.configure(self.config, "demo:1", {"books": "books:1"})
        module = project.ROOT / "terraform/kubernetes"
        self.assertEqual(
            {p.name: p.read_bytes() for p in module.glob("*.tf")},
            {p.name: p.read_bytes() for p in deploy.STATE.glob("*.tf")},
        )
        variables = json.loads((deploy.STATE / "inputs.auto.tfvars.json").read_text())
        self.assertFalse(variables["enabled"])
        self.assertEqual(variables["adapters"]["books"]["image"], "books:1")

    @patch("deploy.tested_images", return_value=("demo:1", {"books": "books:1"}))
    @patch("deploy.terraform")
    @patch("deploy.import_images")
    @patch("deploy.subprocess.run")
    def test_plan_only(self, run, load, terraform, images):
        deploy.deploy(False)
        self.assertEqual([c.args[0] for c in terraform.call_args_list], ["init", "validate", "plan"])
        run.assert_not_called()
        load.assert_not_called()

    @patch("deploy.tested_images", return_value=("demo:1", {"books": "books:1"}))
    @patch("deploy.terraform", return_value=b"manifest")
    @patch("deploy.import_images")
    @patch("deploy.subprocess.run")
    def test_confirm_hostname_before_apply(self, run, load, terraform, images):
        with patch("builtins.input", return_value="wrong"), self.assertRaises(ValueError):
            deploy.deploy(True)
        load.assert_not_called()
        with patch("builtins.input", return_value="agent.example.invalid"):
            deploy.deploy(True)
        load.assert_called_once_with(["demo:1", "books:1"])
        self.assertEqual(run.call_args_list[-2].kwargs["input"], b"manifest")
        self.assertIn("rollout", run.call_args.args[0])
