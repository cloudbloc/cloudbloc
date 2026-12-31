"""Plan first. Only an explicit apply targets the local single-node K3s cluster."""
import json
import shutil
import subprocess
import tempfile

from build import tested_images
from project import PRIVATE, ROOT, settings

STATE = PRIVATE / "terraform"


def terraform(*args: str, capture=False) -> bytes:
    return subprocess.run(
        ["terraform", *args], cwd=STATE, check=True, capture_output=capture
    ).stdout


def configure(config: dict, base: str, images: dict[str, str]) -> None:
    STATE.mkdir(parents=True, exist_ok=True)
    module = ROOT / "terraform/kubernetes"
    for source in module.glob("*.tf"):
        shutil.copyfile(source, STATE / source.name)
    variables = {key: config[key] for key in ("edge", "namespace", "connector_image", "enabled")}
    references = config.get("adapter_secrets", {})
    if set(references) - images.keys():
        raise ValueError("Unknown adapter in adapter_secrets.")
    variables.update(image=base, adapters={
        name: {"image": image, "secret_ref": references.get(name)}
        for name, image in images.items()
    })
    (STATE / "inputs.auto.tfvars.json").write_text(json.dumps(variables))


def import_images(images: list[str]) -> None:
    with tempfile.TemporaryFile() as archive:
        subprocess.run(["docker", "save", *images], stdout=archive, check=True)
        archive.seek(0)
        subprocess.run(["k3s", "ctr", "-n", "k8s.io", "images", "import", "-"],
                       stdin=archive, check=True)


def deploy(apply: bool, *, expected: dict | None = None) -> None:
    config = settings()
    if expected is not None and expected != config:
        raise ValueError("Configuration changed. Review the target again.")
    namespace = config["namespace"]
    if not all(config["edge"].values()):
        raise ValueError("Complete the edge settings first.")
    base, images = tested_images()
    configure(config, base, images)
    terraform("init", "-input=false")
    terraform("validate")
    terraform("plan", "-input=false", "-out=review.plan")
    if not apply:
        print("Plan only. Run agentbloc deploy --apply to review and deploy.")
        return

    cluster = ["k3s", "kubectl", "-n", namespace]
    required = ["agentbloc-gateway", "agentbloc-tunnel", *config.get("adapter_secrets", {}).values()]
    subprocess.run([*cluster, "get", "secret", *required, "-o", "name"], check=True)
    print(f"Local K3s namespace {namespace}, enabled={config['enabled']}, adapters={list(images)}")
    host = config["edge"]["hostname"]
    if input(f"Type {host} to apply DNS, dedicated tunnel ingress and workload: ") != host:
        raise ValueError("Cancelled before deployment.")
    import_images([base, *images.values()])
    terraform("apply", "-input=false", "review.plan")
    manifest = terraform("output", "-json", "deployment", capture=True)
    subprocess.run([*cluster, "apply", "-f", "-"], input=manifest, check=True)
    subprocess.run([*cluster, "rollout", "status", "deployment/agentbloc", "--timeout=120s"], check=True)
