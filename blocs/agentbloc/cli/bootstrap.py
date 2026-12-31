"""Bootstrap a fresh, disabled gateway. Existing deployments keep their own state."""

import copy
import fcntl
import json
import os
import re
import shutil
import subprocess
import tempfile
from pathlib import Path

from cloudflare_api import Cloudflare
from project import CONFIG, LABEL, PRIVATE, ROOT, invite, settings

STATE = PRIVATE / "bootstrap"
INVITE = PRIVATE / "invite"
RECEIPT = STATE / "identity.json"
RESOURCES = {"cloudflare_zero_trust_tunnel_cloudflared.gateway",
             "cloudflare_zero_trust_access_application.gateway"}


def validate(config: dict, *, allow_discovery: bool = False) -> None:
    edge = config["edge"]
    if config["enabled"] or edge["tunnel"] or edge["audience"] or (PRIVATE / "terraform").exists():
        raise ValueError("Bootstrap requires a fresh disabled project without a tunnel, audience or deploy state.")
    if not allow_discovery or any(edge[k] for k in ("account", "zone", "team")):
        if not all(re.fullmatch("[a-f0-9]{32}", edge[k]) for k in ("account", "zone")) or not LABEL.fullmatch(edge["team"]):
            raise ValueError("Set account, zone and team together or leave all three blank for discovery.")
    if len(edge["hostname"]) > 253 or edge["hostname"].count(".") < 2:
        raise ValueError("Set a dedicated subdomain in edge.hostname.")
    if any(p.is_symlink() for p in (CONFIG, PRIVATE, STATE, INVITE, RECEIPT)):
        raise ValueError("Refusing linked project or bootstrap paths.")
    if any(key.startswith(("TF_CLI_ARGS", "TF_VAR_", "TF_LOG")) or key in
           {"TF_WORKSPACE", "TF_DATA_DIR", "TF_REATTACH_PROVIDERS"} for key in os.environ):
        raise ValueError("Unset Terraform overrides and debug logging before bootstrap.")


def save(path: Path, data: dict) -> None:
    """Publish a complete private file in one rename."""
    content = json.dumps(data, indent=2) + "\n"
    output = tempfile.NamedTemporaryFile(mode="w", dir=path.parent, delete=False)
    pending = Path(output.name)
    try:
        with output:
            output.write(content)
        pending.replace(path)
    finally:
        pending.unlink(missing_ok=True)


def target_identity(config: dict) -> dict:
    target = {key: config["edge"][key] for key in ("account", "zone", "hostname", "team")}
    target["namespace"] = config["namespace"]
    return target


def identity(api: Cloudflare, config: dict) -> str:
    # Persist a marker before POST. A lost response requires manual reconciliation.
    target = target_identity(config)
    if RECEIPT.exists():
        saved = json.loads(RECEIPT.read_text())
        if saved["target"] != target:
            raise ValueError("Bootstrap target changed. Restore the original settings.")
        if not saved.get("token_id") or not all((INVITE / name).is_file() for name in ("client.json", "gateway.json")):
            raise ValueError("Incomplete credentials. Check and revoke any orphaned Access token before restarting.")
        return saved["token_id"]
    if INVITE.exists() or (STATE / "terraform.tfstate").exists():
        raise ValueError("Existing invitation or bootstrap state. Refusing to issue a new token.")
    save(RECEIPT, {"target": target})
    credentials = api.issue(target["hostname"])
    invite(config, credentials["client_id"], credentials["client_secret"])
    save(RECEIPT, {"target": target, "token_id": credentials["id"]})
    return credentials["id"]


def terraform(*args: str, capture: bool = False) -> bytes:
    return subprocess.run(["terraform", *args], cwd=STATE, check=True, capture_output=capture).stdout


def review(plan: dict) -> None:
    if plan.get("errored") or not plan.get("complete", True):
        raise ValueError("Incomplete bootstrap plan.")
    changes = plan["resource_changes"]
    if len(changes) != len(RESOURCES) or {item["address"] for item in changes} != RESOURCES:
        raise ValueError("Unexpected bootstrap resources.")
    for item in changes:
        if item["change"]["actions"] not in (["create"], ["no-op"]):
            raise ValueError("Bootstrap refuses to change or destroy existing resources.")


def provision(config: dict, api: Cloudflare) -> None:
    edge = config["edge"]
    host = edge["hostname"]
    api.check_hostname(edge["zone"], host, fresh=not (STATE / "terraform.tfstate").exists())
    for source in (ROOT / "bootstrap/cloudflare").glob("*.tf"):
        shutil.copyfile(source, STATE / source.name)
    terraform("init", "-input=false")
    terraform("validate")
    token_id = identity(api, config)
    save(STATE / "inputs.auto.tfvars.json", dict(account_id=edge["account"], hostname=host, service_token_id=token_id))
    with tempfile.TemporaryDirectory(dir=STATE.resolve()) as tmp:
        plan = str(Path(tmp) / "bootstrap.plan")
        terraform("plan", "-input=false", f"-out={plan}")
        review(json.loads(terraform("show", "-json", plan, capture=True)))
        if input(f"Type {host} to apply this Cloudflare plan: ") != host:
            raise ValueError("Plan cancelled. The Access token remains issued. Resume here or revoke it.")
        terraform("apply", "-input=false", plan)
    outputs = json.loads(terraform("output", "-json", capture=True))
    tunnel = outputs["tunnel"]["value"]
    audience = outputs["audience"]["value"]
    if not re.fullmatch("[a-f0-9]{64}", audience):
        raise ValueError("Invalid Access audience.")
    connector = api.connector_token(tunnel)
    save(INVITE / "tunnel.json", {
        "apiVersion": "v1", "kind": "Secret",
        "metadata": {"namespace": config["namespace"], "name": "agentbloc-tunnel"},
        "stringData": {"token": connector},
    })
    if settings() != config:
        raise ValueError("Configuration changed during setup. Restore it before retrying.")
    receipt = json.loads(RECEIPT.read_text())
    receipt.update(tunnel=tunnel, audience=audience)
    save(RECEIPT, receipt)
    edge.update(tunnel=tunnel, audience=audience)
    save(CONFIG, config)
    print("Access and tunnel prepared. Install gateway.json and tunnel.json as Secrets in the dedicated namespace.")
    print("Review agentbloc deploy next. DNS and ingress are not active yet.")


def bootstrap(apply: bool) -> None:
    config = settings()
    validate(config, allow_discovery=True)
    host = config["edge"]["hostname"]
    print(f"Cloudflare bootstrap for {host} in namespace {config['namespace']}.")
    print("Issue or reuse a one-year service token, create a dedicated tunnel and a token-only Access app.")
    print("If you stop after token issuance, resume in this directory or revoke the token in Cloudflare.")
    print("Write private client and Kubernetes Secret files locally. No DNS or cluster changes.")
    if not apply:
        print("Offline preview only. Use agentbloc bootstrap --apply for operator confirmation.")
        return
    original = copy.deepcopy(config)
    if not config["edge"]["account"]:
        config["edge"].update(Cloudflare().discover(host))
        validate(config)
        print(f"Found team {config['edge']['team']} and zone ending in {config['edge']['zone'][-6:]}.")
    if input(f"Type {host} to authorize service token issuance before Terraform review: ") != host:
        raise ValueError("Cancelled before bootstrap.")
    STATE.mkdir(mode=0o700, parents=True, exist_ok=True)
    with (STATE / "bootstrap.lock").open("a") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        if settings() != original:
            raise ValueError("Configuration changed. Review it again.")
        if original != config:
            save(CONFIG, config)
        provision(config, Cloudflare(config["edge"]["account"]))
