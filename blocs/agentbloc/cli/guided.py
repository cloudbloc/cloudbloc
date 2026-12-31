"""Local status and the guided deployment path used by Cloudbloc."""

import json
import shutil
from pathlib import Path

import bootstrap
import cluster
from deploy import deploy
from project import CONFIG, PRIVATE, adapters, settings
from rotation import PENDING

DISABLED_ROLLOUT = bootstrap.STATE / "disabled-rollout.json"


def status() -> dict:
    config = settings()
    edge = config["edge"]
    paths = adapters() if any(Path("adapters").iterdir()) else []
    if any(p.is_symlink() for p in (CONFIG, PRIVATE, bootstrap.STATE, bootstrap.INVITE, bootstrap.RECEIPT)):
        raise ValueError("Refusing linked setup paths.")
    if PENDING.exists():
        step = "review_interrupted_rotation"
    elif not paths:
        step = "add_adapter"
    elif not edge["tunnel"] and not edge["audience"]:
        bootstrap.validate(config, allow_discovery=True)
        step = "resume_bootstrap" if bootstrap.RECEIPT.exists() else "bootstrap"
    elif not all(edge.values()) or not bootstrap.RECEIPT.is_file():
        step = "review_external_setup"
    elif not matches_receipt(config):
        step = "review_target_mismatch"
    elif config["enabled"] and not disabled_rollout_completed(config):
        step = "review_missing_disabled_rollout"
    elif not cluster.IDENTITY.is_file():
        step = "install_secrets"
    else:
        step = "verify_and_deploy"
    return {
        "target": "agentbloc", "hostname": edge["hostname"], "namespace": config["namespace"],
        "enabled": config["enabled"], "adapters": [p.name for p in paths],
        "next_step": step, "verified_live": False,
        "requires_operator": step != "add_adapter",
        "suggested_command": next_command(step),
    }


def next_command(step: str) -> list[str] | None:
    if step.startswith("review_"):
        return None
    if step == "add_adapter":
        return ["cloudbloc", "adapter", "add", "inventory", "--typed"]
    return ["cloudbloc", "deploy", "agentbloc"]


def disabled_rollout_completed(config: dict) -> bool:
    if DISABLED_ROLLOUT.is_symlink() or not DISABLED_ROLLOUT.is_file() or not cluster.IDENTITY.is_file():
        return False
    record = json.loads(DISABLED_ROLLOUT.read_text())
    return record == {"tunnel": config["edge"]["tunnel"], "installation": json.loads(cluster.IDENTITY.read_text())}


def matches_receipt(config: dict) -> bool:
    receipt = json.loads(bootstrap.RECEIPT.read_text())
    edge = config["edge"]
    return (receipt["target"] == bootstrap.target_identity(config)
            and receipt.get("tunnel") == edge["tunnel"]
            and receipt.get("audience") == edge["audience"])


def inspect(machine: bool) -> None:
    data = status()
    if machine:
        print(json.dumps(data, sort_keys=True))
        return
    print(f"Agentbloc on local K3s: {data['hostname']} / {data['namespace']}")
    print(f"Adapters: {', '.join(data['adapters']) or 'none'}. Enabled: {data['enabled']}.")
    print(f"Next step: {data['next_step']}. Offline intent only. No live checks.")
    if data["next_step"] in ("bootstrap", "resume_bootstrap"):
        print("Discover Cloudflare settings if needed. Issue a service token and provision Access and a tunnel.")
    print("Deployment verifies a dedicated namespace and two Secrets, then reviews DNS, ingress and the workload.")


def onboard() -> None:
    step = status()["next_step"]
    if step == "add_adapter":
        raise ValueError("Run cloudbloc adapter add NAME first.")
    if step.startswith("review_"):
        raise ValueError(f"Manual review required: {step}.")
    for command in ("k3s", "terraform", "docker"):
        if not shutil.which(command):
            raise ValueError(f"Install {command} before onboarding.")
    if step == "bootstrap":
        cluster.check_available(settings()["namespace"])
    if step in ("bootstrap", "resume_bootstrap"):
        bootstrap.bootstrap(True)
    config = settings()
    if not matches_receipt(config):
        raise ValueError("Gateway settings differ from bootstrap. Check the target before deploying.")
    if config["enabled"] and not disabled_rollout_completed(config):
        raise ValueError("Start with enabled false.")
    cluster.install(config)
    deploy(True, expected=config)
    if not config["enabled"]:
        bootstrap.save(DISABLED_ROLLOUT, {
            "tunnel": config["edge"]["tunnel"], "installation": json.loads(cluster.IDENTITY.read_text()),
        })
        print("Disabled rollout complete. Verify Access and denial before setting enabled to true.")
