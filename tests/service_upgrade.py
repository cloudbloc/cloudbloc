"""Rehearse a Cloud Run upgrade using only Terraform's mock provider and a local plugin mirror."""

import json
import os
import subprocess
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "cli"))
import project
import rendering
import service_plan

APP = project.Workload("demo", project.DEMO, 80)
CLOUD = project.cloud_settings("example-project", "us-central1", True)
FIXTURE = """
mock_provider "google" {
  mock_resource "google_service_account" {
    defaults = { email = "demo-run@example-project.iam.gserviceaccount.com" }
  }
}
variables {
  project_id = "example-project"
  region = "us-central1"
  app_name = "demo"
  container_port = 80
  health_path = "/"
  image = "%s"
  manage_project_services = true
}
""" % APP.image


def prepare(root: Path) -> None:
    fixture = FIXTURE
    original = rendering.SERVICE.read_bytes()
    for name in ("legacy", "split", "copy", "edit"):
        service = original
        if name == "edit":
            service = original.replace(b"  template {", b'  template {\n    timeout = "60s"')
        files = rendering.sources(service)
        # The test root injects the mock instead of configuring a real Google client.
        files["providers.tf"] = files["appbloc/versions.tf"]
        if name == "legacy":
            files["appbloc/main.tf"] += b"\n" + files.pop("appbloc/service.tf")
        for relative, data in files.items():
            path = root / name / relative
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(data)
        command = "apply" if name == "legacy" else "plan"
        fixture += f'''
run "{name}" {{
  command = {command}
  state_key = "upgrade"
  module {{ source = "./{name}" }}
}}
'''
    (root / "upgrade.tftest.hcl").write_text(fixture)


def verify(name: str, plan: dict) -> None:
    settings = {"timeout": "60s"} if name == "edit" else {}
    service_plan.review(plan, APP, CLOUD, settings)
    for resource in plan["resource_changes"]:
        change = resource["change"]
        if name == "edit" and resource["address"] == service_plan.SERVICE:
            assert change["actions"] == ["update"]
            before = change["before"]
            before["template"][0]["timeout"] = "60s"
            assert before == change["after"], "Unexpected service change beyond timeout"
        else:
            assert change["actions"] == ["no-op"], (name, resource["address"])
    print(f"{name}: " + ("only timeout changed" if settings else "no changes"))


def main(mirror: Path) -> None:
    with tempfile.TemporaryDirectory() as directory:
        root = Path(directory)
        prepare(root)
        environment = dict(PATH=os.environ["PATH"], HOME=directory, CHECKPOINT_DISABLE="1",
                           GOOGLE_APPLICATION_CREDENTIALS=str(root / "absent"), GCE_METADATA_HOST="127.0.0.1:1")
        subprocess.run(["terraform", "init", "-backend=false", "-input=false", f"-plugin-dir={mirror.resolve()}"],
                       cwd=root, env=environment, check=True, stdout=subprocess.DEVNULL)
        result = subprocess.run(["terraform", "test", "-json", "-verbose"], cwd=root, env=environment,
                                text=True, stdout=subprocess.PIPE)
        seen = set()
        for line in result.stdout.splitlines():
            event = json.loads(line)
            if event["type"] == "diagnostic":
                print(event["diagnostic"]["summary"], event["diagnostic"]["detail"])
            if event["type"] == "test_plan":
                name = event["@testrun"]
                verify(name, event["test_plan"])
                seen.add(name)
        result.check_returncode()
        assert seen == {"split", "copy", "edit"}, seen


if __name__ == "__main__":
    main(Path(sys.argv[1]))
