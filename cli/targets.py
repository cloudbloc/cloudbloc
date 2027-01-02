"""Trusted, in-tree targets. A project selects a target, never a Python import or source path."""

from collections.abc import Callable
from dataclasses import dataclass
from functools import partial
from pathlib import Path

import kube_inputs
from customization import kube_contract, service_contract

ROOT = Path(__file__).resolve().parents[1]


@dataclass(frozen=True)
class Target:
    product: str
    runtime: str
    filename: str
    editable: tuple[str, ...]
    validate: Callable[[str, str], dict]

    @property
    def key(self) -> str:
        return f"{self.product}/{self.runtime}"

    @property
    def module(self) -> Path:
        return ROOT / "blocs" / self.product / "terraform" / self.runtime

    @property
    def upstream(self) -> Path:
        return self.module / self.filename

    @property
    def override(self) -> Path:
        return Path("overrides") / self.key / self.filename

    @property
    def command(self) -> str:
        return f"cloudbloc customize {self.product} --target {self.runtime}"


CLOUD_RUN = Target(
    "appbloc", "cloud-run", "service.tf",
    ("labels", "template.timeout", "template.max_instance_request_concurrency"),
    service_contract.validate,
)

KUBERNETES = {
    product: Target(
        product, "kubernetes", "main.tf",
        tuple(f"spec.{name}" for name in kube_contract.LIMITS),
        partial(kube_contract.validate, spec.deployment),
    )
    for product, spec in kube_inputs.PRODUCTS.items()
}

TARGETS = {target.key: target for target in (CLOUD_RUN, *KUBERNETES.values())}


def lookup(key: str) -> Target:
    if key not in TARGETS:
        raise ValueError("Unsupported product and runtime combination.")
    return TARGETS[key]


def standalone(config: dict) -> Target | None:
    """Keep each standalone stateful workload in its own project."""
    for product in KUBERNETES:
        if product in config:
            if set(config) != {"gcp", product} or config["gcp"] is not None:
                raise ValueError("Use a separate project for each standalone Kubernetes workload.")
            return KUBERNETES[product]
    return None
