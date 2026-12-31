"""Promote the last healthy local release without rebuilding the working tree."""

import json
import re
import subprocess
from dataclasses import dataclass
from pathlib import Path

import doctor
import local
from deployment import read_release
from pricing import Usage
from project import WORK, SourceApp, Workload


@dataclass(frozen=True)
class Options:
    repository: str | None = None
    state_bucket: str | None = None
    usage: Usage | None = None

    @classmethod
    def parse(cls, data: dict) -> "Options":
        if not isinstance(data, dict) or set(data) - {"repository", "state_bucket", "usage"}:
            raise ValueError("Unknown promotion settings.")
        if "repository" in data and not re.fullmatch(r"[a-z][a-z0-9-]{0,61}[a-z0-9]", data["repository"]):
            raise ValueError("Use a Docker repository name, without a hostname or path.")
        if "state_bucket" in data and not re.fullmatch(r"[a-z0-9][a-z0-9-]{1,61}[a-z0-9]", data["state_bucket"]):
            raise ValueError("Use an existing GCS bucket name without gs:// or a prefix.")
        usage = Usage(**data["usage"]) if "usage" in data else None
        return cls(data.get("repository"), data.get("state_bucket"), usage)


def push(image_id: str, destination: str) -> str:
    doctor.check_local_socket()
    source = f"sha256:{image_id}"
    platform = subprocess.check_output(
        ["docker", "image", "inspect", "--format", "{{.Os}}/{{.Architecture}}", source], text=True
    ).strip()
    if platform != "linux/amd64":
        raise ValueError("Test a linux/amd64 release before publishing to Cloud Run.")
    tag = f"{destination}:{image_id}"
    print(f"Upload the last healthy local image {source} to {tag}. Unbuilt edits are excluded.")
    if input("Type publish to upload this image and accept registry charges: ") != "publish":
        raise ValueError("Cancelled before publishing.")
    subprocess.run(["docker", "image", "tag", source, tag], check=True)
    output = subprocess.check_output(["docker", "image", "push", tag], text=True)
    digests = re.findall(r"^\S+: digest: (sha256:[0-9a-f]{64}) size: \d+\s*$", output, re.MULTILINE)
    if len(digests) != 1:
        raise RuntimeError("Could not verify a single registry digest after push. Deployment stopped.")
    return digests[0]


def resolve(app: SourceApp, cloud: dict, repository: str | None, *, publish: bool,
            work: Path = WORK) -> Workload:
    if not repository:
        raise ValueError("Set promotion.repository to an existing Artifact Registry Docker repository.")
    if WORK.is_symlink():
        raise ValueError("Refusing a linked deployment workspace.")
    release = read_release(WORK / "source-release.json")
    if not release or release.app != app:
        raise ValueError("Run cloudbloc deploy locally with these settings before promoting.")
    destination = f"{cloud['region']}-docker.pkg.dev/{cloud['project_id']}/{repository}/{app.app_name}"
    receipt = work / "published.json"
    identity = {"source": release.image, "destination": destination}
    # A pre-profile upload may precede the first Terraform render.
    previous = receipt if receipt.exists() else WORK / "published.json"
    if work.is_symlink() or receipt.is_symlink() or previous.is_symlink():
        raise ValueError("Refusing a linked publication receipt.")
    saved = json.loads(previous.read_text()) if previous.exists() else {}
    if not isinstance(saved, dict):
        raise ValueError("Invalid publication receipt.")
    if all(saved.get(key) == value for key, value in identity.items()):
        digest = saved["digest"]
    elif publish:
        work.mkdir(mode=0o700, parents=True, exist_ok=True)
        digest = push(release.image.split(":")[1], destination)
        with local.staged_json(receipt, {**identity, "digest": digest}) as pending:
            pending.replace(receipt)
    else:
        raise ValueError("Run cloudbloc publish --project PROJECT for this release before planning.")
    if not re.fullmatch(r"sha256:[0-9a-f]{64}", digest):
        raise ValueError("Invalid publication receipt.")
    return Workload(app.app_name, f"{destination}@{digest}", app.container_port, app.health_path, app.memory_mib)
