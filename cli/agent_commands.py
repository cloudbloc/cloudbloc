"""Delegate gateway commands to the bundled Agentbloc CLI in its own directory."""

import hashlib
import json
import subprocess
import sys
from pathlib import Path

import project
import profiles

GATEWAY = Path("cloudbloc-agentbloc")
CLI = project.ROOT / "blocs/agentbloc/cli/agentbloc"


def register(commands, plan, deploy) -> None:
    for command in (plan, deploy):
        command.add_argument("product", nargs="?", choices=["appbloc", "agentbloc"])
    adapter = commands.add_parser("adapter", help="develop Agentbloc adapters")
    actions = adapter.add_subparsers(dest="operation", required=True)
    add = actions.add_parser("add")
    add.add_argument("name")
    add.add_argument("--typed", action="store_true")
    actions.add_parser("test")
    rotate = commands.add_parser("rotate", help="preview Access credential rotation")
    rotate.add_argument("product", choices=["agentbloc"])
    rotate.add_argument("--env")
    rotate.add_argument("--apply", action="store_true")
    rotate.add_argument("--grace-minutes", type=int, default=15)


def invoke(*argv: str, cwd: Path = GATEWAY, capture: bool = False) -> str | None:
    if GATEWAY.is_symlink():
        raise ValueError("Refusing linked Agentbloc directory.")
    result = subprocess.run([sys.executable, "-E", str(CLI), *argv], cwd=cwd,
                            stdout=subprocess.PIPE if capture else None, text=True)
    if result.returncode:
        raise SystemExit(result.returncode)
    return result.stdout


def inspect_gateway(config: dict, machine: bool) -> None:
    if not machine:
        invoke("inspect")
        return
    targets = profiles.parse(config)
    info = json.loads(invoke("inspect", "--json", capture=True))
    if targets and info["suggested_command"] == ["cloudbloc", "deploy", "agentbloc"]:
        gateway = next((p for p in targets.values() if p.product == "agentbloc"), None)
        if gateway:
            info["suggested_command"].extend(["--env", gateway.name])
        else:
            info["suggested_command"] = None
            info["next_step"] = "register_k3s_environment"
    print(json.dumps(info, sort_keys=True))


def add_gateway(args, config: dict) -> None:
    if "agentbloc" in config or GATEWAY.exists():
        raise ValueError("Agentbloc directory or registration already exists.")
    if not args.hostname or args.name or args.image or args.demo or args.port is not None or args.health != "/":
        raise ValueError("Use cloudbloc add agentbloc --hostname HOST [--namespace NAME].")
    namespace = args.namespace or "agentbloc-" + hashlib.sha256(args.hostname.encode()).hexdigest()[:10]
    invoke("init", str(GATEWAY), "--hostname", args.hostname, "--namespace", namespace, cwd=Path.cwd())
    config["agentbloc"] = True
    project.CONFIG.write_text(json.dumps(config, indent=2) + "\n")
    print("Next: cloudbloc adapter add inventory --typed")


def dispatch(args) -> bool:
    if args.action not in {"add", "plan", "deploy", "inspect", "adapter", "rotate"}:
        return False
    if args.action == "add" and args.product == "appbloc":
        if args.hostname or args.namespace:
            raise ValueError("Hostname and namespace apply only to Agentbloc.")
        return False
    config, _ = project.settings()
    product = getattr(args, "product", "agentbloc")
    if product is None:
        if "agentbloc" in config and "appbloc" in config:
            raise ValueError("Choose appbloc or agentbloc explicitly.")
        product = "agentbloc" if "agentbloc" in config else "appbloc"
    if product != "agentbloc":
        return False
    if args.action in {"deploy", "rotate"} and getattr(args, "env", None):
        print(f"Environment {args.env}: registered gateway on local K3s.", flush=True)
    if args.action == "add":
        add_gateway(args, config)
    elif "agentbloc" not in config:
        raise ValueError("Run cloudbloc add agentbloc --hostname HOST first.")
    elif args.action == "adapter":
        if args.operation == "test":
            invoke("test")
        else:
            invoke("add", args.name, *(["--typed"] if args.typed else []))
    elif args.action == "rotate":
        invoke("rotate", "--grace-minutes", str(args.grace_minutes), *(["--apply"] if args.apply else []))
    elif args.action == "inspect":
        inspect_gateway(config, args.json)
    else:
        if args.project or args.enable_apis or args.region != "us-central1" or args.local_port != 8080:
            raise ValueError("Agentbloc targets local K3s. Remove Appbloc deployment options.")
        if args.action == "plan":
            inspect_gateway(config, args.json)
        else:
            invoke("onboard")
    return True
