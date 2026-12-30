"""Check the repository's top-level Terraform declaration placement."""

import re
import subprocess
from pathlib import Path

FILES = {
    "variable": {"variables.tf"},
    "output": {"outputs.tf"},
    "provider": {"providers.tf", "provider.tf"},
    "terraform": {"versions.tf", "backend.tf", "provider.tf", "providers.tf"},
}


def main() -> None:
    tracked = subprocess.check_output(["git", "ls-files", "-z", "*.tf"])
    files = [Path(p) for p in tracked.decode().split("\0") if p]
    errors = []
    for file in files:
        for number, line in enumerate(file.read_text().splitlines(), 1):
            block = re.match(r'^(variable|output|provider|terraform)\s+["{]', line)
            if block and file.name not in FILES[block[1]]:
                expected = " or ".join(sorted(FILES[block[1]]))
                errors.append(f"{file}:{number} move {block[1]} to {expected}")
    if errors:
        raise SystemExit("\n".join(errors))
    print(f"Checked declaration placement across {len(files)} Terraform files.")


if __name__ == "__main__":
    main()
