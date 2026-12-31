"""Synthetic operator journey. No real registry, cloud or cluster calls."""

import contextlib
import io
import json
import os
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import bootstrap
import cluster
import guided
import project
import rotation
from cloudflare_api import Cloudflare

HOST = "gateway.example.invalid"
NAMESPACE = "agentbloc-test"
ACCOUNT = "a" * 32
ZONE = "b" * 32
TOKEN = "11111111-2222-3333-4444-555555555555"
TUNNEL = "aaaaaaaa-bbbb-cccc-dddd-eeeeeeeeeeee"


class GuidedTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.addCleanup(os.chdir, Path.cwd())
        os.chdir(temp.name)
        env = patch.dict(os.environ, {"CLOUDFLARE_API_TOKEN": "synthetic"}, clear=True)
        env.start()
        self.addCleanup(env.stop)
        project.initialize(Path("sample"), HOST, NAMESPACE)
        os.chdir("sample")
        project.add("inventory", typed=True)
        self.resources = {}

    def k3s(self, *args, manifest=None):
        if manifest:
            key = (manifest["kind"], manifest["metadata"]["name"])
            self.assertNotIn(key, self.resources)
            self.resources[key] = manifest
            return manifest
        index = args.index("get")
        return self.resources.get(args[index+1:index+3], {})

    def cloudflare(self, path, body=None):
        zone = dict(id=ZONE, name="example.invalid", account={"id": ACCOUNT})
        if path.startswith("/zones?"):
            return [zone] if "name=example.invalid&" in path else []
        if path == f"/zones/{ZONE}":
            return zone
        if path.endswith("/organizations"):
            return {"auth_domain": "sample.cloudflareaccess.com"}
        if "/dns_records?" in path or "/access/apps?" in path:
            return []
        if path.endswith("/service_tokens"):
            return dict(id=TOKEN, client_id="demo", client_secret="old-example")
        if path.endswith(f"/{TUNNEL}/token"):
            return "connector-example"
        if path.endswith("/" + TOKEN):
            return dict(id=TOKEN, client_id="demo")
        if path.endswith(f"/{TOKEN}/rotate"):
            self.assertIn("previous_client_secret_expires_at", body)
            return dict(id=TOKEN, client_id="demo", client_secret="new-example")
        self.fail("Unexpected Cloudflare request")

    def terraform(self, *args, capture=False):
        if args[0] == "show":
            changes = [{"address": key, "change": {"actions": ["create"]}} for key in bootstrap.RESOURCES]
            return json.dumps({"resource_changes": changes}).encode()
        if args[0] == "output":
            return json.dumps({"tunnel": {"value": TUNNEL}, "audience": {"value": "c"*64}}).encode()

    def install(self):
        with patch.object(Cloudflare, "request", side_effect=self.cloudflare), \
                patch("bootstrap.terraform", side_effect=self.terraform), \
                patch("cluster.kubectl", side_effect=self.k3s), patch("guided.shutil.which", return_value="tool"), \
                patch("guided.deploy") as deploy, patch("builtins.input", side_effect=[HOST, HOST, NAMESPACE]):
            guided.onboard()
            deploy.assert_called_once_with(True, expected=project.settings())

    def test_discovery_install_and_retry(self):
        self.assertEqual(guided.status()["next_step"], "bootstrap")
        self.install()
        config = project.settings()
        self.assertEqual(config["edge"]["zone"], ZONE)
        self.assertEqual(config["edge"]["account"], ACCOUNT)
        self.assertEqual(config["edge"]["team"], "sample")
        self.assertFalse(config["enabled"])
        self.assertEqual(guided.status()["next_step"], "verify_and_deploy")
        self.assertEqual(len(self.resources), 3)
        with patch("cluster.kubectl", side_effect=self.k3s), patch("builtins.input", return_value=NAMESPACE):
            cluster.install(config)
            self.resources[("Secret", "agentbloc-tunnel")]["data"] = {}
            with self.assertRaisesRegex(ValueError, "differs"):
                cluster.install(config)
        config["edge"]["tunnel"] = TOKEN
        bootstrap.save(project.CONFIG, config)
        self.assertEqual(guided.status()["next_step"], "review_target_mismatch")
        with self.assertRaisesRegex(ValueError, "review_target_mismatch"):
            guided.onboard()

    def test_existing_namespace_stops_before_issuance(self):
        with patch("guided.shutil.which", return_value="tool"), patch("cluster.kubectl", return_value={"metadata": {}}), \
                patch("bootstrap.bootstrap") as provision, self.assertRaisesRegex(ValueError, "unused namespace"):
            guided.onboard()
        provision.assert_not_called()

    def test_activation_requires_successful_disabled_rollout(self):
        self.install()
        config = project.settings()
        config["enabled"] = True
        bootstrap.save(project.CONFIG, config)
        self.assertEqual(guided.status()["next_step"], "verify_and_deploy")
        guided.DISABLED_ROLLOUT.unlink()
        self.assertIsNone(guided.status()["suggested_command"])
        with self.assertRaisesRegex(ValueError, "missing_disabled_rollout"):
            guided.onboard()

    def test_unrelated_resource_never_overwritten(self):
        with patch("cluster.kubectl", return_value={"metadata": {}}) as command:
            with self.assertRaisesRegex(ValueError, "unrelated"):
                cluster.ensure("Namespace", NAMESPACE, "example")
            command.assert_called_once()

    def test_nearest_zone_and_ambiguous_discovery(self):
        with patch.object(Cloudflare, "request", side_effect=self.cloudflare):
            self.assertEqual(Cloudflare().discover("test." + HOST)["zone"], ZONE)
        with patch.object(Cloudflare, "request", return_value=[{}, {}]), self.assertRaisesRegex(ValueError, "Ambiguous"):
            Cloudflare().discover(HOST)
        with patch.object(Cloudflare, "request", return_value=[]), self.assertRaisesRegex(ValueError, "No matching"):
            Cloudflare().discover(HOST)

    def test_secret_input_never_appears_in_command_or_error(self):
        with patch("cluster.subprocess.run") as run:
            run.return_value.returncode = 1
            run.return_value.stderr = b"example-secret"
            with self.assertRaises(ValueError) as error:
                cluster.kubectl("create", "-f", "-", manifest={"data": "example-secret"})
            self.assertNotIn("example-secret", str(error.exception))
            self.assertNotIn("example-secret", str(run.call_args.args))
            self.assertIn(b"example-secret", run.call_args.kwargs["input"])

    def test_rotate_is_private_and_preserves_gateway_identity(self):
        self.install()
        before = json.loads(rotation.CLIENT.read_text())
        log = io.StringIO()
        with contextlib.redirect_stdout(log), patch.object(Cloudflare, "request", side_effect=self.cloudflare) as api:
            rotation.rotate(False, 15)
            api.assert_not_called()
            with patch("builtins.input", return_value=HOST):
                rotation.rotate(True, 15)
        after = json.loads(rotation.CLIENT.read_text())
        self.assertEqual(after, before | {"AB_CLIENT_SECRET": "new-example"})
        self.assertFalse(rotation.PENDING.exists())
        self.assertEqual(rotation.CLIENT.stat().st_mode & 0o777, 0o600)
        for secret in ("old-example", "new-example", "connector-example", before["AB_TOKEN"]):
            self.assertNotIn(secret, log.getvalue() + json.dumps(guided.status()))

    def test_interrupted_rotation_never_blindly_repeats(self):
        self.install()
        with patch.object(Cloudflare, "request", side_effect=[dict(id=TOKEN, client_id="demo"), ValueError("timeout")]) as api:
            with patch("builtins.input", return_value=HOST), self.assertRaisesRegex(ValueError, "timeout"):
                rotation.rotate(True, 0)
            with self.assertRaisesRegex(ValueError, "incomplete"):
                rotation.rotate(True, 0)
            self.assertEqual(api.call_count, 2)
            self.assertEqual(api.call_args.args[1], {})
            self.assertEqual(guided.status()["next_step"], "review_interrupted_rotation")
