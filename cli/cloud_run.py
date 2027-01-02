"""Render standalone Terraform and apply only a reviewed, non-destructive plan."""

import json
import os
import subprocess
import tempfile
from dataclasses import asdict
from pathlib import Path

import configuration
import lockfile
import preflight
import project
import rendering
from customization.source import Service
from project import WORK, SourceApp, Workload, workspace
from promotion import Options
from targets import CLOUD_RUN


def state_prefix(app: Workload | SourceApp, cloud: dict) -> str:
    return f"cloudbloc/{cloud['project_id']}/{cloud['region']}/{app.app_name}"


def preview(
    app: Workload | SourceApp, cloud: dict, options: Options, *,
    work: Path, machine: bool, service: Service | None = None,
) -> str:
    """Inspect intent and existing workspace metadata without contacting providers."""
    service = service or lockfile.service()
    bucket = options.state_bucket
    check_target(app, cloud, bucket, work=work)
    location = f"gs://{bucket}/{state_prefix(app, cloud)}" if bucket else str(work / "gcp")
    issues = preflight.warnings(app, cloud["region"], options.repository)
    usage = options.usage
    cost = usage.check(cloud["region"], app.memory_mib) if usage else None
    if machine:
        return json.dumps({
            "schema": 1,
            "runtime": "cloud-run",
            "service": service.describe(),
            "verified_live": False,
            "workload": asdict(app),
            "target": cloud,
            "repository": options.repository,
            "state": location,
            "ingress": "internal",
            "public_invoker_grant": False,
            "deletion_protection": True,
            "persistent_storage": False,
            "health_verified": False,
            "resource_changes": None,
            "usage": asdict(usage) if usage else None,
            "estimated_monthly_usd": str(usage.estimate(cloud["region"], app.memory_mib)) if usage else None,
            "cost_summary": cost,
            "warnings": issues,
        }, sort_keys=True, indent=2)
    apis = "enable Run and IAM" if cloud["manage_project_services"] else "require Run and IAM"
    account = cloud.get("runtime_service_account")
    identity = f"Existing runtime account {account['email']}" if account else f"Runtime account {app.app_name}-run"
    return "\n".join([
        "Offline preview only. Live state, permissions, region and image availability are unchecked.",
        f"Cloud Run service {app.app_name} in {cloud['project_id']} / {cloud['region']}",
        f"Image {app.image}" if isinstance(app, Workload) else "Image from last healthy local release (unchecked).",
        f"HTTP startup probe on port {app.container_port} at {app.health_path} (endpoint unverified)",
        f"{identity}. Project APIs — {apis}.",
        f"Service source: {service.describe()['source']} (settings: {service.edits or {}})",
        "Internal ingress, no public invoker grant, deletion protection enabled.",
        "Stateless only. Local files do not persist.",
        f"Terraform state in {location}",
        f"Scaling target 0–2 instances per revision, 1 CPU and {app.memory_mib} MiB each.",
        cost or "Cost unknown. Budget for requests, compute, logs and network traffic.",
        *(f"Warning: {message}" for message in issues.values()),
        "Run plan without --offline to check actual changes before deployment.",
    ])


def check_target(app: Workload | SourceApp, cloud: dict, bucket: str | None, *, work: Path = WORK) -> str | None:
    """Preserve the original backend and target identity across repeated runs."""
    target = work / "gcp"
    if work.is_symlink() or target.is_symlink():
        raise ValueError("Refusing a linked Terraform workspace.")
    backend = target / "backend.tf.json"
    inputs = target / "workload.auto.tfvars.json"
    if any(p.is_symlink() for folder in (target, target / "appbloc") for p in folder.glob("*")):
        raise ValueError("Refusing linked Terraform files.")
    if target.exists() and any(target.iterdir()) and not inputs.exists():
        raise ValueError("Restore missing cloud workspace inputs before continuing.")
    if bucket:
        prefix = state_prefix(app, cloud)
        desired = json.dumps({"terraform": {"backend": {"gcs": {"bucket": bucket, "prefix": prefix}}}}, indent=2)
    else:
        desired = None
    if backend.exists():
        if backend.read_text() != desired:
            raise ValueError("Backend changed. Review and migrate state manually first.")
    elif target.exists() and any(target.iterdir()) and bucket:
        raise ValueError("Existing workspace. Review and migrate local state before selecting GCS.")
    elif (target / ".terraform/terraform.tfstate").exists():
        raise ValueError("Missing backend configuration. Restore it before continuing.")
    if inputs.exists():
        previous = json.loads(inputs.read_text())
        if previous.get("runtime_service_account") != cloud.get("runtime_service_account"):
            raise ValueError("Runtime identity changed. Review account ownership and migrate separately.")
        identity = {**cloud, "app_name": app.app_name}
        if any(previous[k] != v for k, v in identity.items()):
            raise ValueError("Project, region, API ownership or name changed. Use a separate project directory.")
    return desired


def render(
    app: Workload, cloud: dict, bucket: str | None = None, *,
    work: Path = WORK, service: Service | None = None,
) -> Path:
    service = service or lockfile.service()
    backend = check_target(app, cloud, bucket, work=work)
    workspace()
    target = work / "gcp"
    rendering.install(target, app, cloud, backend, service.content)
    return target


def review(plan: dict) -> None:
    if plan.get("errored") or not plan.get("complete", True):
        raise ValueError("Incomplete Terraform plan.")
    for resource in plan["resource_changes"]:
        actions = resource["change"]["actions"]
        if actions not in (["create"], ["update"], ["no-op"], ["read"]):
            raise ValueError(f"Refusing destructive or unknown change at {resource['address']}.")


def approval_inputs(target: Path) -> dict:
    """Bind a custom deployment to its inputs and provider selection."""
    lockfile.enforce()
    files = rendering.existing(target)
    for path in (project.CONFIG, configuration.OVERRIDE, lockfile.LOCK, CLOUD_RUN.override,
                 target / ".terraform.lock.hcl", target / ".terraform/terraform.tfstate"):
        if path.is_symlink():
            raise ValueError(f"Refusing linked approval input {path}.")
        if path.exists():
            files[str(path)] = path.read_bytes()
    return rendering.hashes(files)


def run(
    action: str, app: Workload, cloud: dict, bucket: str | None = None, *,
    work: Path = WORK, service: Service | None = None,
) -> None:
    if action not in {"render", "plan", "deploy"}:
        raise ValueError("Cloud destruction is not supported. Use Terraform after reviewing state.")
    service = service or lockfile.service()
    custom = service.edits is not None
    if custom and lockfile.service() != service:
        raise ValueError("Service changed before render.")
    target = render(app, cloud, bucket, work=work, service=service)
    print(f"Internal Cloud Run in {cloud['project_id']} / {cloud['region']} with 0–2 instances.")
    location = f"gs://{bucket}/{state_prefix(app, cloud)}" if bucket else target
    print("Usage, logs and networking can incur charges. State location:", location)
    if action == "render":
        return
    if any(k.startswith("TF_CLI_ARGS") or k in {"TF_DATA_DIR", "TF_WORKSPACE"} for k in os.environ):
        raise ValueError("Unset Terraform command, data directory and workspace overrides first.")
    terraform = ["terraform", f"-chdir={target}"]
    subprocess.run([*terraform, "init", "-input=false"], check=True)
    approved = approval_inputs(target) if custom else None
    # Separate concurrent reviews and remove the sensitive plan on every exit.
    with tempfile.TemporaryDirectory(dir=target.resolve()) as directory:
        plan = Path(directory) / "review.tfplan"
        result = subprocess.run([
            *terraform, "plan", "-input=false", "-detailed-exitcode", f"-out={plan}",
        ])
        if result.returncode == 0 and not custom:
            return
        if result.returncode not in (0, 2):
            raise RuntimeError("Terraform plan failed.")
        plan_digest = rendering.digest(plan.read_bytes()) if custom else None
        saved = json.loads(subprocess.check_output([*terraform, "show", "-json", str(plan)]))
        review(saved)
        if custom:
            from customization import service_plan

            service_plan.review(saved, app, cloud, service.edits)
        if action == "plan" or result.returncode == 0:
            return
        if input("Type the project ID to apply this plan and accept usage charges: ") != cloud["project_id"]:
            raise ValueError("Cancelled before apply.")
        if custom and (approval_inputs(target) != approved or lockfile.service() != service
                       or rendering.digest(plan.read_bytes()) != plan_digest):
            raise ValueError("Review changed. Run cloudbloc plan again.")
        subprocess.run([*terraform, "apply", "-input=false", str(plan)], check=True)
