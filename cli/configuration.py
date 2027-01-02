"""Resolve the Appbloc workload once for inspection, planning and deployment."""

import json
from dataclasses import asdict, dataclass, replace
from pathlib import Path

from project import CONFIG, SourceApp, Workload, unique_fields

OVERRIDE = Path("overrides/appbloc.json")
EDITABLE = frozenset({"memory_mib", "container_port", "health_path"})


def read_overrides() -> dict:
    if OVERRIDE.parent.is_symlink() or OVERRIDE.is_symlink():
        raise ValueError(f"Refusing a linked {OVERRIDE}.")
    try:
        data = json.loads(OVERRIDE.read_text(), object_pairs_hook=unique_fields)
    except FileNotFoundError:
        return {}
    except ValueError as error:
        raise ValueError(f"{OVERRIDE}: {error}") from error
    if not isinstance(data, dict) or set(data) - EDITABLE:
        raise ValueError(f"{OVERRIDE} accepts only {', '.join(sorted(EDITABLE))}.")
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
    try:
        app = replace(base, **overrides)
    except (TypeError, ValueError) as error:
        raise ValueError(f"{OVERRIDE}: {error}") from error
    sources.update({key: str(OVERRIDE) for key in overrides})
    return Resolution(app, sources)
