"""Validate the current catalog through its examples without contacting backends."""

import json
import subprocess
import tempfile
from pathlib import Path


def main() -> None:
    with tempfile.TemporaryDirectory() as directory:
        root = Path(directory)
        # Validate the Terraform distribution without the optional top-level CLI.
        files = subprocess.check_output(["git", "ls-files", "-z", "--", "blocs", "modules", "examples", "foundations"])
        subprocess.run(["git", "checkout-index", "-z", "--stdin", f"--prefix={root}/"], input=files, check=True)
        catalog = json.loads((root / "blocs/catalog.json").read_text())
        roots = [root / entry["example"] for targets in catalog.values() for entry in targets.values()]
        roots.extend(p.parent for p in (root / "foundations").rglob("main.tf"))
        for folder in roots:
            print(f"Validating {folder.relative_to(root)}", flush=True)
            subprocess.run(
                ["terraform", "init", "-backend=false", "-input=false", "-no-color"],
                cwd=folder, stdout=subprocess.DEVNULL, check=True,
            )
            subprocess.run(["terraform", "validate", "-no-color"], cwd=folder, check=True)


if __name__ == "__main__":
    main()
