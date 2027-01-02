"""Exercise both standalone targets through the real CLI, without a provider or kubeconfig."""

import importlib.util
import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

import lockfile
import project
import targets
from customization import source

CLI = project.ROOT / "cli/cloudbloc"
EXAMPLES = project.ROOT / "cli/examples"
PARSER = importlib.util.find_spec("hcl2")


class StandaloneTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.addCleanup(os.chdir, Path.cwd())
        os.chdir(temp.name)
        self.cli("init")

    def cli(self, *args, fails=False, answer=""):
        result = subprocess.run(
            [sys.executable, "-B", CLI, *args], input=answer, capture_output=True, text=True,
            env={"PATH": os.environ["PATH"] if "upgrade" in args else "/no-tools"},
        )
        self.assertEqual(result.returncode == 0, not fails, result.stderr or result.stdout)
        return result.stderr if fails else result.stdout

    def add(self, product):
        self.cli("add", product, "--inputs", EXAMPLES / f"{product}.json")

    def test_basic_workflow_without_site_packages_or_lock(self):
        for args in (("add", "searchbloc", "--inputs", EXAMPLES / "searchbloc.json"),
                     ("plan", "--offline"), ("render",)):
            subprocess.run([sys.executable, "-B", "-S", CLI, *args], check=True,
                           env={"PATH": "/no-tools"}, capture_output=True, timeout=10)
        self.assertTrue((project.WORK / "kubernetes/searchbloc/main.tf.json").is_file())
        self.assertFalse(lockfile.LOCK.exists())
        self.assertFalse(Path("overrides").exists())

    def test_private_inputs_and_offline_render(self):
        self.add("obsbloc")
        self.cli("lock")
        self.assertEqual(set(lockfile.read()["components"]), {"cli", "obsbloc"})
        path = Path("overrides/obsbloc.json")
        path.parent.mkdir()
        path.write_text('{"retention_hours":72}')
        report = json.loads(self.cli("plan", "--offline", "--json"))
        self.assertEqual(report, json.loads(self.cli("inspect", "obsbloc", "--json")))
        self.assertFalse(report["verified_live"])
        self.assertEqual(report["inputs"]["retention_hours"], 72)
        self.assertFalse(project.WORK.exists())
        self.cli("render")
        root = Path(report["workspace"])
        config = json.loads((root / "main.tf.json").read_text())
        self.assertEqual(config["module"]["obsbloc"]["retention_hours"], 72)
        self.assertNotIn("resource", config)
        self.assertFalse((root / ".terraform").exists())
        path.write_text('{"metrics_claim":"other"}')
        self.assertIn("accepts only", self.cli("render", fails=True))

    def test_no_implicit_deployment_or_cross_target_operations(self):
        self.add("searchbloc")
        for args in (("add", "appbloc", "--demo"), ("add", "agentbloc", "--hostname", "test.invalid"),
                     ("env", "add", "dev", "--k3s"), ("plan", "obsbloc", "--offline"),
                     ("plan", "--project", "other-project", "--offline"), ("plan",), ("deploy",),
                     ("customize", "searchbloc", "--target", "cloud-run"), ("down",)):
            with self.subTest(args=args):
                self.cli(*args, fails=True)
        self.assertFalse(project.WORK.exists())
        self.assertFalse(lockfile.LOCK.exists())

    def test_no_workspace_adoption_and_no_binding_changes(self):
        self.add("searchbloc")
        report = json.loads(self.cli("plan", "searchbloc", "--offline", "--json"))
        root = Path(report["workspace"])
        root.mkdir(parents=True)
        state = root / "terraform.tfstate"
        state.write_text("unrelated")
        self.assertIn("adopt", self.cli("render", fails=True))
        self.assertEqual(state.read_text(), "unrelated")
        state.unlink()
        self.cli("render")
        state.write_text("preserve")
        self.cli("render")
        self.assertEqual(state.read_text(), "preserve")
        config = json.loads(project.CONFIG.read_text())
        config["searchbloc"]["data_claim"] = "another-claim"
        project.CONFIG.write_text(json.dumps(config))
        self.assertIn("bindings", self.cli("render", fails=True))
        self.assertNotIn("another-claim", (root / "main.tf.json").read_text())
        extra = root / "unexpected.auto.tfvars"
        extra.write_text("keep")
        self.assertIn("Generated Terraform changed", self.cli("render", fails=True))
        self.assertEqual(extra.read_text(), "keep")

    def test_refuse_duplicate_keys_and_unknown_fields_before_add(self):
        original = project.CONFIG.read_bytes()
        inputs = Path("inputs.json")
        for invalid in ('{"namespace":"a","namespace":"b"}', '{"password":"never-print-this"}'):
            inputs.write_text(invalid)
            error = self.cli("add", "obsbloc", "--inputs", inputs, fails=True)
            self.assertNotIn("never-print-this", error)
            self.assertEqual(project.CONFIG.read_bytes(), original)

    @unittest.skipUnless(PARSER, "requires cli/requirements-customize.txt")
    def test_customize_reset_and_preserve(self):
        self.add("searchbloc")
        target = targets.KUBERNETES["searchbloc"]
        customize = ("customize", target.product, "--target", target.runtime)
        self.cli(*customize)
        base = target.upstream.read_text()
        custom = base.replace("replicas = 1", "replicas = 1\n    min_ready_seconds = 12")
        target.override.write_text(custom)
        self.assertTrue(json.loads(self.cli("diff", "--json"))["requires_review"])
        self.cli("upgrade", answer="upgrade\n")
        self.cli("render")
        module = project.WORK / "kubernetes/searchbloc/searchbloc/main.tf"
        self.assertEqual(module.read_text(), custom)
        target.override.write_text(custom.replace("ClusterIP", "NodePort"))
        self.cli("render", fails=True)
        self.assertEqual(module.read_text(), custom)
        self.cli(*customize, "--reset")
        self.cli("render")
        self.assertEqual(module.read_text(), base)
        self.assertIn("NodePort", target.override.read_text())

    @unittest.skipUnless(PARSER, "requires cli/requirements-customize.txt")
    def test_upstream_review_uses_the_registered_target(self):
        self.add("obsbloc")
        target = targets.KUBERNETES["obsbloc"]
        base = target.upstream.read_bytes().replace(b"timeout_seconds = 3", b"timeout_seconds = 2")
        self.assertNotEqual(base, target.upstream.read_bytes())
        local = base.replace(b"replicas = 1", b"replicas = 1\n    min_ready_seconds = 12")
        target.override.parent.mkdir(parents=True)
        target.override.write_bytes(local)
        old = lockfile.candidate(project.settings()[0])
        old["components"]["obsbloc"] = "a" * 64
        old.update(schema=2, service=source.snapshot(base, "a" * 64, target))
        lockfile.save(old)
        subprocess.run(["git", "init", "-q"], check=True)
        subprocess.run(["git", "add", "."], check=True)
        subprocess.run(["git", "-c", "user.name=Example", "-c", "user.email=test@example.invalid",
                        "-c", "commit.gpgsign=false", "commit", "-qm", "initial"], check=True)
        report = json.loads(self.cli("upgrade", "--plan", "--json"))
        self.assertEqual(report["service"]["target"], target.key)
        self.assertEqual(report["next_action"], "cloudbloc upgrade --stage")
        self.assertEqual(target.override.read_bytes(), local)
        self.cli("upgrade", "--stage", answer="stage\n")
        self.assertEqual(lockfile.read(), old)
        self.assertIn("timeout_seconds = 3", target.override.read_text())
        self.cli("upgrade", answer="upgrade\n")
        self.assertEqual(lockfile.service(target).edits, {"min_ready_seconds": 12})
        self.assertFalse(lockfile.review()[1]["changed"])
