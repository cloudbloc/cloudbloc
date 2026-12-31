"""Coordinate local source releases and recovery under one project lock."""

import fcntl
import json
import re
import subprocess
from dataclasses import asdict, dataclass
from pathlib import Path

import doctor
import local
from build import build_image
from detection import dockerfile
from project import SourceApp, workspace


@dataclass(frozen=True)
class Release:
    app: SourceApp
    image: str
    port: int

    def __post_init__(self) -> None:
        local.validate_port(self.port)
        if not isinstance(self.image, str) or not re.fullmatch(r"cloudbloc-local:[0-9a-f]{64}", self.image):
            raise ValueError("Invalid local release image.")


def read_release(record: Path) -> Release | None:
    try:
        data = json.loads(record.read_text())
        if not isinstance(data, dict) or set(data) != {"app", "image", "port"}:
            raise ValueError("Unexpected release fields.")
        # Older records predate configurable memory and always used 512 MiB.
        app = {"memory_mib": 512, **data["app"]}
        return Release(SourceApp(**app), data["image"], data["port"])
    except FileNotFoundError:
        return None
    except (ValueError, TypeError) as exc:
        raise ValueError(f"Invalid saved release. Restore {record} before updating.") from exc


def start(file: Path, release: Release) -> None:
    local.start(file, release.app, release.port, built_image=release.image)


def deploy(file: Path, record: Path, release: Release, previous: Release | None) -> None:
    # Check storage before changing Compose. Publish only after HTTP readiness.
    with local.staged_json(record, asdict(release)) as pending:
        try:
            start(file, release)
            pending.replace(record)
        except (OSError, RuntimeError, subprocess.CalledProcessError) as failure:
            if previous is None:
                raise RuntimeError(
                    f"First deployment failed ({failure}). Inspect the app or run cloudbloc down."
                ) from failure
            try:
                start(file, previous)
            except (OSError, RuntimeError, subprocess.CalledProcessError) as rollback:
                raise RuntimeError(f"Update failed ({failure}). Rollback also failed ({rollback}).") from rollback
            raise RuntimeError(f"Update failed ({failure}). Restored previous healthy release.") from failure


def run(action: str, app: SourceApp, port: int) -> None:
    if action not in {"plan", "render", "deploy", "down"}:
        raise ValueError("Unknown local operation.")
    local.validate_port(port)
    if action in ("plan", "render"):
        dockerfile()
        preview = {"target": "local", "bind": "127.0.0.1", "app": asdict(app), "port": port}
        print(json.dumps(preview, indent=2))
        return

    work = workspace()
    file = work / "compose.json"
    record = work / "source-release.json"
    with (work / "source.lock").open("a") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        previous = read_release(record) if action == "deploy" else None
        doctor.check_local_socket()
        doctor.check()
        if action == "down":
            local.stop(file)
            record.unlink(missing_ok=True)
            return
        release = Release(app, build_image(), port)
        deploy(file, record, release, previous)
        print(f"Ready at http://127.0.0.1:{port}")
