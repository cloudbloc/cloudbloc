"""Deterministic checks of declared Cloud Run intent. No provider or container calls."""

from pathlib import Path

import project
from detection import dockerfile

# Snapshot of https://docs.cloud.google.com/run/docs/locations for offline review.
REGIONS = frozenset("""
africa-south1 asia-east1 asia-east2 asia-northeast1 asia-northeast2 asia-northeast3
asia-south1 asia-south2 asia-southeast1 asia-southeast2 asia-southeast3
australia-southeast1 australia-southeast2 europe-central2 europe-north1 europe-north2
europe-southwest1 europe-west1 europe-west2 europe-west3 europe-west4 europe-west6
europe-west8 europe-west9 europe-west10 europe-west12 me-central1 me-central2 me-west1
northamerica-northeast1 northamerica-northeast2 northamerica-south1 southamerica-east1
southamerica-west1 us-central1 us-east1 us-east4 us-east5 us-south1 us-west1 us-west2
us-west3 us-west4
""".split())


def declares_volume(path: Path) -> bool:
    """Flag explicit VOLUME instructions, ignoring unrelated earlier build stages."""
    stages = {}
    current = None
    volume = False
    for line in path.read_text().splitlines():
        fields = line.lower().split()
        if not fields:
            continue
        if fields[0] == "from":
            if current:
                stages[current] = volume
            base = next((word for word in fields[1:] if not word.startswith("--")), "")
            volume = stages.get(base, False)
            current = fields[-1] if len(fields) >= 4 and fields[-2] == "as" else None
        elif fields[0] == "volume":
            volume = True
    return volume


def warnings(app: project.SourceApp | project.Workload, region: str, repository: str | None) -> dict[str, str]:
    issues = {}
    if region not in REGIONS:
        issues["region_unrecognized"] = "Region absent from the offline Cloud Run list. Verify it before promotion."
    if app.health_path == "/":
        issues["root_probe"] = "The probe uses /. Confirm it returns success or configure a dedicated health path."
    if isinstance(app, project.SourceApp):
        if declares_volume(dockerfile()):
            issues["volume_declared"] = "Dockerfile declares VOLUME. Move persistent data outside the container."
        if not repository:
            issues["repository_missing"] = "Set promotion.repository before publishing the tested build."
    return issues
