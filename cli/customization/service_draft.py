"""Stage an explicitly requested draft in the customer's working tree."""

import json
import subprocess
import tempfile
from pathlib import Path

import project
import rendering

from . import service_merge
from .source import check_path

RECEIPT = project.WORK / "service-upgrade.json"


def identity(lock: Path, upstream: dict) -> dict:
    return {
        "lock": rendering.digest(lock.read_bytes()),
        "installed": upstream["components"],
    }


def pending(lock: Path, upstream: dict) -> bool:
    if project.WORK.is_symlink() or RECEIPT.is_symlink():
        raise ValueError("Refusing linked upgrade workspace.")
    if not RECEIPT.exists():
        return False
    if json.loads(RECEIPT.read_text()) != identity(lock, upstream):
        raise ValueError(f"Stale draft. Preserve edits and review {RECEIPT} before starting over.")
    return True


def require_committed(path: Path, content: bytes) -> None:
    """Protect untracked, staged and unstaged edits, including ignored files."""
    head = subprocess.run(["git", "show", f"HEAD:./{path}"], capture_output=True)
    index = subprocess.run(["git", "show", f":./{path}"], capture_output=True)
    if head.returncode or index.returncode or head.stdout != content or index.stdout != content:
        raise ValueError(f"Commit {path} on your review branch before staging.")


def stage(lock: Path, upstream: dict, detail: dict) -> None:
    if not detail.get("upstream_changed") or pending(lock, upstream):
        raise ValueError("No new service upgrade to stage. Run cloudbloc upgrade --plan.")
    if not detail["compatible"] and not detail["conflicts"]:
        raise ValueError(detail["issue"])
    record = upstream["service"]
    preview = service_merge.preview(record)
    source = preview.target.override
    if preview.report() != detail:
        raise ValueError("Service preview changed. Review again.")
    token = identity(lock, upstream)
    require_committed(source, preview.local)
    require_committed(lock, lock.read_bytes())
    project.workspace()
    with tempfile.TemporaryDirectory(dir=project.WORK) as directory:
        candidate = Path(directory) / source.name
        candidate.write_bytes(preview.candidate)
        check_path(preview.target)
        if source.read_bytes() != preview.local or token != identity(lock, upstream):
            raise ValueError("Inputs changed while staging.")
        # Write the draft first. A failed receipt write leaves the lock stale
        # and the original recoverable from Git. No branch or index changes.
        candidate.replace(source)
        with RECEIPT.open("x") as stream:
            json.dump(token, stream, sort_keys=True)
    print(f"Draft written to {source}. Review git diff and resolve conflicts, then run cloudbloc upgrade.")
