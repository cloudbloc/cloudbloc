"""Offline review of the installed Cloudbloc bundle used by a project."""

from dataclasses import asdict
import hashlib
import json
import re
import tempfile
from pathlib import Path

import configuration
import customization
import project
import rendering
import service_merge

LOCK = Path("cloudbloc.lock")
COMPONENTS = {
    "cli": ("cli/cloudbloc", "cli/*.py", "cli/requirements-customize.txt"),
    "appbloc": ("blocs/appbloc/terraform/cloud-run/*.tf", "examples/gcp/appbloc/cloud-run/*.tf"),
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
                    and "appbloc" in parts
                    and customization.valid(data["service"])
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
        if "appbloc" not in proposed["components"]:
            raise ValueError("Restore the registered Appbloc before reviewing a custom lock.")
        proposed.update(schema=2, service=record)
    old, new = locked["components"], proposed["components"]
    changes = {
        name: {"before": old.get(name), "after": new.get(name)}
        for name in COMPONENTS if old.get(name) != new.get(name)
    }
    report = {"changed": locked != proposed, "changes": changes}
    record = locked.get("service")
    if record and record["active"]:
        detail = service_merge.preview(record).report()
        report["service"] = detail
        report["changed"] |= detail["upstream_changed"]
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
        lines.append("Preserved overrides: " + (", ".join(report["overrides"]) or "none"))
    if "service" in report:
        lines.append(service_merge.describe(report["service"]))
    return "\n".join(lines)


def save(data: dict) -> None:
    with tempfile.TemporaryDirectory(dir=".") as directory:
        staged = Path(directory) / LOCK
        staged.write_text(json.dumps(data, sort_keys=True, indent=2) + "\n")
        staged.replace(LOCK)


def service() -> customization.Service:
    return customization.resolve((read() or {}).get("service"))


def customize(*, reset: bool) -> None:
    config, _ = project.settings()
    if "appbloc" not in config:
        raise ValueError("Run cloudbloc add appbloc first.")
    configuration.resolve(config["appbloc"])
    if not reset:
        enforce()
    locked = read() or candidate(config)
    record = customization.select(locked.get("service"), locked["components"]["appbloc"], reset=reset)
    save({**locked, "schema": 2, "service": record})
    if reset:
        print(f"Using upstream. Kept {customization.FILE}.")
    else:
        print(f"Edit {customization.FILE} and commit it with {LOCK}.")


def run(args) -> None:
    if args.action == "lock":
        if read() is not None:
            raise ValueError("Already locked. Run cloudbloc upgrade --plan.")
        config, _ = project.settings()
        if "appbloc" in config:
            configuration.resolve(config["appbloc"])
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
    if "service" in report:
        detail = report["service"]
        if detail["upstream_changed"]:
            raise ValueError("Service review required. Keep the previous revision until reconciled.")
        if not detail["compatible"]:
            raise ValueError(detail["issue"])
    if not report["changed"]:
        return
    if input("Replace cloudbloc.lock only? Type upgrade to confirm: ") != "upgrade":
        raise ValueError("Upgrade cancelled.")
    if review() != (proposed, report):
        raise ValueError("Review changed. Run cloudbloc upgrade --plan again.")
    save(proposed)
    print("Updated cloudbloc.lock. Run cloudbloc plan before deployment.")
