"""Check Kubernetes image defaults offline, including the example overrides."""
import json
import re
from pathlib import Path

DIGEST = re.compile(r"[^\s@]+@sha256:[0-9a-f]{64}")
IMAGE = re.compile(r"(?:\w+_)?image|nextcloud_image_tag")


def check(folder: Path) -> int:
    defaults = 0
    for file in folder.glob("*.tf"):
        source = file.read_text()
        if re.search(r'(?m)^\s*image\s*=\s*"', source):
            raise ValueError(f"{file}: expose the image as an overridable variable")
        for name, body in re.findall(r'(?ms)^variable "(\w+)"\s*\{([^}]*)\}', source):
            if not IMAGE.fullmatch(name):
                continue
            value = re.search(r'(?m)^\s*default\s*=\s*"([^"]*)"', body)
            if value and value[1]:
                if not DIGEST.fullmatch(value[1]):
                    raise ValueError(f"{file}: pin {name} by digest")
                defaults += 1
    return defaults


if __name__ == "__main__":

    total = 0
    for product, targets in json.loads(Path("blocs/catalog.json").read_text()).items():
        for runtime in {"kubernetes", "gke"}.intersection(targets):
            total += check(Path("blocs", product, "terraform", runtime))
            total += check(Path(targets[runtime]["example"]))
    if not total:
        raise SystemExit("No image defaults found")
    print(f"Checked {total} image defaults")
