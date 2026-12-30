import unittest

from kubernetes_v1 import CATALOG, TARGETS, imports, old_addresses


def sample(resource, index=None):
    kind, name = resource.split(".")
    suffix = "" if index is None else f"[{index}]"
    return {
        "mode": "managed", "address": f"module.example.{resource}{suffix}",
        "type": kind, "name": name, "index": index,
        "values": {"id": "demo/test", "data": "never-print"},
    }


def state(*resources):
    module = {"address": "module.example", "resources": resources}
    return {"values": {"root_module": {"child_modules": [module]}}}


class ImportTests(unittest.TestCase):
    def test_catalog_destinations_and_removal_guards(self):
        total = 0
        for product, target in TARGETS.items():
            root = CATALOG / product / "terraform" / target
            code = "\n".join(file.read_text() for file in root.glob("*.tf"))
            sources = old_addresses(product)
            self.assertEqual(len(sources), code.count("destroy = false"))
            for address in sources:
                kind, name = address.split(".")
                self.assertIn(f'resource "{kind}_v1" "{name}"', code)
                self.assertNotIn(f'resource "{kind}" "{name}"', code)
                blocks = imports(state(sample(address)), product, "example")
                self.assertEqual(len(blocks), 1)
                self.assertIn(f"module.example.{kind}_v1.{name}", blocks[0])
                self.assertNotIn("never-print", blocks[0])
            total += len(sources)
        self.assertEqual(total, 32)

    def test_count_index_and_existing_v1_pair(self):
        old = sample("kubernetes_secret.cloudflared_credentials", 0)
        other = sample("kubernetes_secret_v1.cloudflared_credentials_v1", 0)
        blocks = imports(state(old, other), "dropbloc", "example")
        self.assertEqual(len(blocks), 1)
        self.assertIn("kubernetes_secret_v1.cloudflared_credentials[0]", blocks[0])

    def test_reject_ambiguous_state_or_unsafe_id(self):
        old = sample("kubernetes_namespace.namespace")
        occupied = sample("kubernetes_namespace_v1.namespace")
        for data in (state(occupied), state(old, occupied), state(dict(old, index="key")),
                     state(dict(old, values={"id": 'bad"input'}))):
            with self.assertRaises(ValueError):
                imports(data, "appbloc", "example")
