"""Resolve the Appbloc workload once for inspection, planning and deployment."""

import json
from dataclasses import asdict, dataclass, replace
from pathlib import Path

from project import CONFIG, SourceApp, Workload

OVERRIDE = Path("overrides/appbloc.json")
EDITABLE = frozenset({"memory_mib", "container_port", "health_path"})


def unique_fields(pairs: list[tuple[str, object]]) -> dict:
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError(f"Duplicate override field {key}.")
        result[key] = value
    return result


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

    def describe(self, *, machine: bool) -> str:
        values = asdict(self.app)
        if machine:
            return json.dumps({"appbloc": values, "sources": self.sources}, indent=2, sort_keys=True)
        return "\n".join(f"{key} = {value} ({self.sources[key]})" for key, value in values.items())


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
