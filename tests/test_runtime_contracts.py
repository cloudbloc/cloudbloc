"""Check the published target boundaries against the repository's Terraform layout."""

import json
import re
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def unique_fields(pairs: list[tuple[str, object]]) -> dict:
    result = {}
    for name, value in pairs:
        if name in result:
            raise ValueError(f"Repeated contract field: {name}")
        result[name] = value
    return result


def labels(module: Path, kind: str) -> set[str]:
    """Read top-level labels only. Terraform validates types and expressions separately."""
    path = module / f"{kind}s.tf"
    return set(re.findall(rf'^{kind}\s+"([^"]+)"', path.read_text(), re.MULTILINE))


class RuntimeContracts(unittest.TestCase):
    def test_catalog_boundaries(self):
        catalog = json.loads((ROOT / "blocs/catalog.json").read_text())
        contracts = json.loads(
            (ROOT / "docs/runtimes/contracts.v1.json").read_text(), object_pairs_hook=unique_fields
        )
        targets = {
            f"{product}/{runtime}": ROOT / "blocs" / product / "terraform" / runtime
            for product, runtimes in catalog.items()
            for runtime in runtimes
        }
        self.assertEqual(set(contracts), set(targets))
        for name, module in targets.items():
            with self.subTest(target=name):
                contract = contracts[name]
                self.assertEqual(set(contract), {"caller", "manages", "bindings", "outputs", "review"})
                for field in ("caller", "manages", "review"):
                    self.assertIsInstance(contract[field], str)
                    self.assertTrue(contract[field].strip(), field)
                # Bindings are selected integration points. Exports are exhaustive.
                for field in ("bindings", "outputs"):
                    names = contract[field]
                    self.assertIsInstance(names, list)
                    self.assertEqual(len(names), len(set(names)), field)
                self.assertTrue(contract["bindings"], "Missing integration inputs")
                missing = set(contract["bindings"]) - labels(module, "variable")
                self.assertFalse(missing, f"Unknown inputs: {sorted(missing)}")
                self.assertEqual(set(contract["outputs"]), labels(module, "output"))


if __name__ == "__main__":
    unittest.main()
