"""Offline review of the installed Cloudbloc bundle used by a project."""

import hashlib
import json
import re
import tempfile
from dataclasses import asdict
from pathlib import Path

import configuration
import customization
import project
import rendering
import service_merge
import service_draft
from targets import CLOUD_RUN, KUBERNETES, Target, lookup, standalone

LOCK = Path("cloudbloc.lock")
COMPONENTS = {
    "cli": ("cli/cloudbloc", "cli/*.py", "cli/requirements-customize.txt"),
    "appbloc": ("blocs/appbloc/terraform/cloud-run/*.tf", "examples/gcp/appbloc/cloud-run/*.tf"),
    **{product: (f"blocs/{product}/terraform/kubernetes/*.tf",) for product in KUBERNETES},
    "agentbloc": tuple("blocs/agentbloc/" + pattern for pattern in (
        "cli/agentbloc", "cli/*.py", "cli/templates/**/*.tmpl", "*.py",
        "agentbloc/**/*.py", "bootstrap/cloudflare/*.tf", "terraform/kubernetes/*.tf",
        "Dockerfile", ".dockerignore", "pyproject.toml",
    )),
}


def fingerprint(component: str) -> str:
    digest = hashlib.sha256()
    for pattern in COMPONENTS[component]:
        files = sorted(project.ROOT.glob(pattern))
        if not files:
            raise ValueError(f"Incomplete installation: missing {pattern}")
        for path in files:
            if path.name.startswith("test_") or path.name == "smoke_local.py":
                continue
            if path.resolve() != path or not path.is_file():
                raise ValueError(f"Expected a regular file for {pattern}")
            digest.update(path.relative_to(project.ROOT).as_posix().encode() + b"\0")
            digest.update(hashlib.sha256(path.read_bytes()).digest())
    return digest.hexdigest()


def candidate(config: dict) -> dict:
    components = {name: fingerprint(name) for name in COMPONENTS if name == "cli" or name in config}
    if len(components) == 1:
        raise ValueError("Register a workload before locking.")
    defaults = {"memory_mib": project.DEFAULT_MEMORY_MIB} if "appbloc" in config else {}
    return {"schema": 1, "components": components, "defaults": defaults}


def valid_defaults(parts: dict, defaults: dict) -> bool:
    if "appbloc" not in parts:
        return defaults == {}
    return isinstance(defaults, dict) and set(defaults) == {"memory_mib"} and type(defaults["memory_mib"]) is int


def read() -> dict | None:
    if LOCK.is_symlink():
        raise ValueError(f"Refusing a linked {LOCK}.")
    if not LOCK.exists():
        return None
    try:
        data = json.loads(LOCK.read_text(), object_pairs_hook=project.unique_fields)
        parts = data["components"]
        valid = (
            type(data["schema"]) is int
            and (
                (data["schema"] == 1 and set(data) == {"schema", "components", "defaults"})
                or (
                    data["schema"] == 2
                    and set(data) == {"schema", "components", "defaults", "service"}
                    and customization.valid(data["service"], parts)
                )
            )
            and isinstance(parts, dict) and "cli" in parts and len(parts) > 1
            and set(parts) <= COMPONENTS.keys()
            and all(re.fullmatch("[0-9a-f]{64}", value) for value in parts.values())
            and valid_defaults(parts, data["defaults"])
        )
    except (KeyError, TypeError, ValueError):
        valid = False
    if not valid:
        raise ValueError(f"Invalid {LOCK}. Restore it from version control.")
    return data


def enforce() -> None:
    locked = read()
    if locked is None:
        return
    if "service" in locked and service_draft.RECEIPT.exists():
        raise ValueError("Finish or discard the pending service draft first.")
    installed = candidate(project.settings()[0])
    if (locked["components"], locked["defaults"]) != (installed["components"], installed["defaults"]):
        raise ValueError("Installation differs from cloudbloc.lock. Run cloudbloc upgrade --plan.")


def review() -> tuple[dict, dict]:
    locked = read()
    if locked is None:
        raise ValueError("Run cloudbloc lock first.")
    config, _ = project.settings()
    proposed = candidate(config)
    if "service" in locked:
        record = locked["service"]
        target = lookup(record["target"])
        if target.product not in proposed["components"]:
            raise ValueError(f"Restore the registered {target.product} before reviewing a custom lock.")
        proposed.update(schema=2, service=record)
    old, new = locked["components"], proposed["components"]
    changes = {
        name: {"before": old.get(name), "after": new.get(name)}
        for name in COMPONENTS if old.get(name) != new.get(name)
    }
    report = {"changed": locked != proposed, "changes": changes, "lock_sha256": rendering.digest(LOCK.read_bytes())}
    record = locked.get("service")
    if record and record["active"]:
        staged = service_draft.pending(LOCK, proposed)
        preview = service_merge.preview(record, staged=staged)
        detail = preview.report()
        if staged or (detail["local_changed"] and not preview.changed):
            updated = customization.snapshot(preview.upstream, new[preview.target.product], preview.target)
            proposed["service"] = {**updated, "reviewed_sha256": detail["local_sha256"]}
        report["service"] = detail
        report["changed"] |= preview.changed or detail["local_changed"]
    if "appbloc" in config:
        resolved = configuration.resolve(config["appbloc"])
        sources = resolved.sources
        inputs = {"configuration": config, "resolved": asdict(resolved.app)}
        report["inputs_sha256"] = rendering.digest(json.dumps(inputs, sort_keys=True).encode())
        report["overrides"] = sorted(k for k, v in sources.items() if v == str(configuration.OVERRIDE))
        report["memory_mib"] = {
            "before_default": locked["defaults"].get("memory_mib"),
            "after_default": proposed["defaults"]["memory_mib"],
            "source": sources["memory_mib"],
        }
    kube = standalone(config)
    if kube:
        values, overrides = configuration.kubernetes(kube.product, config[kube.product])
        inputs = {"configuration": config, "resolved": values}
        report["inputs_sha256"] = rendering.digest(json.dumps(inputs, sort_keys=True).encode())
        report["overrides"] = sorted(overrides)
    report["requires_review"] = report["changed"]
    report["next_action"] = "cloudbloc upgrade" if report["changed"] else None
    if "service" in report:
        detail = report["service"]
        staged = detail["merge_status"] == "draft"
        if detail["upstream_changed"] and not staged:
            report["next_action"] = "cloudbloc upgrade --stage"
        if not detail["compatible"] and (staged or not detail["conflicts"]):
            report["next_action"] = f"Review {detail['path']}"
            report["requires_review"] = True
    return proposed, report


def describe(report: dict) -> str:
    lines = []
    for name, change in report["changes"].items():
        before, after = change["before"] or "absent", change["after"] or "absent"
        lines.append(f"{name}: {before[:12]} -> {after[:12]}")
    if not lines:
        lines.append("No component changes.")
    if "memory_mib" in report:
        memory = report["memory_mib"]
        lines.append("Appbloc memory default: {before_default} -> {after_default} MiB "
                     "(current source: {source})".format(**memory))
    if "overrides" in report:
        lines.append("Preserved overrides: " + (", ".join(report["overrides"]) or "none"))
    if "service" in report:
        lines.append(service_merge.describe(report["service"]))
    if report["next_action"]:
        lines.append(f"Next: {report['next_action']}")
    return "\n".join(lines)


def save(data: dict) -> None:
    with tempfile.TemporaryDirectory(dir=".") as directory:
        staged = Path(directory) / LOCK
        staged.write_text(json.dumps(data, sort_keys=True, indent=2) + "\n")
        staged.replace(LOCK)


def service(target: Target = CLOUD_RUN) -> customization.Service:
    return customization.resolve((read() or {}).get("service"), target)


def validate_inputs(config: dict, target: Target) -> None:
    if target.product not in config:
        raise ValueError(f"Run cloudbloc add {target.product} first.")
    if target == CLOUD_RUN:
        configuration.resolve(config["appbloc"])
    else:
        configuration.kubernetes(target.product, config[target.product])


def customize(target: Target = CLOUD_RUN, *, reset: bool) -> None:
    config, _ = project.settings()
    validate_inputs(config, target)
    if service_draft.RECEIPT.exists():
        raise ValueError("Finish or discard the pending service draft first.")
    if not reset:
        enforce()
    locked = read() or candidate(config)
    revision = locked["components"].get(target.product)
    if revision is None:
        raise ValueError("Review the newly registered target with cloudbloc upgrade --plan first.")
    record = customization.select(target, locked.get("service"), revision, reset=reset)
    save({**locked, "schema": 2, "service": record})
    if reset:
        print(f"Using upstream. Kept {target.override}.")
    elif record["sha256"] != rendering.digest(target.upstream.read_bytes()):
        print(f"Upstream changed. Commit {LOCK} and {target.override}, then run cloudbloc upgrade --plan.")
    else:
        print(f"Edit {target.override} and commit it with {LOCK}.")


def run(args) -> None:
    if args.action == "lock":
        if read() is not None:
            raise ValueError("Already locked. Run cloudbloc upgrade --plan.")
        config, _ = project.settings()
        target = standalone(config) or CLOUD_RUN
        if target.product in config:
            validate_inputs(config, target)
            customization.resolve(None, target)
        data = candidate(config)
        with LOCK.open("x") as stream:
            stream.write(json.dumps(data, sort_keys=True, indent=2) + "\n")
        print(f"Created {LOCK}. Commit it with your project.")
        return

    proposed, report = review()
    preview = args.action == "diff" or args.plan
    if args.json and not preview:
        raise ValueError("Use cloudbloc upgrade --plan with --json.")
    print(json.dumps(report, sort_keys=True, indent=2) if args.json else describe(report))
    if preview:
        return
    if getattr(args, "stage", False):
        if "service" not in report:
            raise ValueError("There is no active service customization.")
        if input("Type stage to write this draft to the working tree: ") != "stage":
            raise ValueError("Staging cancelled.")
        if review() != (proposed, report):
            raise ValueError("Review changed. Run cloudbloc upgrade --plan again.")
        service_draft.stage(LOCK, proposed, report["service"])
        return
    if "service" in report:
        detail = report["service"]
        if detail["upstream_changed"] and detail["merge_status"] != "draft":
            raise ValueError("Review cloudbloc upgrade --plan and use cloudbloc upgrade --stage first.")
        if not detail["compatible"]:
            raise ValueError(detail["issue"])
    if not report["changed"]:
        return
    if input("Replace cloudbloc.lock only? Type upgrade to confirm: ") != "upgrade":
        raise ValueError("Upgrade cancelled.")
    if review() != (proposed, report):
        raise ValueError("Review changed. Run cloudbloc upgrade --plan again.")
    save(proposed)
    if report.get("service", {}).get("merge_status") == "draft":
        service_draft.RECEIPT.unlink()
    print("Updated cloudbloc.lock. Run cloudbloc plan before deployment.")
