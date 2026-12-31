"""Rotate the Access client secret for a bootstrap-managed gateway."""

import fcntl
import json
import re
from datetime import datetime, timedelta, timezone

from bootstrap import INVITE, RECEIPT, STATE, save, target_identity
from cloudflare_api import Cloudflare
from project import CONFIG, PRIVATE, settings

CLIENT = INVITE / "client.json"
PENDING = STATE / "rotation.pending"


def rotate(apply: bool, grace_minutes: int) -> None:
    if not 0 <= grace_minutes <= 60:
        raise ValueError("Use a grace period from 0 to 60 minutes.")
    if any(p.is_symlink() for p in (CONFIG, PRIVATE, STATE, RECEIPT, INVITE, CLIENT, PENDING)):
        raise ValueError("Refusing linked credential paths.")
    config = settings()
    edge = config["edge"]
    host = edge["hostname"]
    if not RECEIPT.is_file() or not CLIENT.is_file():
        raise ValueError("Rotation requires a completed Agentbloc bootstrap.")
    receipt = json.loads(RECEIPT.read_text())
    target = target_identity(config)
    if receipt["target"] != target or not edge["audience"] or not edge["tunnel"]:
        raise ValueError("Bootstrap identity mismatch.")
    token = receipt["token_id"]
    if not re.fullmatch("[a-f0-9]{32}", edge["account"]) or not re.fullmatch(
        r"[a-f0-9]{8}(-[a-f0-9]{4}){3}-[a-f0-9]{12}", token
    ):
        raise ValueError("Invalid bootstrap identity.")
    print(f"Rotate only the Access client secret for {host}. Old secret grace period: {grace_minutes} minutes.")
    print("Update authorized clients securely before the grace period ends. Token expiration does not change here.")
    if not apply:
        return
    with (STATE / "bootstrap.lock").open("a") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        if PENDING.exists():
            raise ValueError("Previous rotation incomplete. Reconcile with Cloudflare before retrying.")
        client = json.loads(CLIENT.read_text())
        if client["AB_HOST"] != host or settings() != config:
            raise ValueError("Client or project target changed.")
        api = Cloudflare(edge["account"])
        path = f"/accounts/{edge['account']}/access/service_tokens/{token}"
        remote = api.request(path)
        if remote["id"] != token or remote["client_id"] != client["AB_CLIENT_ID"]:
            raise ValueError("Cloudflare service identity mismatch.")
        if input(f"Type {host} to rotate this Access secret: ") != host:
            raise ValueError("Cancelled before rotation.")
        body = {}
        if grace_minutes:
            until = datetime.now(timezone.utc) + timedelta(minutes=grace_minutes)
            body["previous_client_secret_expires_at"] = until.isoformat(timespec="seconds").replace("+00:00", "Z")
        save(PENDING, {"token_id": token})
        updated = api.request(path + "/rotate", body)
        if updated["id"] != token or updated["client_id"] != client["AB_CLIENT_ID"] or not updated["client_secret"]:
            raise ValueError("Unexpected rotation response. Check Cloudflare.")
        client["AB_CLIENT_SECRET"] = updated["client_secret"]
        save(CLIENT, client)
        PENDING.unlink()
        print("Private client.json updated. No credential was sent to any client.")
