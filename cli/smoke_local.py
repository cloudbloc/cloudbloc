"""Opt-in live Docker check. Only remove resources from this temporary project."""

import json
import os
import shutil
import socket
import subprocess
import tempfile
import time
from pathlib import Path
from urllib.request import ProxyHandler, build_opener

import doctor
from project import ROOT

CLI = ROOT / "cli/cloudbloc"


def exercise(app: Path) -> None:
    with socket.socket() as sock:
        sock.bind(("127.0.0.1", 0))
        port = str(sock.getsockname()[1])
    server = app / "server.py"
    source = server.read_text()
    opener = build_opener(ProxyHandler({}))
    label = f"cloudbloc.smoke={app.parent.name}"
    with (app / "Dockerfile").open("a") as stream:
        stream.write(f"\nLABEL {label}\n")

    def run(*args: str, check: bool = True) -> subprocess.CompletedProcess:
        return subprocess.run([CLI, *args], cwd=app, text=True, check=check, capture_output=True)

    def verify() -> None:
        with opener.open(f"http://127.0.0.1:{port}/", timeout=4) as response:
            if response.read().strip() != b"Updated Appbloc!":
                raise RuntimeError("Unexpected response from the updated release.")

    run("init")
    run("add", "appbloc", "--health", "/healthz")
    record = app / ".cloudbloc/source-release.json"
    started = time.monotonic()
    try:
        run("deploy", "--local-port", port)
        print(f"First start in {time.monotonic() - started:.1f}s", flush=True)
        server.write_text(source.replace("Hello from", "Updated"))
        run("deploy", "--local-port", port)
        verify()
        previous = json.loads(record.read_text())
        server.write_text(source.replace("/healthz", "/missing"))
        failed = run("deploy", "--local-port", port, check=False)
        if not failed.returncode or "Restored previous healthy release" not in failed.stderr:
            raise RuntimeError(f"Expected verified rollback. {failed.stderr[-500:]}")
        verify()
        if json.loads(record.read_text()) != previous:
            raise RuntimeError("Rollback changed the saved release.")
        print("Healthy update and rollback verified.")
    finally:
        if (app / ".cloudbloc/compose.json").exists():
            run("down")
        query = ["docker", "image", "ls", "--filter", f"label={label}", "--format", "{{.Repository}}:{{.Tag}}"]
        for tag in subprocess.check_output(query, text=True).splitlines():
            if tag.startswith("cloudbloc-local:"):
                subprocess.run(["docker", "image", "rm", tag], check=True, stdout=subprocess.DEVNULL)
        if subprocess.check_output(query).strip():
            raise RuntimeError("Test images remain.")
        print("Temporary project cleaned up.")


if __name__ == "__main__":
    os.umask(0o077)
    doctor.check_local_socket()
    with tempfile.TemporaryDirectory() as directory:
        try:
            exercise(shutil.copytree(ROOT / "examples/appbloc/python", Path(directory) / "sample"))
        except subprocess.CalledProcessError as exc:
            print((exc.stderr or "")[-1200:])
            raise
