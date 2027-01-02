import json
import os
import sys
import subprocess
import tempfile
import unittest
from dataclasses import asdict
from decimal import Decimal
from pathlib import Path
from unittest.mock import patch

import cloud_run
import project
import promotion
from deployment import Release
from pricing import Usage

CLI = project.ROOT / "cli/cloudbloc"
IMAGE_ID = "a" * 64
DIGEST = "sha256:" + "b" * 64


class PromotionTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.addCleanup(os.chdir, Path.cwd())
        os.chdir(temp.name)
        self.app = project.SourceApp("notes", 8080, "/healthz", "Dockerfile")
        self.cloud = project.cloud_settings("example-project", "us-central1", False)
        self.release = Release(self.app, "cloudbloc-local:" + IMAGE_ID, 8080)
        self.record = project.workspace() / "source-release.json"
        self.record.write_text(json.dumps(asdict(self.release)))
        self.target = "us-central1-docker.pkg.dev/example-project/apps/notes"
        self.config = {"gcp": None, "appbloc": asdict(self.app), "promotion": {"repository": "apps"}}
        project.CONFIG.write_text(json.dumps(self.config))

    @patch("promotion.push", side_effect=[DIGEST, "sha256:" + "c" * 64])
    def test_one_tested_release_retains_independent_publication_receipts(self, push):
        targets = [self.cloud, dict(self.cloud, project_id="second-project")]
        images = []
        for cloud in targets:
            work = project.cloud_workspace(cloud, named=True)
            app = promotion.resolve(self.app, cloud, "apps", publish=True, work=work)
            images.append(app.image)
        self.assertNotEqual(images[0], images[1])
        for cloud, image in zip(targets, images):
            work = project.cloud_workspace(cloud, named=True)
            cached = promotion.resolve(self.app, cloud, "apps", publish=False, work=work)
            self.assertEqual(cached.image, image)
        self.assertEqual(push.call_count, 2)
        self.assertFalse((project.WORK / "published.json").exists())

    def test_price_and_budget(self):
        self.assertEqual(Usage(1000000, 10000).estimate("us-central1"), Decimal("0.66"))
        self.assertIn("0.66", Usage(1000000, 10000, "0.66").check("us-central1"))
        with self.assertRaisesRegex(ValueError, "exceeds"):
            Usage(1000000, 10000, "0.65").check("us-central1")
        with self.assertRaises(ValueError):
            Usage(1, 1).check("europe-west1")

    def test_invalid_options(self):
        for data in ({"repository": "../apps"}, {"state_bucket": "gs://bucket"}, {"usage": []},
                     {"other": True}, {"usage": {"monthly_requests": True, "active_seconds": 10}},
                     {"usage": {"monthly_requests": 0, "active_seconds": 0, "budget_usd": "NaN"}}):
            with self.subTest(data=data), self.assertRaises((ValueError, TypeError)):
                promotion.Options.parse(data)

    def test_cli_stops_over_budget_before_upload(self):
        self.config["promotion"]["usage"] = dict(monthly_requests=1000000, active_seconds=10, budget_usd="0")
        project.CONFIG.write_text(json.dumps(self.config))
        result = subprocess.run([CLI, "deploy", "--project", "example-project"], text=True,
                                capture_output=True, env=dict(os.environ, PATH=str(Path.cwd()) + ":/usr/bin"))
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("exceeds", result.stderr)
        self.assertFalse((project.WORK / "gcp").exists())

    @patch("promotion.push", return_value=DIGEST)
    def test_published_digest_propagates_to_render_and_cache_is_scoped(self, push):
        app = promotion.resolve(self.app, self.cloud, "apps", publish=True)
        push.assert_called_once_with(IMAGE_ID, self.target)
        self.assertEqual(app.image, self.target + "@" + DIGEST)
        subprocess.run([CLI, "render", "--project", "example-project"], check=True)
        inputs = json.loads((project.WORK / "gcp/workload.auto.tfvars.json").read_text())
        self.assertEqual(inputs["image"], app.image)
        self.assertEqual(inputs["health_path"], "/healthz")
        with self.assertRaises(ValueError):
            promotion.resolve(self.app, self.cloud, "other", publish=False)
        self.record.write_text(self.record.read_text().replace(IMAGE_ID, "c"*64))
        with self.assertRaises(ValueError):
            promotion.resolve(self.app, self.cloud, "apps", publish=False)
        push.assert_called_once()

    @patch("promotion.push")
    def test_never_upload_untested_configuration(self, push):
        resized = project.SourceApp("notes", 8080, "/healthz", "Dockerfile", memory_mib=1024)
        with self.assertRaisesRegex(ValueError, "cloudbloc deploy locally"):
            promotion.resolve(resized, self.cloud, "apps", publish=True)
        changed = project.SourceApp("notes", 8080, "/", "Dockerfile")
        with self.assertRaises(ValueError):
            promotion.resolve(changed, self.cloud, "apps", publish=True)
        self.record.unlink()
        with self.assertRaises(ValueError):
            promotion.resolve(self.app, self.cloud, "apps", publish=True)
        push.assert_not_called()

    @patch("doctor.check_local_socket")
    @patch("subprocess.run")
    @patch("subprocess.check_output")
    @patch("builtins.input", return_value="publish")
    def test_confirmed_push_uses_tested_id_and_registry_digest(self, answer, output, run, socket):
        output.side_effect = ["linux/amd64", f"{IMAGE_ID}: digest: {DIGEST} size: 1500\n"]
        self.assertEqual(promotion.push(IMAGE_ID, self.target), DIGEST)
        tag = f"{self.target}:{IMAGE_ID}"
        run.assert_called_once_with(["docker", "image", "tag", "sha256:" + IMAGE_ID, tag], check=True)
        output.assert_called_with(["docker", "image", "push", tag], text=True)

    @patch("doctor.check_local_socket")
    @patch("subprocess.run")
    @patch("subprocess.check_output")
    @patch("builtins.input", side_effect=["cancel", "publish"])
    def test_wrong_platform_cancel_and_unverifiable_push(self, answer, output, run, socket):
        output.side_effect = ["linux/arm64", "linux/amd64", "linux/amd64", "no digest"]
        for error in (ValueError, ValueError, RuntimeError):
            with self.assertRaises(error):
                promotion.resolve(self.app, self.cloud, "apps", publish=True)
        self.assertFalse((project.WORK / "published.json").exists())
        run.assert_called_once()

    def test_gcs_backend_is_stable_and_cannot_be_switched(self):
        app = project.Workload("notes", project.DEMO, 80)
        target = cloud_run.render(app, self.cloud, "example-state")
        cloud_run.render(app, self.cloud, "example-state")
        backend = json.loads((target / "backend.tf.json").read_text())["terraform"]["backend"]["gcs"]
        self.assertEqual(backend, dict(bucket="example-state", prefix="cloudbloc/example-project/us-central1/notes"))
        for bucket in (None, "other-state"):
            with self.assertRaisesRegex(ValueError, "Backend changed"):
                cloud_run.render(app, self.cloud, bucket)

    def test_existing_local_stack_cannot_silently_switch_to_remote(self):
        app = project.Workload("notes", project.DEMO, 80)
        cloud_run.render(app, self.cloud)
        with self.assertRaisesRegex(ValueError, "migrate"):
            cloud_run.render(app, self.cloud, "example-state")

    def test_cli_upload_then_decline_plan_and_retry_without_republishing(self):
        tools = Path.cwd() / "tools"
        tools.mkdir()
        log = tools / "actions"
        for command in ("terraform", "docker"):
            tool = tools / command
            tool.write_text(f"#!{sys.executable}\n" + """
from pathlib import Path
import sys
tool = Path(sys.argv[0])
args = sys.argv[1:]
with (tool.parent / "actions").open("a") as log:
    print(tool.name, *args, file=log)
if tool.name == "terraform":
    if args[1] == "plan":
        sys.exit(2)
    if args[1] == "show":
        print('{"resource_changes":[]}')
    elif args[1] != "init":
        sys.exit(3)
elif args[0] == "context":
    print("unix:///var/run/docker.sock")
elif args[:2] == ["image", "inspect"]:
    print("linux/amd64")
elif args[:2] == ["image", "push"]:
    print("tag: digest: sha256:" + "b" * 64 + " size: 900")
elif args[:2] != ["image", "tag"]:
    sys.exit(4)
""")
            tool.chmod(0o700)
        env = {"PATH": str(tools), "DOCKER_HOST": "unix:///var/run/docker.sock"}
        command = [sys.executable, CLI, "deploy", "--project", "example-project"]
        for answer in ("publish\nstop\n", "stop\n"):
            result = subprocess.run(command, env=env, input=answer, capture_output=True, text=True)
            self.assertNotEqual(result.returncode, 0)
            self.assertIn("Cancelled before apply", result.stderr)
        actions = log.read_text()
        self.assertEqual(actions.count("docker image push"), 1)
        self.assertEqual(actions.count(" plan "), 2)
        self.assertNotIn(" apply ", actions)
        inputs = json.loads((project.WORK / "gcp/workload.auto.tfvars.json").read_text())
        self.assertEqual(inputs["image"], self.target + "@" + DIGEST)
