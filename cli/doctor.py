"""Read-only checks for the local Docker and Cloud Run workflows."""

import os
import subprocess


def probe(command: list[str], remedy: str) -> str:
    try:
        result = subprocess.run(command, capture_output=True, text=True, check=True, timeout=10)
    except (OSError, subprocess.SubprocessError) as exc:
        raise RuntimeError(remedy) from exc
    return result.stdout


def check(gcp: bool = False) -> None:
    if gcp:
        probe(["terraform", "version", "-json"], "Install Terraform and check PATH.")
        print("Terraform found. Verify Application Default Credentials, project and IAM separately.")
        return
    help_text = probe(["docker", "compose", "up", "--help"], "Install Docker with Compose v2.")
    if "--wait" not in help_text.split():
        raise RuntimeError("Upgrade Docker Compose to a version supporting up --wait.")
    probe(["docker", "info", "--format", "{{.ServerVersion}}"],
          "Start Docker and verify access to your local Docker daemon.")


def check_local_socket() -> None:
    endpoint = probe(
        ["docker", "context", "inspect", "--format", "{{.Endpoints.docker.Host}}"],
        "Check your Docker context.",
    )
    host = os.environ.get("DOCKER_HOST", endpoint.strip())
    if not host.startswith("unix://") or not endpoint.strip().startswith("unix://"):
        raise ValueError("Select a local Docker socket before building.")
