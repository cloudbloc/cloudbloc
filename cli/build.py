"""Build a filtered source tree and tag the resulting local image."""

import re
import shutil
import subprocess
import tempfile
from pathlib import Path

from detection import dockerfile
from project import workspace


def build_image() -> str:
    dockerfile()
    with tempfile.TemporaryDirectory(dir=workspace()) as tmp:
        context = Path(tmp) / "source"
        ignore = shutil.ignore_patterns(
            ".git", ".cloudbloc", "cloudbloc.json", "cloudbloc.lock", ".terraform", "*.tfstate*",
            ".agentbloc", "agentbloc.json", "cloudbloc-agentbloc",
            "*.tfvars*", ".env", ".env.*", ".ssh", ".aws", ".kube", "credentials.json", "*.pem", "*.key", ".venv", "__pycache__",
        )
        shutil.copytree(".", context, symlinks=True, ignore=ignore)
        # Keep deployment metadata out of images without following a project symlink.
        overrides = context / "overrides"
        if overrides.is_dir() and not overrides.is_symlink():
            (overrides / "appbloc.json").unlink(missing_ok=True)
        iid = Path(tmp) / "image.id"
        subprocess.run(
            ["docker", "build", "--builder", "default", "--load", "--iidfile", str(iid), str(context)],
            check=True,
        )
        image_id = iid.read_text().strip()
        if not re.fullmatch(r"sha256:[a-f0-9]{64}", image_id):
            raise RuntimeError("Docker did not return a local image ID.")
        tag = "cloudbloc-local:" + image_id.split(":")[1]
        subprocess.run(["docker", "image", "tag", image_id, tag], check=True)
        return tag
