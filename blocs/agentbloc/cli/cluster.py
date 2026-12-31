"""Create only the dedicated namespace and Agentbloc's two managed Secrets."""

import base64
import json
import secrets
import subprocess

from bootstrap import INVITE, STATE, save
from project import LABEL

OWNER = "agentbloc.io/installation"
IDENTITY = STATE / "installation.json"


def kubectl(*args: str, manifest: dict | None = None) -> dict:
    result = subprocess.run(
        ["k3s", "kubectl", *args, "-o", "json"],
        input=json.dumps(manifest).encode() if manifest else None,
        capture_output=True, timeout=30,
    )
    if result.returncode:
        raise ValueError("K3s request failed. Check cluster access and resource ownership.")
    return json.loads(result.stdout) if result.stdout.strip() else {}


def ensure(kind: str, name: str, owner: str, namespace: str = "", data: dict | None = None) -> None:
    scope = ["-n", namespace] if namespace else []
    metadata = {"name": name, "labels": {OWNER: owner}}
    desired = {"apiVersion": "v1", "kind": kind, "metadata": metadata}
    if namespace:
        metadata["namespace"] = namespace
        desired["data"] = data
    actual = kubectl(*scope, "get", kind, name, "--ignore-not-found")
    if not actual:
        actual = kubectl(*scope, "create", "-f", "-", manifest=desired)
    if actual["metadata"].get("labels", {}).get(OWNER) != owner:
        raise ValueError(f"Refusing unrelated {kind} {name}.")
    if data is not None and actual.get("data") != data:
        raise ValueError(f"Secret {name} differs. Reconcile manually before deployment.")


def check_available(namespace: str) -> None:
    if kubectl("get", "Namespace", namespace, "--ignore-not-found"):
        raise ValueError("Choose an unused namespace for the new gateway.")


def install(config: dict) -> None:
    namespace = config["namespace"]
    if not LABEL.fullmatch(namespace) or namespace == "default" or namespace.startswith("kube-"):
        raise ValueError("Choose a dedicated namespace.")
    if IDENTITY.is_symlink():
        raise ValueError("Refusing linked installation record.")
    target = {"namespace": namespace, "tunnel": config["edge"]["tunnel"]}
    if IDENTITY.exists():
        record = json.loads(IDENTITY.read_text())
        if record["target"] != target:
            raise ValueError("Installation target changed.")
        owner = record["owner"]
    else:
        owner = secrets.token_hex(16)
    credentials = {}
    for stem, key in (("tunnel", "token"), ("gateway", "CLIENT_SHA256")):
        path = INVITE / f"{stem}.json"
        if path.is_symlink():
            raise ValueError("Refusing linked Secret file.")
        source = json.loads(path.read_text())
        if source["metadata"]["namespace"] != namespace or not source["stringData"][key]:
            raise ValueError("Check generated Secret namespace and keys.")
        credentials[stem] = {key: base64.b64encode(source["stringData"][key].encode()).decode()}
    if input(f"Type {namespace} to create or verify this local K3s namespace and two Secrets: ") != namespace:
        raise ValueError("Cancelled before cluster changes.")
    if not IDENTITY.exists():
        save(IDENTITY, {"target": target, "owner": owner})
    ensure("Namespace", namespace, owner)
    for stem, data in credentials.items():
        ensure("Secret", f"agentbloc-{stem}", owner, namespace, data)
