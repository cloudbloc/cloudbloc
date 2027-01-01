"""Verify catalog links and print the modules to validate, one per line."""

import json
import os
from pathlib import Path


def read_json(path: str) -> dict:
    return json.loads(Path(path).read_text())


def modules() -> list[Path]:
    catalog = read_json("blocs/catalog.json")
    packages = read_json(".github/release-please-config.json")["packages"]
    versions = read_json(".github/release-please-manifest.json")
    assert packages.keys() == versions.keys(), "Release paths differ"
    helpers = set(Path("modules/gcp").glob("*/"))
    releases = {str(path) for path in helpers}
    targets = set()
    for product, entries in catalog.items():
        for runtime, entry in entries.items():
            module = Path("blocs", product, "terraform", runtime)
            example = Path(entry["example"])
            assert example.is_dir(), entry
            source = os.path.relpath(module, example)
            assert source in (example / "main.tf").read_text(), example
            assert Path(entry["release"]) in (module, *module.parents), entry
            releases.add(entry["release"])
            files = sorted(module.glob("*.tf"))
            assert files, module
            targets.add(module)
            if "legacy" not in entry:
                continue
            legacy = Path(entry["legacy"])
            assert {p.name for p in files} == {p.name for p in legacy.glob("*.tf")}, legacy
            for path in files:
                assert path.samefile(legacy / path.name), path
    assert targets == set(Path("blocs").glob("*/terraform/*/")), "Unregistered target"
    assert releases == packages.keys(), "Unmapped release package"
    # Nested profiles share the parent release but have their own Terraform tests.
    profiles = {test.parent.parent for module in targets for test in module.glob("*/tests/*.tftest.hcl")}
    return sorted(targets | helpers | profiles)


if __name__ == "__main__":
    for module in modules():
        print(module)
