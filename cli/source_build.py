"""Detect and build a trusted Dockerfile for the local Compose target."""
import fcntl
import json
import os
import re
import shutil
import subprocess
import tempfile
from dataclasses import asdict
from pathlib import Path

import doctor
import local
from project import SourceApp, workspace


def dockerfile() -> Path:
    path = Path("Dockerfile")
    if path.is_symlink() or not path.is_file():
        raise ValueError("Add a Dockerfile in this directory or use --image or --demo.")
    return path


def exposed_port(contents: str) -> int:
    ports = set()
    for line in contents.splitlines():
        fields = line.split()
        if not fields:
            continue
        instruction = fields[0].upper()
        if instruction == "FROM":
            ports.clear()
        elif instruction == "EXPOSE":
            ports.update(token.lower() for token in fields[1:] if not token.lower().endswith("/udp"))
    if not ports:
        return 8080
    if len(ports) != 1 or not re.fullmatch(r"[0-9]+(/tcp)?", next(iter(ports))):
        raise ValueError("Set --port explicitly for multiple or dynamic EXPOSE values.")
    return int(ports.pop().split("/")[0])


def detect(name: str | None, port: int | None, health: str) -> SourceApp:
    path = dockerfile()
    default = re.sub("[^a-z0-9]+", "-", Path.cwd().name.lower()).strip("-")[:26].rstrip("-")
    if len(default) < 2 or default[0].isdigit():
        default = "app"
    if port is None:
        port = exposed_port(path.read_text())
    return SourceApp(default if name is None else name, port, health, path.name)


def build() -> str:
    dockerfile()
    with tempfile.TemporaryDirectory(dir=workspace()) as tmp:
        context = Path(tmp) / "source"
        ignore = shutil.ignore_patterns(
            ".git", ".cloudbloc", "cloudbloc.json", ".terraform", "*.tfstate*",
            "*.tfvars*", ".env", ".env.*", ".ssh", ".aws", ".kube", "credentials.json", "*.pem", "*.key", ".venv", "__pycache__",
        )
        shutil.copytree(".", context, symlinks=True, ignore=ignore)
        iid = Path(tmp) / "image.id"
        subprocess.run(
            ["docker", "build", "--builder", "default", "--load", "--iidfile", str(iid), str(context)],
            check=True,
        )
        image_id = iid.read_text().strip()
        if not re.fullmatch(r"sha256:[a-f0-9]{64}", image_id):
            raise RuntimeError("Docker did not return a local image ID.")
        tag = "cloudbloc-local:" + image_id.split(":")[1]
        subprocess.run(["docker", "image", "tag", image_id, tag], check=True)
        return tag


def start(file: Path, release: dict) -> None:
    app = SourceApp(**release["app"])
    image = release["image"]
    if not re.fullmatch(r"cloudbloc-local:[0-9a-f]{64}", image):
        raise ValueError("Invalid local release image.")
    port = release["port"]
    if type(port) is not int:
        raise ValueError("Invalid saved port.")
    spec = local.manifest(app, port, built_image=image)
    spec["services"]["web"]["pull_policy"] = "never"
    pending = file.with_suffix(".tmp")
    pending.write_text(json.dumps(spec, indent=2))
    pending.replace(file)
    subprocess.run(
        [*local.compose_command(file), "up", "-d", "--wait", "--wait-timeout", "60"],
        check=True,
    )
    local.wait_ready(port, app.health_path)


def deploy(file: Path, release: dict, record: Path) -> None:
    previous = json.loads(record.read_text()) if record.exists() else None
    try:
        start(file, release)
    except (OSError, RuntimeError, subprocess.CalledProcessError) as failure:
        if previous is None:
            raise RuntimeError(f"First start failed. Inspect the app or run cloudbloc down. {failure}") from failure
        try:
            start(file, previous)
        except (OSError, RuntimeError, ValueError, subprocess.CalledProcessError) as rollback:
            raise RuntimeError(f"Update failed ({failure}). Rollback also failed ({rollback}).") from rollback
        raise RuntimeError(f"Update failed ({failure}). Restored previous healthy release.") from failure
    pending = record.with_suffix(".tmp")
    pending.write_text(json.dumps(release))
    pending.replace(record)


def run(action: str, app: SourceApp, port: int) -> None:
    if action not in {"plan", "render", "up", "down"}:
        raise ValueError("Unknown local operation.")
    if type(port) is not int or not 1024 <= port <= 65535:
        raise ValueError("Use a local port from 1024 to 65535.")
    release = {"app": asdict(app), "port": port}
    if action in ("plan", "render"):
        dockerfile()
        print(json.dumps({"target": "local", "bind": "127.0.0.1", **release}, indent=2))
        return
    doctor.check()
    endpoint = doctor.probe(
        ["docker", "context", "inspect", "--format", "{{.Endpoints.docker.Host}}"],
        "Check your Docker context.",
    )
    host = os.environ.get("DOCKER_HOST", endpoint.strip())
    if not host.startswith("unix://") or not endpoint.strip().startswith("unix://"):
        raise ValueError("Select a local Docker socket before building.")
    work = workspace()
    file = work / "compose.json"
    record = work / "source-release.json"
    with (work / "source.lock").open("a") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        if action == "down":
            if not file.is_file():
                raise ValueError("No local deployment in this folder.")
            subprocess.run([*local.compose_command(file), "down"], check=True)
            record.unlink(missing_ok=True)
            return
        release["image"] = build()
        deploy(file, release, record)
        print(f"Ready at http://127.0.0.1:{port}")
