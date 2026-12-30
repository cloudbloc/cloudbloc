"""Render standalone Terraform and apply only a reviewed, non-destructive plan."""

import json
import os
import subprocess
import tempfile
from dataclasses import asdict
from pathlib import Path

from project import ROOT, Workload, workspace


def preview(app: Workload, cloud: dict) -> str:
    """Describe the supported topology without Terraform, credentials or state."""
    apis = "enable Run and IAM" if cloud["manage_project_services"] else "require Run and IAM"
    return "\n".join([
        "Offline preview only. Live state, permissions, region and image availability are unchecked.",
        f"Cloud Run service {app.app_name} in {cloud['project_id']} / {cloud['region']}",
        f"Image {app.image}",
        f"HTTP startup probe on port {app.container_port} at {app.health_path}",
        f"Runtime account {app.app_name}-run. Project APIs — {apis}.",
        "Internal ingress, no public invoker grant, deletion protection enabled.",
        "Stateless only. Local files do not persist. Terraform state stays in .cloudbloc/gcp.",
        "Scaling target 0–2 instances per revision, 1 CPU and 512 MiB each.",
        "Cost unknown. Budget for requests, compute, logs and network traffic.",
        "Run plan without --offline to check actual changes before deployment.",
    ])


def render(app: Workload, cloud: dict) -> Path:
    target = workspace() / "gcp"
    module = target / "appbloc"
    module.mkdir(parents=True, exist_ok=True)
    example = ROOT / "examples/gcp/appbloc/cloud-run"
    sources = ROOT / "blocs/appbloc/terraform/cloud-run"
    inputs = target / "workload.auto.tfvars.json"
    if inputs.exists():
        previous = json.loads(inputs.read_text())
        identity = {**cloud, "app_name": app.app_name}
        if any(previous[k] != v for k, v in identity.items()):
            raise ValueError("Project, region, API ownership or name changed. Use a separate project directory.")
    for file in example.glob("*.tf"):
        content = file.read_text().replace("../../../../blocs/appbloc/terraform/cloud-run", "./appbloc")
        (target / file.name).write_text(content)
    for file in sources.glob("*.tf"):
        (module / file.name).write_text(file.read_text())
    inputs.write_text(json.dumps({**asdict(app), **cloud}, indent=2))
    return target


def review(plan: dict) -> None:
    if plan.get("errored") or not plan.get("complete", True):
        raise ValueError("Incomplete Terraform plan.")
    for resource in plan["resource_changes"]:
        actions = resource["change"]["actions"]
        if actions not in (["create"], ["update"], ["no-op"], ["read"]):
            raise ValueError(f"Refusing destructive or unknown change at {resource['address']}.")


def run(action: str, app: Workload, cloud: dict) -> None:
    if action == "down":
        raise ValueError("Cloud destruction is not supported. Use Terraform after reviewing state.")
    target = render(app, cloud)
    print(f"Internal Cloud Run in {cloud['project_id']} / {cloud['region']} with 0–2 instances.")
    print("Usage, logs and networking can incur charges. State is local to", target)
    if action == "render":
        return
    if any(k.startswith("TF_CLI_ARGS") or k in {"TF_DATA_DIR", "TF_WORKSPACE"} for k in os.environ):
        raise ValueError("Unset Terraform command, data directory and workspace overrides first.")
    terraform = ["terraform", f"-chdir={target}"]
    subprocess.run([*terraform, "init", "-input=false"], check=True)
    # Separate concurrent reviews and remove the sensitive plan on every exit.
    with tempfile.TemporaryDirectory(dir=target.resolve()) as directory:
        plan = Path(directory) / "review.tfplan"
        result = subprocess.run([
            *terraform, "plan", "-input=false", "-detailed-exitcode", f"-out={plan}",
        ])
        if result.returncode == 0:
            return
        if result.returncode != 2:
            raise RuntimeError("Terraform plan failed.")
        review(json.loads(subprocess.check_output([*terraform, "show", "-json", str(plan)])))
        if action == "plan":
            return
        if input("Type the project ID to apply this plan and accept usage charges: ") != cloud["project_id"]:
            raise ValueError("Cancelled before apply.")
        subprocess.run([*terraform, "apply", "-input=false", str(plan)], check=True)
