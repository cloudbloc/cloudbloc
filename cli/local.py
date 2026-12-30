"""Compose runs the pinned image on loopback only."""

import hashlib
import http.client
import json
import subprocess
import time
from pathlib import Path

from project import Workload, workspace


def manifest(app: Workload, port: int) -> dict:
    if not 1024 <= port <= 65535:
        raise ValueError("Use a local port from 1024 to 65535.")
    return {"services": {"web": {
        "image": app.image,
        "ports": [f"127.0.0.1:{port}:{app.container_port}"],
        "environment": {"PORT": str(app.container_port)},
        "security_opt": ["no-new-privileges:true"],
        "restart": "unless-stopped",
        "mem_limit": "512m",
        "cpus": 1,
    }}}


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


def run(action: str, app: Workload, port: int, *, demo: bool = False) -> None:
    spec = manifest(app, port)
    if action == "plan":
        print(json.dumps(spec, indent=2))
        return
    file = workspace() / ("demo.json" if demo else "compose.json")
    # Isolate separate checkouts even if they deploy the same app name.
    suffix = hashlib.sha256(str(Path.cwd()).encode()).hexdigest()[:12]
    if demo:
        suffix = f"demo-{suffix}"
    base = ["docker", "compose", "-p", f"cloudbloc-{suffix}", "-f", str(file)]
    if action == "down":
        if not file.is_file():
            raise ValueError("No local deployment in this folder.")
        subprocess.run([*base, "down"], check=True)
        return
    file.write_text(json.dumps(spec, indent=2))
    subprocess.run([*base, "up", "-d", "--wait"], check=True)
    wait_ready(port, app.health_path)
    print(f"Ready at http://127.0.0.1:{port}")
