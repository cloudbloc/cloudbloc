"""Render one standalone module with caller-owned cluster bindings."""

import json
from pathlib import Path

import configuration
import kube_inputs
import project
import rendering
import targets

PROVIDER = """
variable "context" {
  type     = string
  nullable = false
  validation {
    condition     = length(trimspace(var.context)) > 0
    error_message = "Select a Kubernetes context explicitly."
  }
}
variable "kubeconfig" {
  type     = string
  nullable = false
  validation {
    condition     = length(trimspace(var.kubeconfig)) > 0
    error_message = "Select a kubeconfig explicitly."
  }
}
provider "kubernetes" {
  config_path    = pathexpand(var.kubeconfig)
  config_context = var.context
}
"""


def _sources(product: str, inputs: dict, content: bytes) -> dict[str, bytes]:
    """Render the validated module inputs without consulting example roots or state."""
    module = targets.KUBERNETES[product].module
    files = rendering.module_files(module, product)
    files[f"{product}/main.tf"] = content
    files["providers.tf"] = files[f"{product}/versions.tf"] + PROVIDER.encode()
    root = {
        "module": {product: {"source": f"./{product}", **inputs}},
        "output": {"endpoint": {"value": "${module." + product + ".endpoint}"}},
    }
    files["main.tf.json"] = json.dumps(root, indent=2, sort_keys=True).encode()
    return files


def workspace(product: str) -> Path:
    return project.WORK / "kubernetes" / product


def install(product: str, spec: dict, content: bytes) -> Path:
    if product not in targets.KUBERNETES:
        raise ValueError("Unsupported Kubernetes module.")
    inputs, _ = configuration.kubernetes(product, spec)
    files = _sources(product, inputs, content)
    target = workspace(product)
    if project.WORK.is_symlink() or target.parent.is_symlink():
        raise ValueError("Refusing a linked Kubernetes workspace.")
    current = rendering.existing(target, product)
    if target.exists() and any(target.iterdir()):
        if not (target / rendering.MANIFEST).is_file() or "main.tf.json" not in current:
            raise ValueError("Refusing to adopt an existing Kubernetes workspace.")
        rendering.verify_manifest(target, current)
        previous = json.loads(current["main.tf.json"])["module"][product]
        if bindings(product, inputs) != bindings(product, previous):
            raise ValueError("Cluster bindings changed. Review the migration separately.")
    project.workspace()
    rendering.write_files(target, product, files, set(current))
    return target


def bindings(product: str, inputs: dict) -> tuple:
    """Changing a claim, identity or Secret is a migration, even on a no-replace plan."""
    keys = ("namespace", "name", *kube_inputs.PRODUCTS[product].bindings)
    return tuple(inputs.get(key) for key in keys) + ((inputs.get("snapshots") or {}).get("claim"),)
