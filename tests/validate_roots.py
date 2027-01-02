"""Validate the current catalog through its examples without contacting backends."""

import json
import os
import re
import subprocess
import tempfile
from pathlib import Path


def use_checkout(root: Path) -> list[Path]:
    roots = []
    for product, targets in json.loads((root / "blocs/catalog.json").read_text()).items():
        for runtime, entry in targets.items():
            example = root / entry["example"]
            module = root / "blocs" / product / "terraform" / runtime
            main = example / "main.tf"
            source = os.path.relpath(module, example)
            # Keep real release pins intact in the working tree.
            content, count = re.subn(
                r'^  source\s*= *"[^"]+"', f'  source = "{source}"',
                main.read_text(), flags=re.MULTILINE,
            )
            if count != 1:
                raise ValueError(f"Expected one module source in {example}")
            main.write_text(content)
            roots.append(example)
    return roots


def main() -> None:
    with tempfile.TemporaryDirectory() as directory:
        root = Path(directory)
        # Validate the Terraform distribution without the optional top-level CLI.
        files = subprocess.check_output(["git", "ls-files", "-z", "--", "blocs", "modules", "examples", "foundations"])
        subprocess.run(["git", "checkout-index", "-z", "--stdin", f"--prefix={root}/"], input=files, check=True)
        roots = use_checkout(root)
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
