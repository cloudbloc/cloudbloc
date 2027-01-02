"""Offline CLI for standalone products. Hand generated roots to the caller's Terraform workflow."""

import json
from pathlib import Path

import configuration
import kube_inputs
import kube_render
import local
import lockfile
import project
from targets import KUBERNETES, Target, standalone


def register(args, config: dict) -> None:
    if set(config) != {"gcp"} or config["gcp"] is not None:
        raise ValueError("Start a separate project with cloudbloc init for each standalone workload.")
    if (not args.inputs or args.hostname or args.namespace or args.name or args.image
            or args.demo or args.port is not None or args.health != "/"):
        raise ValueError(f"Use cloudbloc add {args.product} --inputs FILE.json.")
    path = Path(args.inputs)
    if path.is_symlink() or not path.is_file() or project.CONFIG.is_symlink():
        raise ValueError("Use regular project and input files.")
    inputs = json.loads(path.read_text(), object_pairs_hook=project.unique_fields)
    kube_inputs.validate(args.product, inputs)
    config[args.product] = inputs
    with local.staged_json(project.CONFIG, config) as pending:
        pending.replace(project.CONFIG)
    print("Review with cloudbloc plan --offline.")


def run(target: Target, config: dict, action: str, machine: bool) -> None:
    product = target.product
    service = lockfile.service(target)
    if action == "render":
        workspace = kube_render.install(product, config[product], service.content)
        print(f"Rendered {workspace}. Review before running terraform -chdir={workspace} init.")
        return
    inputs, overrides = configuration.kubernetes(product, config[product])
    warnings = []
    if product == "obsbloc" and not inputs.get("metrics_claim"):
        warnings.append("Metrics are temporary. Pod replacement discards history.")
    report = {
        "warnings": warnings,
        "schema": 1, "product": product, "runtime": target.runtime, "verified_live": False,
        "inputs": inputs, "overrides": sorted(overrides), "service": service.describe(),
        "workspace": str(kube_render.workspace(product)), "next_action": "cloudbloc render",
    }
    if machine:
        print(json.dumps(report, sort_keys=True, indent=2))
        return
    print(f"{target.key} · {inputs['namespace']}/{inputs['name']} · ClusterIP")
    print("Offline preview. Cluster, existing Secrets and claims are unverified.")
    for warning in warnings:
        print(warning)
    print(json.dumps(inputs, sort_keys=True, indent=2))
    print("Overrides:", ", ".join(sorted(overrides)) or "none")
    print("Terraform:", service.describe()["source"], service.edits or {})
    print("Next: cloudbloc render")


def dispatch(args) -> bool:
    if args.action not in {"add", "inspect", "plan", "render", "deploy", "publish", "down", "env"}:
        return False
    config, _ = project.settings()
    target = standalone(config)
    requested = getattr(args, "product", None)
    if args.action == "add" and requested in KUBERNETES:
        register(args, config)
        return True
    if getattr(args, "inputs", None) is not None:
        raise ValueError("Use --inputs with a standalone Kubernetes product.")
    if target is None:
        if requested in KUBERNETES:
            raise ValueError(f"Run cloudbloc add {requested} --inputs FILE.json first.")
        return False
    if requested not in (None, target.product):
        raise ValueError(f"This project is dedicated to {target.product}.")
    if args.action not in {"inspect", "plan", "render"} or (args.action == "plan" and not args.offline):
        raise ValueError("Use cloudbloc plan --offline or cloudbloc render, then review with Terraform.")
    if (any(getattr(args, key, None) is not None for key in ("env", "project", "region", "local_port"))
            or getattr(args, "enable_apis", False)):
        raise ValueError("Select the cluster explicitly in the generated Terraform root.")
    run(target, config, args.action, getattr(args, "json", False))
    return True
