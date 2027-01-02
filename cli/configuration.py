"""Apply project overrides to validated workload settings."""

import json
from dataclasses import asdict, dataclass, replace
from pathlib import Path

import kube_inputs
from project import CONFIG, SourceApp, Workload, unique_fields

OVERRIDE = Path("overrides/appbloc.json")
EDITABLE = frozenset({"memory_mib", "container_port", "health_path"})


def read_overrides() -> dict:
    return load_overrides(OVERRIDE, EDITABLE)


def load_overrides(path: Path, editable: frozenset[str]) -> dict:
    if path.parent.is_symlink() or path.is_symlink():
        raise ValueError(f"Refusing a linked {path}.")
    try:
        data = json.loads(path.read_text(), object_pairs_hook=unique_fields)
    except FileNotFoundError:
        return {}
    except ValueError as error:
        raise ValueError(f"{path}: {error}") from error
    if not isinstance(data, dict) or set(data) - editable:
        raise ValueError(f"{path} accepts only {', '.join(sorted(editable))}.")
    return data


@dataclass(frozen=True)
class Resolution:
    app: SourceApp | Workload
    sources: dict[str, str]

    def describe(self, *, machine: bool, service: dict) -> str:
        values = asdict(self.app)
        if machine:
            return json.dumps({"appbloc": values, "sources": self.sources, "service": service}, indent=2, sort_keys=True)
        lines = [f"{key} = {value} ({self.sources[key]})" for key, value in values.items()]
        lines.append(f"Cloud Run service: {service['source']}")
        if service["customized"]:
            lines.append(f"Service settings: {service['settings']}")
        return "\n".join(lines)


def resolve(spec: dict) -> Resolution:
    base = SourceApp(**spec) if "dockerfile" in spec else Workload(**spec)
    sources = {key: str(CONFIG) if key in spec else "default" for key in asdict(base)}
    overrides = read_overrides()
    if not overrides:
        return Resolution(base, sources)
    try:
        app = replace(base, **overrides)
    except (TypeError, ValueError) as error:
        raise ValueError(f"{OVERRIDE}: {error}") from error
    sources.update({key: str(OVERRIDE) for key in overrides})
    return Resolution(app, sources)


def kubernetes(product: str, spec: dict) -> tuple[dict, dict]:
    """Apply a small project override after validating the original bindings."""
    path = Path("overrides") / f"{product}.json"
    overrides = load_overrides(path, kube_inputs.PRODUCTS[product].editable)
    values = kube_inputs.validate(product, spec)
    if overrides:
        values = kube_inputs.validate(product, {**values, **overrides})
    return values, overrides
