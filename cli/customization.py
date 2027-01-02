"""Select one project-owned file while retaining the upstream Terraform root."""

import re
from dataclasses import dataclass

import rendering
from targets import CLOUD_RUN, Target, lookup


def check_path(target: Target) -> None:
    file = target.override
    for path in (*file.parents, file):
        if path.is_symlink():
            raise ValueError(f"Refusing linked customization path: {path}")
    if file.parent.is_dir() and any(entry != file for entry in file.parent.iterdir()):
        raise ValueError(f"Only {file} is supported in this customization directory.")
    if file.exists() and not file.is_file():
        raise ValueError(f"Expected a regular file at {file}.")


def snapshot(content: bytes, revision: str, target: Target = CLOUD_RUN) -> dict:
    return {
        "target": target.key,
        "contract": 1,
        "path": str(target.override),
        "revision": revision,
        "sha256": rendering.digest(content),
        "base": content.decode(),
        "active": True,
    }


def valid(record: dict, components: dict) -> bool:
    if not isinstance(record, dict) or not isinstance(record.get("base"), str):
        return False
    target = lookup(record["target"])
    if target.product not in components:
        return False
    expected = snapshot(record["base"].encode(), record["revision"], target)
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
    target: Target = CLOUD_RUN

    def describe(self) -> dict:
        return {
            "target": self.target.key,
            "source": str(self.target.override) if self.edits is not None else "upstream",
            "sha256": rendering.digest(self.content),
            "customized": self.edits is not None,
            "settings": self.edits or {},
            "editable": list(self.target.editable),
            "edit_command": None if self.edits is not None else self.target.command,
        }


def resolve(record: dict | None, target: Target = CLOUD_RUN) -> Service:
    upstream = target.upstream.read_bytes()
    check_path(target)
    if record and record["target"] != target.key:
        raise ValueError("The lock belongs to a different target.")
    if record is None and target.override.exists():
        raise ValueError(f"Unregistered {target.override}. Restore its cloudbloc.lock before continuing.")
    if not record or not record["active"]:
        return Service(upstream, target=target)
    if record["sha256"] != rendering.digest(upstream):
        raise ValueError("Upstream service changed. Run cloudbloc upgrade --plan.")
    if not target.override.is_file():
        raise ValueError(f"Restore {target.override} or use {target.command} --reset.")
    custom = target.override.read_bytes()
    return Service(custom, target.validate(upstream.decode(), custom.decode()), target)


def select(target: Target, record: dict | None, revision: str, *, reset: bool) -> dict:
    check_path(target)
    if record and record["target"] != target.key:
        raise ValueError("The lock belongs to a different target.")
    if reset:
        if not record or not record["active"]:
            raise ValueError("There is no active service override.")
        return {**record, "active": False}
    if record and record["active"]:
        raise ValueError(f"Already customized. Edit {target.override}.")
    if record and target.override.exists():
        # Preserve the merge base when returning to an inactive override.
        target.validate(record["base"], target.override.read_text())
        return {**record, "active": True}

    upstream = target.upstream.read_bytes()
    target.validate(upstream.decode(), upstream.decode())
    target.override.parent.mkdir(parents=True, exist_ok=True)
    with target.override.open("xb") as stream:
        stream.write(upstream)
    return snapshot(upstream, revision, target)
