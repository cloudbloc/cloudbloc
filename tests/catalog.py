"""Verify catalog links and print the modules to validate, one per line."""

import json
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
            legacy = Path(entry["legacy"])
            assert Path(entry["example"]).is_dir(), entry
            assert Path(entry["release"]) in (module, *module.parents), entry
            releases.add(entry["release"])
            files = sorted(module.glob("*.tf"))
            assert files and [p.name for p in files] == sorted(p.name for p in legacy.glob("*.tf")), legacy
            for path in files:
                assert path.samefile(legacy / path.name), path
            targets.add(module)
    assert targets == set(Path("blocs").glob("*/terraform/*/")), "Unregistered target"
    assert releases == packages.keys(), "Unmapped release package"
    assert Path("foundation").samefile("foundations")
    return sorted(targets | helpers)


if __name__ == "__main__":
    for module in modules():
        print(module)
