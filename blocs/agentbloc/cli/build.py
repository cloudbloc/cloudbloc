"""Build reviewed code and exercise each plugin in a network-isolated container."""
import json
import re
import shutil
import subprocess
import tempfile
from pathlib import Path

from project import ROOT, adapters

DISCOVER = """
import json
from sidecar import create_app
app = create_app()
app.testing = True
response = app.test_client().get('/tools')
assert response.status_code == 200 and response.json
print(json.dumps([item['name'] for item in response.json]))
"""


def build_image(context: Path, repository: str) -> str:
    image_id = subprocess.check_output(
        ["docker", "build", "--quiet", str(context)], text=True
    ).strip().splitlines()[-1]
    if not re.fullmatch("sha256:[0-9a-f]{64}", image_id):
        raise ValueError("Docker did not return an image digest.")
    image = f"docker.io/library/{repository}:{image_id[7:27]}"
    subprocess.run(["docker", "tag", image_id, image], check=True)
    return image


def build_adapter(path: Path, base: str) -> str:
    # Send only the reviewed source file to Docker, never project credentials.
    with tempfile.TemporaryDirectory() as directory:
        context = Path(directory)
        shutil.copyfile(path / "plugin.py", context / "plugin.py")
        (context / "Dockerfile").write_text(
            f"FROM {base}\nCOPY --chmod=0444 plugin.py /srv/plugin.py\n"
        )
        return build_image(context, "ab-plugin-" + path.name)


def tested_images() -> tuple[str, dict[str, str]]:
    paths = adapters()
    base = build_image(ROOT, "ab-gateway")
    seen = set()
    images = {}
    for path in paths:
        image = build_adapter(path, base)
        run = ["docker", "run", "-i", "--rm", "--network=none", "--read-only",
               "--tmpfs=/tmp:rw,noexec,nosuid,size=16m",
               "--cap-drop=ALL", "--security-opt=no-new-privileges", image, "python"]
        suite = (path / "test_plugin.py").read_bytes()
        suite += b"\nimport unittest\nunittest.main(verbosity=2)\n"
        subprocess.run([*run, "-"], input=suite, check=True, timeout=60)
        names = json.loads(subprocess.check_output([*run, "-c", DISCOVER], timeout=30))
        for name in names:
            if not re.fullmatch(r"[a-zA-Z0-9_.-]{1,128}", name) or name in seen:
                raise ValueError("Invalid or duplicate tool across adapters.")
            seen.add(name)
        images[path.name] = image
    print(f"Validated tools: {len(seen)}. Adapters: {len(images)}.", flush=True)
    return base, images
