"""Exercise first-run provisioning without credentials, networks or a cluster."""

import contextlib
import io
import json
import os
import subprocess
import tempfile
import unittest
from pathlib import Path
from unittest.mock import Mock, patch

import bootstrap
import deploy
import project
from cloudflare_api import Cloudflare

HOST = "agent.example.invalid"
UUID = "11111111-2222-3333-4444-555555555555"
PLAN = {"resource_changes": [{"address": key, "change": {"actions": ["create"]}}
                             for key in bootstrap.RESOURCES]}


class BootstrapTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.addCleanup(os.chdir, Path.cwd())
        os.chdir(tmp.name)
        project.initialize(Path("sample"))
        os.chdir("sample")
        self.config = json.loads(project.CONFIG.read_text())
        self.config["edge"].update(account="a"*32, zone="b"*32, hostname=HOST, team="example")
        project.CONFIG.write_text(json.dumps(self.config))
        self.api = Mock()
        self.api.issue.return_value = dict(client_id="test-id", client_secret="dummy-access-secret", id=UUID)
        self.api.connector_token.return_value = "dummy-tunnel-token"
        env = patch.dict(os.environ, {"CLOUDFLARE_API_TOKEN": "synthetic"}, clear=True)
        env.start()
        self.addCleanup(env.stop)

    def test_offline_preview_and_cancel_are_side_effect_free(self):
        cli = project.ROOT / "cli/agentbloc"
        result = subprocess.check_output([cli, "bootstrap"], text=True, env={"PATH": "/usr/bin:/bin"})
        self.assertIn("Offline preview", result)
        with patch("builtins.input", return_value="other"), patch("bootstrap.Cloudflare") as api:
            with self.assertRaisesRegex(ValueError, "Cancelled"):
                bootstrap.bootstrap(True)
            api.assert_not_called()
        self.assertFalse(project.PRIVATE.exists())

    def test_existing_or_enabled_project_is_refused(self):
        for change in ({"tunnel": UUID}, {"audience": "a"*64}, {"zone": ""}, {"team": ""}):
            with self.assertRaises(ValueError):
                bootstrap.validate(dict(self.config, edge=self.config["edge"] | change))
        with self.assertRaises(ValueError):
            bootstrap.validate(dict(self.config, enabled=True))
        with patch.dict(os.environ, TF_CLI_ARGS_apply="-auto-approve"):
            with self.assertRaises(ValueError):
                bootstrap.validate(self.config)

    def test_account_dns_and_app_conflicts(self):
        api = Cloudflare("a"*32)
        zone = {"account": {"id": api.account}, "name": "example.invalid"}
        for results in ([dict(zone, name="other.invalid")], [zone, [{}]], [zone, [], [{}]]):
            with patch.object(api, "request", side_effect=results), self.assertRaises(ValueError):
                api.check_hostname("b"*32, HOST, fresh=True)

    def test_api_never_follows_redirects_or_echoes_error_body(self):
        with patch("http.client.HTTPSConnection") as connection:
            response = connection.return_value.getresponse.return_value
            response.status = 302
            with self.assertRaisesRegex(ValueError, "HTTP 302"):
                Cloudflare("a"*32).issue(HOST)
            response.read.assert_not_called()
            connection.return_value.request.assert_called_once()

    def test_service_credential_endpoints(self):
        with patch("http.client.HTTPSConnection") as connection:
            transport = connection.return_value
            response = transport.getresponse.return_value
            response.status = 200
            response.read.side_effect = [
                b'{"success":true,"result":{"client_id":"synthetic"}}',
                b'{"success":true,"result":"synthetic-connector"}',
            ]
            api = Cloudflare("a"*32)
            self.assertEqual(api.issue(HOST)["client_id"], "synthetic")
            self.assertEqual(api.connector_token(UUID), "synthetic-connector")
            create, get = transport.request.call_args_list
            base = "/client/v4/accounts/" + api.account
            self.assertEqual(create.args, ("POST", base + "/access/service_tokens"))
            self.assertEqual(json.loads(create.kwargs["body"])["duration"], "8760h")
            self.assertEqual(get.args, ("GET", base + "/cfd_tunnel/" + UUID + "/token"))

    def test_plan_is_create_only(self):
        bootstrap.review(PLAN)
        for actions in (["delete"], ["update"], ["delete", "create"]):
            bad = json.loads(json.dumps(PLAN))
            bad["resource_changes"][0]["change"]["actions"] = actions
            with self.assertRaises(ValueError):
                bootstrap.review(bad)
        for bad in (dict(PLAN, complete=False), {"resource_changes": []}):
            with self.assertRaises(ValueError):
                bootstrap.review(bad)

    def test_uncertain_token_creation_never_reissues(self):
        bootstrap.STATE.mkdir(parents=True)
        self.api.issue.side_effect = ValueError("lost response")
        with self.assertRaisesRegex(ValueError, "lost response"):
            bootstrap.identity(self.api, self.config)
        with self.assertRaisesRegex(ValueError, "Incomplete"):
            bootstrap.identity(self.api, self.config)
        self.api.issue.assert_called_once()

    def test_cancel_resume_and_handoff(self):
        def terraform(*args, capture=False):
            if args[0] == "show":
                return json.dumps(PLAN).encode()
            if args[0] == "output":
                return json.dumps({"tunnel": {"value": UUID}, "audience": {"value": "c"*64}}).encode()

        log = io.StringIO()
        with patch("bootstrap.Cloudflare", return_value=self.api), patch("bootstrap.terraform", side_effect=terraform) as tf, \
                patch("builtins.input", side_effect=[HOST, "stop", HOST, HOST]), contextlib.redirect_stdout(log):
            with self.assertRaisesRegex(ValueError, "Plan cancelled"):
                bootstrap.bootstrap(True)
            self.assertNotIn("apply", [c.args[0] for c in tf.call_args_list])
            self.assertEqual(project.settings(), self.config)
            bootstrap.bootstrap(True)
            with self.assertRaisesRegex(ValueError, "fresh"):
                bootstrap.bootstrap(True)

        self.api.issue.assert_called_once_with(HOST)
        self.api.connector_token.assert_called_once_with(UUID)
        self.assertEqual([c.args[0] for c in tf.call_args_list].count("apply"), 1)
        show = [c for c in tf.call_args_list if c.args[0] == "show"][-1]
        apply = next(c for c in tf.call_args_list if c.args[0] == "apply")
        self.assertEqual(show.args[-1], apply.args[-1])
        config = project.settings()
        self.assertFalse(config["enabled"])
        self.assertEqual(config["edge"]["tunnel"], UUID)
        self.assertEqual(config["edge"]["audience"], "c"*64)
        deploy.configure(config, "test:1", {"demo": "test:2"})
        inputs = (deploy.STATE / "inputs.auto.tfvars.json").read_text()
        self.assertEqual(json.loads(inputs)["edge"], config["edge"])
        self.assertFalse(json.loads(inputs)["enabled"])
        client = bootstrap.INVITE / "client.json"
        tunnel = bootstrap.INVITE / "tunnel.json"
        self.assertEqual(json.loads(client.read_text())["AB_CLIENT_SECRET"], "dummy-access-secret")
        self.assertEqual(json.loads(tunnel.read_text())["stringData"]["token"], "dummy-tunnel-token")
        for path in (client, tunnel, bootstrap.RECEIPT, project.CONFIG):
            self.assertEqual(path.stat().st_mode & 0o777, 0o600)
        public = log.getvalue() + project.CONFIG.read_text() + str(tf.call_args_list) + inputs
        public += "".join(p.read_text() for p in bootstrap.STATE.glob("*.json"))
        for secret in ("dummy-access-secret", "dummy-tunnel-token", json.loads(client.read_text())["AB_TOKEN"]):
            self.assertNotIn(secret, public)
