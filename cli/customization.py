"""Select one project-owned service while retaining the upstream Terraform root."""

import re
from dataclasses import dataclass
from pathlib import Path

import rendering
import service_contract

TARGET = "appbloc/cloud-run"
FILE = Path("overrides") / TARGET / "service.tf"


def check_path() -> None:
    for path in (*FILE.parents, FILE):
        if path.is_symlink():
            raise ValueError(f"Refusing linked customization path: {path}")
    if FILE.parent.is_dir() and any(entry != FILE for entry in FILE.parent.iterdir()):
        raise ValueError(f"Only {FILE} is supported in this customization directory.")
    if FILE.exists() and not FILE.is_file():
        raise ValueError(f"Expected a regular file at {FILE}.")


def snapshot(content: bytes, revision: str) -> dict:
    return {
        "target": TARGET,
        "contract": 1,
        "path": str(FILE),
        "revision": revision,
        "sha256": rendering.digest(content),
        "base": content.decode(),
        "active": True,
    }


def valid(record: dict) -> bool:
    if not isinstance(record, dict) or not isinstance(record.get("base"), str):
        return False
    expected = snapshot(record["base"].encode(), record["revision"])
    if "reviewed_sha256" in record:
        if not re.fullmatch("[a-f0-9]{64}", record["reviewed_sha256"]):
            return False
        expected["reviewed_sha256"] = record["reviewed_sha256"]
    return (
        type(record["active"]) is bool
        and re.fullmatch("[a-f0-9]{64}", record["revision"]) is not None
        and type(record["contract"]) is int
        and record == {**expected, "active": record["active"]}
    )


@dataclass(frozen=True)
class Service:
    content: bytes
    edits: dict | None = None

    def describe(self) -> dict:
        return {
            "target": TARGET,
            "source": str(FILE) if self.edits is not None else "upstream",
            "sha256": rendering.digest(self.content),
            "customized": self.edits is not None,
            "settings": self.edits or {},
            "editable": ["labels", "template.timeout", "template.max_instance_request_concurrency"],
            "edit_command": None if self.edits is not None else "cloudbloc customize appbloc --target cloud-run",
        }


def resolve(record: dict | None) -> Service:
    upstream = rendering.SERVICE.read_bytes()
    check_path()
    if record is None and FILE.exists():
        raise ValueError(f"Unregistered {FILE}. Restore its cloudbloc.lock before continuing.")
    if not record or not record["active"]:
        return Service(upstream)
    if record["sha256"] != rendering.digest(upstream):
        raise ValueError("Upstream service changed. Run cloudbloc upgrade --plan.")
    if not FILE.is_file():
        raise ValueError(f"Restore {FILE} or use customize appbloc --target cloud-run --reset.")
    custom = FILE.read_bytes()
    return Service(custom, service_contract.validate(upstream.decode(), custom.decode()))


def select(record: dict | None, revision: str, *, reset: bool) -> dict:
    check_path()
    if reset:
        if not record or not record["active"]:
            raise ValueError("There is no active service override.")
        return {**record, "active": False}
    if record and record["active"]:
        raise ValueError(f"Already customized. Edit {FILE}.")
    if record and FILE.exists():
        # Reopen against the original base. If upstream moved while inactive,
        # resolve() still blocks use until the three-way review is accepted.
        service_contract.validate(record["base"], FILE.read_text())
        return {**record, "active": True}

    upstream = rendering.SERVICE.read_bytes()
    service_contract.validate(upstream.decode(), upstream.decode())
    FILE.parent.mkdir(parents=True, exist_ok=True)
    with FILE.open("xb") as stream:
        stream.write(upstream)
    return snapshot(upstream, revision)
