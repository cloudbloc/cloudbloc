"""One stateless HTTP workload shared by local Docker and Cloud Run."""

import json
import re
from dataclasses import asdict, dataclass
from pathlib import Path

import targets

CONFIG = Path("cloudbloc.json")
WORK = Path(".cloudbloc")
ROOT = Path(__file__).resolve().parents[1]
DEFAULT_MEMORY_MIB = 512
DEMO = "docker.io/library/nginx@sha256:83cc137be6094da4a311e2882a048eb15d463ff06250f4c05dd611d27468bdce"
IMAGE = r"[a-z0-9][a-z0-9./_-]*@sha256:[a-f0-9]{64}"


@dataclass(frozen=True)
class Workload:
    app_name: str
    image: str
    container_port: int
    health_path: str = "/"
    memory_mib: int = DEFAULT_MEMORY_MIB

    def __post_init__(self) -> None:
        validate_http(self.app_name, self.container_port, self.health_path, self.memory_mib)
        if not re.fullmatch(IMAGE, self.image):
            raise ValueError("Use an image pinned by digest, like nginx@sha256:…")


@dataclass(frozen=True)
class SourceApp:
    app_name: str
    container_port: int
    health_path: str
    dockerfile: str
    memory_mib: int = DEFAULT_MEMORY_MIB

    def __post_init__(self) -> None:
        validate_http(self.app_name, self.container_port, self.health_path, self.memory_mib)
        if self.dockerfile != "Dockerfile":
            raise ValueError("Only the project root Dockerfile is supported.")


def validate_http(app_name: str, container_port: int, health_path: str, memory_mib: int) -> None:
    if type(memory_mib) is not int or memory_mib not in (512, 1024, 2048):
        raise ValueError("Use memory_mib of 512, 1024 or 2048.")
    if not re.fullmatch(r"[a-z][a-z0-9-]{0,24}[a-z0-9]", app_name):
        raise ValueError("Use a lowercase application name of 2–26 characters.")
    if type(container_port) is not int or not 1 <= container_port <= 65535:
        raise ValueError("Container port must be an integer from 1 to 65535.")
    if not re.fullmatch(r"/[A-Za-z0-9_./-]*", health_path):
        raise ValueError("Use a health path like /healthz.")


def cloud_settings(project: str, region: str, enable_apis: bool) -> dict:
    if type(enable_apis) is not bool:
        raise ValueError("Expected a boolean for API management.")
    if not re.fullmatch(r"[a-z][a-z0-9-]{4,28}[a-z0-9]", project):
        raise ValueError("Provide a GCP project ID with --project.")
    if not re.fullmatch(r"[a-z]+-[a-z]+[0-9]+", region):
        raise ValueError("Provide a GCP region like us-central1.")
    return dict(project_id=project, region=region, manage_project_services=enable_apis)


def initialize(cloud: dict | None) -> None:
    with CONFIG.open("x") as config:
        json.dump({"gcp": cloud}, config, indent=2)
        config.write("\n")


def unique_fields(pairs: list[tuple[str, object]]) -> dict:
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError(f"Duplicate field {key}.")
        result[key] = value
    return result


def settings() -> tuple[dict, dict | None]:
    data = json.loads(CONFIG.read_text(), object_pairs_hook=unique_fields)
    if not isinstance(data, dict) or set(data) - {"gcp", "appbloc", "agentbloc", "promotion", "environments", *targets.KUBERNETES}:
        raise ValueError("Unsupported project setting.")
    if "agentbloc" in data and data["agentbloc"] is not True:
        raise ValueError("Expected agentbloc registration to be true.")
    cloud = data["gcp"]
    if cloud is not None:
        if not isinstance(cloud, dict) or set(cloud) != {"project_id", "region", "manage_project_services"}:
            raise ValueError("Expected only project_id, region and manage_project_services in gcp.")
        cloud = cloud_settings(cloud["project_id"], cloud["region"], cloud["manage_project_services"])
    targets.standalone(data)
    return data, cloud


def add(app: Workload | SourceApp) -> None:
    data, cloud = settings()
    if cloud and isinstance(app, SourceApp):
        raise ValueError("Cloud Run requires --image with a published digest.")
    if "appbloc" in data:
        raise ValueError("Already configured. Edit cloudbloc.json to update the image.")
    data["appbloc"] = asdict(app)
    # Leave inherited memory out of the project. Release records retain the resolved value.
    if app.memory_mib == DEFAULT_MEMORY_MIB:
        del data["appbloc"]["memory_mib"]
    CONFIG.write_text(json.dumps(data, indent=2) + "\n")


def cloud_workspace(cloud: dict, *, named: bool) -> Path:
    """Keep pre-profile state in place and route new profiles by project ID."""
    project_id = cloud["project_id"]
    targets = WORK / "targets"
    scoped = targets / project_id
    legacy = WORK / "gcp"
    inputs = legacy / "workload.auto.tfvars.json"
    for path in (WORK, targets, scoped, legacy, inputs):
        if path.is_symlink():
            raise ValueError("Refusing a linked cloud workspace.")
    if inputs.exists():
        previous = json.loads(inputs.read_text(), object_pairs_hook=unique_fields)
        owner = previous["project_id"]
        cloud_settings(owner, previous["region"], previous["manage_project_services"])
        if owner == project_id:
            if (scoped / "gcp").exists():
                raise ValueError("Conflicting workspaces for this project. Reconcile state first.")
            return WORK
    elif legacy.exists() and any(legacy.iterdir()):
        raise ValueError("Restore missing cloud workspace inputs before continuing.")
    if named or scoped.exists():
        return scoped
    return WORK


def workspace() -> Path:
    if WORK.is_symlink():
        raise ValueError("Use a local .cloudbloc directory, not a symbolic link.")
    WORK.mkdir(mode=0o700, exist_ok=True)
    ignore = WORK / ".gitignore"
    if ignore.is_symlink():
        raise ValueError("Refusing a linked workspace ignore file.")
    ignore.write_text("*\n")
    return WORK
