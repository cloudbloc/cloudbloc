"""Compare a standalone Terraform caller with the rendered root against the same mock state."""

import json
import sys
import tempfile
from pathlib import Path

from terraform_mock import plans

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "cli"))
import kube_inputs
import kube_render


def prepare(root: Path, module: Path) -> None:
    product = module.parent.parent.name
    example = ROOT / "cli/examples" / f"{product}.json"
    inputs = json.loads(example.read_text())
    if product == "obsbloc":
        inputs["metrics_claim"] = "metrics"
    else:
        inputs["snapshots"] = {"claim": "snapshots"}
    # The baseline uses the canonical module directly, including its default name.
    baseline = {f"{product}/{path.name}": path.read_bytes() for path in module.glob("*.tf")}
    baseline["main.tf.json"] = json.dumps({
        "module": {product: {"source": f"./{product}", **inputs}},
        "output": {"endpoint": {"value": "${module." + product + ".endpoint}"}},
    }).encode()
    upstream = baseline[f"{product}/main.tf"]
    edited = upstream.replace(b"replicas = 1", b"replicas = 1\n    min_ready_seconds = 12")
    bound = kube_inputs.validate(product, inputs)
    versions = baseline[f"{product}/versions.tf"]
    fixture = 'mock_provider "kubernetes" {}\n'
    for name, files in (
        ("baseline", baseline),
        ("copy", kube_render._sources(product, bound, upstream)),
        ("edit", kube_render._sources(product, bound, edited)),
    ):
        files["providers.tf"] = versions  # Use the test provider, never a cluster context.
        for relative, content in files.items():
            path = root / name / relative
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(content)
        command = "apply" if name == "baseline" else "plan"
        fixture += f'''
run "{name}" {{
  command = {command}
  state_key = "upgrade"
  module {{ source = "./{name}" }}
}}
'''
    (root / "upgrade.tftest.hcl").write_text(fixture)


def verify(name: str, plan: dict) -> None:
    assert plan["output_changes"]["endpoint"]["actions"] == ["no-op"]
    updated = []
    for resource in plan["resource_changes"]:
        change = resource["change"]
        if name == "edit" and resource["type"] == "kubernetes_deployment_v1":
            assert change["actions"] == ["update"], change["actions"]
            before = change["before"]
            before["spec"][0]["min_ready_seconds"] = 12
            assert before == change["after"], "Unexpected changes beyond readiness"
            updated.append(resource["address"])
        else:
            assert change["actions"] == ["no-op"], (resource["address"], change["actions"])
    assert len(updated) == (1 if name == "edit" else 0)


def main(module: Path, mirror: Path) -> None:
    with tempfile.TemporaryDirectory() as directory:
        root = Path(directory)
        prepare(root, module)
        reports = plans(root, mirror)
        assert set(reports) == {"copy", "edit"}
        for name, report in reports.items():
            verify(name, report)
    print(f"{module.parent.parent.name}: same resources, edit changes only readiness")


if __name__ == "__main__":
    main(Path(sys.argv[1]), Path(sys.argv[2]))
