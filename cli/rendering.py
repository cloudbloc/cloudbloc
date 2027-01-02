"""Assemble the fixed Terraform root and install only Cloudbloc-owned files."""

import hashlib
import json
import tempfile
from dataclasses import asdict
from pathlib import Path

from project import ROOT, Workload, unique_fields

MODULE = ROOT / "blocs/appbloc/terraform/cloud-run"
EXAMPLE = ROOT / "examples/gcp/appbloc/cloud-run"
SERVICE = MODULE / "service.tf"
MANIFEST = ".cloudbloc-files.json"
INPUTS = "workload.auto.tfvars.json"


def digest(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def sources(service: bytes) -> dict[str, bytes]:
    root = {file.name: file.read_bytes() for file in EXAMPLE.glob("*.tf")}
    root["main.tf"] = root["main.tf"].replace(
        b"../../../../blocs/appbloc/terraform/cloud-run", b"./appbloc"
    )
    for path in MODULE.glob("*.tf"):
        root[f"appbloc/{path.name}"] = path.read_bytes()
    root["appbloc/service.tf"] = service
    return root


def existing(target: Path) -> dict[str, bytes]:
    files = {}
    for folder in (target, target / "appbloc"):
        if folder.is_symlink():
            raise ValueError("Refusing linked Terraform directory.")
        for path in folder.glob("*"):
            if path.is_symlink():
                raise ValueError("Refusing linked Terraform files.")
            if path.name.endswith((".tf", ".tf.json", ".tfvars", ".tfvars.json")):
                files[path.relative_to(target).as_posix()] = path.read_bytes()
    return files


def hashes(files: dict[str, bytes]) -> dict[str, str]:
    return {name: digest(content) for name, content in files.items()}


def owned_files(target: Path, current: dict[str, bytes]) -> set[str]:
    """Never use a manifest entry as a path. Only retire known, unchanged HCL."""
    manifest = target / MANIFEST
    if manifest.exists():
        recorded = json.loads(manifest.read_text(), object_pairs_hook=unique_fields)
        if recorded != hashes(current):
            raise ValueError("Generated Terraform changed. Review the workspace before rendering.")
        return set(current)

    # Adopt only matching legacy templates, including the original combined resource.
    upstream = sources(SERVICE.read_bytes())
    combined = upstream["appbloc/main.tf"] + b"\n" + upstream["appbloc/service.tf"]
    for name, content in current.items():
        if name == "appbloc/main.tf" and content == combined:
            continue
        if upstream.get(name) != content:
            raise ValueError(f"Unmanaged Terraform file: {name}. Review before rendering.")
    return set(current)


def install(target: Path, app: Workload, cloud: dict, backend: str | None, service: bytes) -> None:
    files = sources(service)
    current = existing(target)
    # Backend and inputs have separate adoption and identity checks in check_target.
    for name in (INPUTS, "backend.tf.json"):
        current.pop(name, None)
    previous = owned_files(target, current)
    files[MANIFEST] = json.dumps(hashes(files), sort_keys=True, indent=2).encode()
    if backend:
        files["backend.tf.json"] = backend.encode()
    # Explicit null prevents TF_VAR values from changing the default identity.
    values = {**asdict(app), "runtime_service_account": None, **cloud}
    files[INPUTS] = json.dumps(values, indent=2).encode()

    (target / "appbloc").mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=target) as directory:
        stage = Path(directory)
        (stage / "appbloc").mkdir()
        for name, content in files.items():
            (stage / name).write_bytes(content)
        for name in previous - files.keys():
            (target / name).unlink()
        for name in files:
            (stage / name).replace(target / name)
