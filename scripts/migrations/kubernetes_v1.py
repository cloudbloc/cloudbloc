"""Print reviewed import candidates from terraform show -json. Never apply changes."""
import argparse
import json
import re
import sys
from pathlib import Path

TARGETS = {"appbloc": "gke", "obsbloc": "gke", "searchbloc": "gke", "dropbloc": "kubernetes"}
CATALOG = Path(__file__).resolve().parents[2] / "blocs"


def old_addresses(product: str) -> set[str]:
    migration = CATALOG / product / "terraform" / TARGETS[product] / "migration.tf"
    return set(re.findall(r"(?m)^  from\s*=\s*(kubernetes_\w+\.\w+)$", migration.read_text()))


def imports(state: dict, product: str, label: str) -> list[str]:
    """Support direct child modules with singleton or count-indexed resources."""
    if not re.fullmatch(r"[A-Za-z_][A-Za-z0-9_-]*", label):
        raise ValueError("Expected a single module label")
    prefix = f"module.{label}"
    children = state["values"]["root_module"].get("child_modules", [])
    modules = [child for child in children if child["address"] == prefix]
    if len(modules) != 1:
        raise ValueError("Expected one matching module in state")
    resources = modules[0]["resources"]
    existing = {resource["address"] for resource in resources}
    allowed = old_addresses(product)
    blocks = []
    for resource in resources:
        kind, name = resource["type"], resource["name"]
        if resource["mode"] != "managed" or f"{kind}.{name}" not in allowed:
            continue
        index = resource.get("index")
        if index is not None and (type(index) is not int or index < 0):
            raise ValueError("Only numeric count indexes are supported")
        suffix = "" if index is None else f"[{index}]"
        source = f"{prefix}.{kind}.{name}{suffix}"
        target = f"{prefix}.{kind}_v1.{name}{suffix}"
        if resource["address"] != source or target in existing:
            raise ValueError("Unexpected source or occupied destination")
        identifier = resource["values"]["id"]
        if not re.fullmatch(r"[a-z0-9.-]+(?:/[a-z0-9.-]+)?", identifier):
            raise ValueError("Review nonstandard Kubernetes IDs manually")
        blocks.append(f'import {{\n  to = {target}\n  id = "{identifier}"\n}}\n')
    if not blocks:
        raise ValueError("No eligible legacy addresses found")
    return sorted(blocks)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("product", choices=TARGETS)
    parser.add_argument("--module", help="Root module call label, defaults to product")
    args = parser.parse_args()
    try:
        blocks = imports(json.load(sys.stdin), args.product, args.module or args.product)
    except (ValueError, KeyError, TypeError) as exc:
        # State may contain secrets. Never echo failed input.
        raise SystemExit("Check module name, state format and existing addresses.") from exc
    print("\n".join(blocks), end="")


if __name__ == "__main__":
    main()
