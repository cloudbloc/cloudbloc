"""Deployment timing and rollout history for standalone Kubernetes workloads."""

from __future__ import annotations

import re
from typing import TYPE_CHECKING

from .hcl_contract import ResourceContract, source

if TYPE_CHECKING:
    from lark import Tree

LIMITS = {
    "min_ready_seconds": (0, 300),
    "revision_history_limit": (1, 10),
    "progress_deadline_seconds": (60, 3600),
}


def _integer(text: str, key: str, expression: Tree) -> int:
    raw = source(text, expression)
    minimum, maximum = LIMITS[key]
    if not re.fullmatch("0|[1-9][0-9]{0,3}", raw) or not minimum <= int(raw) <= maximum:
        raise ValueError(f"Use an integer from {minimum} to {maximum} for {key}.")
    return int(raw)


def validate(name: str, upstream: str, custom: str) -> dict:
    contract = ResourceContract("kubernetes_deployment_v1", name, {"spec": LIMITS}, _integer)
    edits = contract.validate(upstream, custom)
    if edits.get("progress_deadline_seconds", 600) <= edits.get("min_ready_seconds", 0):
        raise ValueError("Progress deadline must exceed readiness time.")
    return edits
