import json
import os
import runpy
import threading
from http.server import ThreadingHTTPServer
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import project
import deployment
import detection
import local
from build import build_image

CLI = project.ROOT / "cli/cloudbloc"
SAMPLE = project.ROOT / "examples/appbloc/python"


class SourceTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.addCleanup(os.chdir, Path.cwd())
        os.chdir(shutil.copytree(SAMPLE, Path(tmp.name) / "My App"))
        env = patch.dict(os.environ, DOCKER_HOST="unix:///var/run/docker.sock")
        env.start()
        self.addCleanup(env.stop)
        self.app = detection.detect(None, None, "/healthz")

    def test_three_command_registration_and_offline_preview(self):
        subprocess.run([CLI, "init"], check=True)
        subprocess.run([CLI, "add", "appbloc"], check=True)
        output = json.loads(subprocess.check_output([CLI, "plan"]))
        self.assertEqual(output["app"]["app_name"], "my-app")
        self.assertEqual(output["app"]["container_port"], 8080)
        self.assertEqual(output["bind"], "127.0.0.1")
        for args in (["deploy", "--project", "demo-project"], ["add", "appbloc"], ["init"]):
            result = subprocess.run([CLI, *args], capture_output=True)
            self.assertNotEqual(result.returncode, 0)
        self.assertFalse(project.WORK.exists())

    def test_port_detection(self):
        self.assertEqual(detection.exposed_port("FROM x\nEXPOSE 22\nFROM y\nexpose 80/tcp 53/udp"), 80)
        self.assertEqual(detection.exposed_port("FROM x"), 8080)
        for expose in ("8080 9090", "$PORT"):
            Path("Dockerfile").write_text(f"EXPOSE {expose}")
            with self.assertRaisesRegex(ValueError, "--port"):
                detection.detect(None, None, "/")
            self.assertEqual(detection.detect(None, 8081, "/").container_port, 8081)

    def test_missing_or_linked_dockerfile(self):
        Path("Dockerfile").unlink()
        with self.assertRaises(ValueError):
            detection.detect(None, None, "/")
        Path("Dockerfile").symlink_to("server.py")
        with self.assertRaises(ValueError):
            build_image()

    @patch("build.subprocess.run")
    def test_build_exclusions_and_image_tag(self, run):
        def docker(args, check):
            if args[1] == "build":
                files = {p.name for p in Path(args[-1]).iterdir()}
                self.assertEqual(files, {"Dockerfile", "server.py", ".dockerignore", "overrides"})
                self.assertEqual([p.name for p in (Path(args[-1]) / "overrides").iterdir()], ["other"])
                Path(args[args.index("--iidfile") + 1]).write_text("sha256:" + "a" * 64)

        for name in (".dockerignore", ".env", ".env.local", "credentials.json", "id.key", "main.tfstate"):
            Path(name).touch()
        (project.workspace() / "secret").touch()
        for directory in (".agentbloc", "cloudbloc-agentbloc"):
            Path(directory).mkdir()
            (Path(directory) / "client.json").write_text("synthetic")
        Path("agentbloc.json").touch()
        Path("overrides").mkdir()
        Path("overrides/appbloc.json").write_text("{}")
        Path("overrides/other").touch()
        Path("overrides/appbloc/cloud-run").mkdir(parents=True)
        Path("overrides/appbloc/cloud-run/service.tf").write_text("private")
        Path("Dockerfile").write_text("FROM scratch\nCOPY . /app\n")
        run.side_effect = docker
        tag = build_image()
        self.assertEqual(tag, "cloudbloc-local:" + "a" * 64)
        self.assertEqual(run.call_args.args[0][1:3], ["image", "tag"])

    @patch("doctor.check")
    @patch("doctor.probe", return_value="unix:///var/run/docker.sock")
    @patch("deployment.build_image")
    @patch("local.subprocess.run")
    @patch("local.wait_ready")
    def test_health_failure_restores_previous_image_and_port(self, ready, run, build, probe, check):
        first, second = ["cloudbloc-local:" + letter * 64 for letter in "ab"]
        build.side_effect = [first, second, subprocess.CalledProcessError(1, "build")]
        ready.side_effect = [None, RuntimeError("unhealthy"), None]
        deployment.run("deploy", self.app, 8080)
        with self.assertRaisesRegex(RuntimeError, "Restored"):
            deployment.run("deploy", self.app, 8081)
        ready.assert_called_with(8080, "/healthz")
        spec = json.loads((project.WORK / "compose.json").read_text())["services"]["web"]
        self.assertEqual(spec["image"], first)
        self.assertEqual(spec["pull_policy"], "never")
        self.assertEqual(spec["ports"], ["127.0.0.1:8080:8080"])
        with self.assertRaises(subprocess.CalledProcessError):
            deployment.run("deploy", self.app, 8081)
        self.assertEqual(run.call_count, 3)
        deployment.run("down", self.app, 8080)
        self.assertFalse((project.WORK / "source-release.json").exists())

    @patch("doctor.check")
    @patch("doctor.probe", return_value="ssh://remote")
    @patch("deployment.build_image")
    def test_remote_context_rejected_before_build(self, build, probe, check):
        with self.assertRaisesRegex(ValueError, "local Docker"):
            deployment.run("deploy", self.app, 8080)
        build.assert_not_called()

    def test_cli_with_fake_docker_and_real_sample_http(self):
        # Exercise the CLI boundary without access to a Docker daemon.
        tools = Path.cwd().parent / "bin"
        tools.mkdir()
        docker = tools / "docker"
        docker.write_text("""#!/usr/bin/env python3
import sys
from pathlib import Path
args = sys.argv[1:]
if args == ["compose", "up", "--help"]:
    print("--wait --wait-timeout")
elif args[0] == "context":
    print("unix:///var/run/docker.sock")
elif args[0] == "build":
    assert (Path(args[-1]) / "server.py").is_file()
    Path(args[args.index("--iidfile") + 1]).write_text("sha256:" + "c"*64)
elif args[0] == "compose":
    assert args[5] in ("down", "up")
elif args[0] not in ("info", "image"):
    sys.exit(2)
""")
        docker.chmod(0o700)
        handler = runpy.run_path("server.py")["Handler"]
        with ThreadingHTTPServer(("127.0.0.1", 0), handler) as server:
            thread = threading.Thread(target=server.serve_forever, daemon=True)
            thread.start()
            try:
                env = dict(os.environ, PATH=f"{tools}:{os.environ['PATH']}")
                port = str(server.server_port)
                with patch("local.time") as clock:
                    clock.monotonic.side_effect = [0, 1, 61]
                    with self.assertRaisesRegex(RuntimeError, "Health check failed"):
                        local.wait_ready(server.server_port, "/missing")
                for args in (["init"], ["add", "appbloc", "--health", "/healthz"],
                             ["deploy", "--local-port", port], ["down"]):
                    output = subprocess.check_output([CLI, *args], env=env, text=True, timeout=12)
                    if args[0] == "deploy":
                        self.assertIn(f"http://127.0.0.1:{port}", output)
                        if shutil.which("docker"):
                            subprocess.run(["docker", "compose", "-f", ".cloudbloc/compose.json",
                                            "config", "-q"], check=True)
            finally:
                server.shutdown()
                thread.join()
