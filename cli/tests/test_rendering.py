import json
import os
import tempfile
import unittest
from pathlib import Path

import cloud_run
import project
import rendering


class RenderingTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.addCleanup(os.chdir, Path.cwd())
        os.chdir(temp.name)
        self.app = project.Workload("orders", project.DEMO, 80)
        self.cloud = project.cloud_settings("example-project", "us-central1", False)
        self.target = cloud_run.render(self.app, self.cloud)
        self.manifest = self.target / rendering.MANIFEST

    def test_legacy_combined_service_keeps_state_and_bindings(self):
        main = self.target / "appbloc/main.tf"
        service = self.target / "appbloc/service.tf"
        before = rendering.existing(self.target)
        main.write_bytes(main.read_bytes() + b"\n" + service.read_bytes())
        service.unlink()
        self.manifest.unlink()
        for name in ("terraform.tfstate", ".terraform.lock.hcl"):
            (self.target / name).write_text("keep")
        cloud_run.render(self.app, self.cloud)
        self.assertEqual(rendering.existing(self.target), before)
        for name in ("terraform.tfstate", ".terraform.lock.hcl"):
            self.assertEqual((self.target / name).read_text(), "keep")

    def test_retire_only_unmodified_generated_files(self):
        old = self.target / "obsolete.tf"
        old.write_text("# old")
        files = json.loads(self.manifest.read_text())
        files[old.name] = rendering.digest(old.read_bytes())
        self.manifest.write_text(json.dumps(files))
        cloud_run.render(self.app, self.cloud)
        self.assertFalse(old.exists())
        for name in ("appbloc/local.tf", "extra.auto.tfvars.json", "override.tf.json"):
            extra = self.target / name
            extra.write_text("private")
            with self.assertRaisesRegex(ValueError, "Generated Terraform changed"):
                cloud_run.render(self.app, self.cloud)
            self.assertEqual(extra.read_text(), "private")
            extra.unlink()

    def test_reject_legacy_edits(self):
        self.manifest.unlink()
        main = self.target / "appbloc/main.tf"
        main.write_text("# local changes")
        with self.assertRaisesRegex(ValueError, "Unmanaged"):
            cloud_run.render(self.app, self.cloud)
        self.assertEqual(main.read_text(), "# local changes")
