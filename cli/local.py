"""Compose runs a local or pinned image on loopback only."""

import hashlib
import http.client
import json
import subprocess
import time
from contextlib import contextmanager
from collections.abc import Iterator
from tempfile import NamedTemporaryFile
from pathlib import Path

from project import SourceApp, Workload, workspace


def validate_port(port: int) -> None:
    if type(port) is not int or not 1024 <= port <= 65535:
        raise ValueError("Use a local port from 1024 to 65535.")


def manifest(app: Workload | SourceApp, port: int, *, built_image: str | None = None) -> dict:
    if isinstance(app, SourceApp) and not built_image:
        raise ValueError("Missing built image.")
    validate_port(port)
    spec = {"services": {"web": {
        "image": app.image if isinstance(app, Workload) else built_image,
        "ports": [f"127.0.0.1:{port}:{app.container_port}"],
        "environment": {"PORT": str(app.container_port)},
        "security_opt": ["no-new-privileges:true"],
        "restart": "unless-stopped",
        "mem_limit": f"{app.memory_mib}m",
        "cpus": 1,
    }}}
    if isinstance(app, SourceApp):
        spec["services"]["web"]["pull_policy"] = "never"
    return spec


def wait_ready(port: int, path: str) -> None:
    deadline = time.monotonic() + 60
    while time.monotonic() < deadline:
        conn = http.client.HTTPConnection("127.0.0.1", port, timeout=2)
        try:
            conn.request("GET", path)
            if 200 <= conn.getresponse().status < 400:
                return
        except (OSError, http.client.HTTPException):
            pass
        finally:
            conn.close()
        time.sleep(1)
    raise RuntimeError("Health check failed. Inspect the container or run cloudbloc down.")


def compose_command(file: Path, demo: bool = False) -> list[str]:
    # Isolate separate checkouts even if they deploy the same app name.
    suffix = hashlib.sha256(str(Path.cwd()).encode()).hexdigest()[:12]
    if demo:
        suffix = f"demo-{suffix}"
    return ["docker", "compose", "-p", f"cloudbloc-{suffix}", "-f", str(file)]


@contextmanager
def staged_json(destination: Path, data: dict) -> Iterator[Path]:
    """Stage beside the destination so the caller can commit by atomic rename."""
    with NamedTemporaryFile(dir=destination.parent, delete=False) as stream:
        pending = Path(stream.name)
    try:
        pending.write_text(json.dumps(data, indent=2))
        yield pending
    finally:
        pending.unlink(missing_ok=True)


def start(file: Path, app: Workload | SourceApp, port: int, *,
          built_image: str | None = None, demo: bool = False) -> None:
    spec = manifest(app, port, built_image=built_image)
    with staged_json(file, spec) as pending:
        pending.replace(file)
    command = [*compose_command(file, demo), "up", "-d", "--wait"]
    if built_image:
        command.extend(["--wait-timeout", "60"])
    subprocess.run(command, check=True)
    wait_ready(port, app.health_path)


def stop(file: Path, *, demo: bool = False) -> None:
    if not file.is_file():
        raise ValueError("No local deployment in this folder.")
    subprocess.run([*compose_command(file, demo), "down"], check=True)


def run(action: str, app: Workload, port: int, *, demo: bool = False) -> None:
    validate_port(port)
    if action == "plan":
        print(json.dumps(manifest(app, port), indent=2))
        return
    file = workspace() / ("demo.json" if demo else "compose.json")
    if action == "down":
        stop(file, demo=demo)
        return
    if action != "deploy":
        raise ValueError("Unknown local operation.")
    start(file, app, port, demo=demo)
    print(f"Ready at http://127.0.0.1:{port}")
