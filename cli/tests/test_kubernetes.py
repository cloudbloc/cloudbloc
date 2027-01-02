"""Test each registered deployment policy independently of Terraform or a cluster."""

import importlib.util
import json
import unittest

import kube_inputs
import project
import targets


def example(product):
    file = project.ROOT / "cli/examples" / f"{product}.json"
    return json.loads(file.read_text())


class KubernetesContracts(unittest.TestCase):
    def test_registry_matches_the_catalog(self):
        catalog = json.loads((project.ROOT / "blocs/catalog.json").read_text())
        for product, target in targets.KUBERNETES.items():
            self.assertIn(target.runtime, catalog[product])
            self.assertTrue(target.upstream.is_file())
            self.assertIs(targets.lookup(target.key), target)
            self.assertEqual(kube_inputs.validate(product, example(product))["name"], product)

    def test_only_literal_module_inputs(self):
        for product in targets.KUBERNETES:
            for extra in ({"source": "./other"}, {"count": 2}, {"providers": {}},
                          {"namespace": "${var.name}"}, {"name": "a/b"}, {"password": "value"}):
                with self.subTest(product=product, value=extra), self.assertRaises(ValueError):
                    kube_inputs.validate(product, {**example(product), **extra})

    def test_credentials_and_storage(self):
        search = example("searchbloc")
        for extra in ({"snapshots": {"claim": search["data_claim"]}},
                      {"snapshots": {"claim": "archive", "restore_file": "db.snapshot"}},
                      {"key_secret": {"name": "keys", "value": "literal"}},
                      {"key_secret": {"name": "keys", "key": "${var.field}"}},
                      {"image": "search:latest"}):
            with self.assertRaises(ValueError):
                kube_inputs.validate("searchbloc", {**search, **extra})
        monitor = example("obsbloc")
        monitor["probe_targets"] = ["http://search.demo.svc:7700/health"]
        with self.assertRaises(ValueError):
            kube_inputs.validate("obsbloc", monitor)
        monitor["images"]["probe"] = "example.invalid/probe@sha256:" + "a" * 64
        kube_inputs.validate("obsbloc", monitor)
        monitor["probe_targets"] = ["https://example.invalid/health?key=demo"]
        with self.assertRaises(ValueError):
            kube_inputs.validate("obsbloc", monitor)

    @unittest.skipUnless(importlib.util.find_spec("hcl2"), "requires cli/requirements-customize.txt")
    def test_only_deployment_spec_may_change(self):
        for target in targets.KUBERNETES.values():
            base = target.upstream.read_text()
            marker = "replicas = 1"
            valid = base.replace(marker, marker + "\n    revision_history_limit = 3")
            self.assertEqual(target.validate(base, valid), {"revision_history_limit": 3})
            for change in (
                base.replace("ClusterIP", "NodePort"),
                base.replace(marker, "replicas = 2"),
                base.replace("automount_service_account_token = false", "automount_service_account_token = true"),
                base.replace("var.namespace", '"another"'),
                base.replace("var.name", 'file("name")'),
                base.replace("type     = \"ClusterIP\"", 'min_ready_seconds = 1\n    type = "ClusterIP"'),
                valid.replace(marker, marker + "\n    revision_history_limit = 4"),
                base + 'provider "kubernetes" {}',
                base + base,
            ):
                with self.subTest(product=target.product), self.assertRaises(ValueError):
                    target.validate(base, change)
            for setting in ("min_ready_seconds = var.delay", "min_ready_seconds = 1 + 1",
                            "revision_history_limit = 0", "progress_deadline_seconds = 3601",
                            "min_ready_seconds = 70\n    progress_deadline_seconds = 60"):
                with self.subTest(setting=setting), self.assertRaises(ValueError):
                    target.validate(base, base.replace(marker, marker + "\n    " + setting))
