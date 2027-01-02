"""Three-way preview for one file. No Terraform, cloud credentials or Git index writes."""

import difflib
import subprocess
import tempfile
from dataclasses import dataclass
from pathlib import Path

import customization
import rendering
from targets import CLOUD_RUN, Target, lookup


def difference(before: bytes, after: bytes, source: str, result: str) -> str:
    return "".join(difflib.unified_diff(
        before.decode().splitlines(keepends=True), after.decode().splitlines(keepends=True),
        fromfile=source, tofile=result,
    ))


def merge(base: bytes, local: bytes, upstream: bytes) -> tuple[bytes, int]:
    if upstream == base or upstream == local:
        return local, 0
    if local == base:
        return upstream, 0
    with tempfile.TemporaryDirectory() as folder:
        names = ["project", "base", "upstream"]
        for name, content in zip(names, (local, base, upstream)):
            (Path(folder) / name).write_bytes(content)
        result = subprocess.run(
            ["git", "merge-file", "--stdout", "--diff3", *names],
            cwd=folder, capture_output=True, timeout=15,
        )
    if not 0 <= result.returncode <= 127 or (result.returncode and b"<<<<<<< " not in result.stdout):
        raise ValueError("Git could not merge the service. Check the input files and Git installation.")
    return result.stdout, result.returncode


@dataclass(frozen=True)
class Preview:
    base: bytes
    local: bytes
    upstream: bytes
    candidate: bytes
    conflicts: int
    staged: bool = False
    reviewed_sha256: str | None = None
    target: Target = CLOUD_RUN

    @property
    def changed(self) -> bool:
        return self.base != self.upstream

    def report(self) -> dict:
        issue = None
        if self.conflicts:
            issue = "Resolve the conflict markers before accepting the upgrade."
        else:
            try:
                self.target.validate(self.upstream.decode(), self.candidate.decode())
            except ValueError as exc:
                issue = str(exc)
        if self.staged:
            status = "draft"
        elif self.conflicts:
            status = "conflict"
        elif self.changed:
            status = "clean"
        else:
            status = "current"
        return {
            "target": self.target.key,
            "path": str(self.target.override),
            "base_sha256": rendering.digest(self.base),
            "local_changed": rendering.digest(self.local) != (self.reviewed_sha256 or rendering.digest(self.base)),
            "local_sha256": rendering.digest(self.local),
            "upstream_sha256": rendering.digest(self.upstream),
            "candidate_sha256": rendering.digest(self.candidate),
            "merge_status": status,
            "conflicts": self.conflicts,
            "compatible": issue is None,
            "issue": issue,
            "upstream_changed": self.changed,
            "local_diff": difference(self.base, self.local, "base", "project"),
            "upstream_diff": difference(self.base, self.upstream, "base", "upstream"),
            "candidate_diff": difference(self.upstream, self.candidate, "upstream", "candidate"),
        }


def preview(record: dict, *, staged: bool = False) -> Preview:
    target = lookup(record["target"])
    customization.check_path(target)
    base = record["base"].encode()
    local = target.override.read_bytes()
    upstream = target.upstream.read_bytes()
    if staged:
        candidate, conflicts = local, local.count(b"<<<<<<< ")
    else:
        candidate, conflicts = merge(base, local, upstream)
    return Preview(base, local, upstream, candidate, conflicts, staged, record.get("reviewed_sha256"), target)


def describe(report: dict) -> str:
    lines = [f"{report['target']} ({report['path']}): {report['merge_status']}"]
    for key, label in (("local_diff", "Project changes"), ("upstream_diff", "Upstream changes"),
                       ("candidate_diff", "Proposed changes over new upstream")):
        if report[key] and (key != "candidate_diff" or report["upstream_changed"]):
            lines.extend([label, report[key].rstrip()])
    if report["issue"]:
        lines.append(report["issue"])
    return "\n".join(lines)
