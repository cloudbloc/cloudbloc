"""Local project scaffolding and private setup files for a single principal."""
import hashlib
import json
import os
import re
import secrets
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
TEMPLATES = ROOT / "cli/templates"
CONFIG = Path("agentbloc.json")
PRIVATE = Path(".agentbloc")
LABEL = re.compile(r"[a-z][a-z0-9-]{0,38}[a-z0-9]|[a-z]")
CONNECTOR = "docker.io/cloudflare/cloudflared@sha256:1984c699f48667554b8249e4f4953bf3d217ec20a9f6974a3770fb79712087e4"


def initialize(directory: Path, hostname: str = "", namespace: str = "agentbloc-demo") -> None:
    if not LABEL.fullmatch(namespace) or namespace == "default" or namespace.startswith("kube-"):
        raise ValueError("Provide a dedicated namespace.")
    if hostname and (hostname.count(".") < 2 or len(hostname) > 253 or
                     not all(LABEL.fullmatch(part) for part in hostname.split("."))):
        raise ValueError("Provide a dedicated lowercase hostname.")
    directory.mkdir()
    (directory / "adapters").mkdir()
    (directory / ".gitignore").write_text(".agentbloc/\nagentbloc.json\n__pycache__/\n")
    config = {
        "namespace": namespace,
        "enabled": False,
        "edge": dict.fromkeys(["account", "zone", "hostname", "tunnel", "audience", "team"], ""),
        "connector_image": CONNECTOR,
    }
    config["edge"]["hostname"] = hostname
    (directory / CONFIG).write_text(json.dumps(config, indent=2) + "\n")
    print(f"Created {directory}.")


def add(name: str, *, typed: bool = False) -> None:
    if not LABEL.fullmatch(name):
        raise ValueError("Use a lowercase DNS label starting with a letter, up to 40 characters.")
    target = Path("adapters") / name
    target.mkdir()
    for file in ("plugin.py", "test_plugin.py"):
        folder = TEMPLATES / "typed" if typed else TEMPLATES
        template = (folder / (file + ".tmpl")).read_text()
        (target / file).write_text(template.replace("__NAME__", name.replace("-", "_") if typed else name))
    print(f"Created {target}. Edit plugin.py and test_plugin.py, then run agentbloc test.")


def adapters() -> list[Path]:
    paths = sorted(p for p in Path("adapters").iterdir() if p.is_dir())
    if not paths:
        raise ValueError("Run agentbloc add NAME first.")
    for path in paths:
        if not LABEL.fullmatch(path.name) or path.is_symlink():
            raise ValueError("Unexpected adapter directory.")
        for file in ("plugin.py", "test_plugin.py"):
            if not (path / file).is_file() or (path / file).is_symlink():
                raise ValueError(f"Missing or linked {path / file}")
    return paths


def settings() -> dict:
    config = json.loads(CONFIG.read_text())
    if not LABEL.fullmatch(config["namespace"]) or type(config["enabled"]) is not bool:
        raise ValueError("Check namespace and enabled in agentbloc.json.")
    hostname = config["edge"]["hostname"]
    if "." not in hostname or not all(LABEL.fullmatch(part) for part in hostname.split(".")):
        raise ValueError("Set a dedicated hostname in agentbloc.json.")
    return config


def invite(config: dict, client_id: str, client_secret: str) -> None:
    """Pair an existing Access identity with a fresh, independent gateway token."""
    if not client_id.strip() or not client_secret.strip():
        raise ValueError("Both Access credentials are required.")
    folder = PRIVATE / "invite"
    folder.mkdir(mode=0o700, parents=True)
    token = secrets.token_urlsafe(32)
    client = dict(AB_HOST=config["edge"]["hostname"], AB_CLIENT_ID=client_id,
                  AB_CLIENT_SECRET=client_secret, AB_TOKEN=token)
    verifier = {
        "apiVersion": "v1", "kind": "Secret",
        "metadata": {"namespace": config["namespace"], "name": "agentbloc-gateway"},
        "stringData": {"CLIENT_SHA256": hashlib.sha256(token.encode()).hexdigest()},
    }
    for name, data in [("client", client), ("gateway", verifier)]:
        path = folder / (name + ".json")
        with os.fdopen(os.open(path, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600), "w") as out:
            json.dump(data, out)
    print("Private setup files created in .agentbloc/invite. Nothing sent or activated.")
    print("Install gateway.json with kubectl create. Share only client.json via a secure channel.")
