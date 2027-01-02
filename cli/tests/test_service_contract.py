"""Exercise editable service literals without loading Terraform or cloud credentials."""

import importlib.util
import sys
import unittest
from unittest.mock import patch

from rendering import SERVICE
from customization import hcl_contract, service_contract


class OptionalParserTests(unittest.TestCase):
    def test_missing_parser_fails_closed(self):
        hcl_contract._parser.cache_clear()
        with patch.dict(sys.modules, {"hcl2": None}):
            with self.assertRaisesRegex(ValueError, "requirements-customize"):
                service_contract.validate("", "")


@unittest.skipUnless(importlib.util.find_spec("hcl2"), "requires cli/requirements-customize.txt")
class ServiceContractTests(unittest.TestCase):
    upstream = SERVICE.read_text()

    def edit(self, service="", template=""):
        return self.upstream.replace("  template {", f"{service}\n  template {{\n{template}")

    def validate(self, custom):
        return service_contract.validate(self.upstream, custom)

    def test_identical_and_reformatted_template(self):
        self.assertEqual(self.validate(self.upstream), {})
        reformatted = self.upstream.replace("    =", " =").replace("  template {", "  # layout\n  template {")
        self.assertEqual(self.validate(reformatted.replace("\n", "\r\n")), {})

    def test_editable_literals(self):
        edited = self.edit('  labels = { env = "demo", "cost-centre" = "team_3" }',
                           '    timeout = "3600s"\n    max_instance_request_concurrency = 1000')
        self.assertEqual(self.validate(edited), {
            "labels": {"env": "demo", "cost-centre": "team_3"},
            "timeout": "3600s",
            "max_instance_request_concurrency": 1000,
        })
        self.assertEqual(self.validate(self.edit(template='timeout = "1s"')), {"timeout": "1s"})

    def test_invalid_literals(self):
        for value in ('var.labels', 'null', '{ team = "a", "team" = "b" }',
                      '{ team = "${var.app_name}" }', '{ (var.name) = "test" }',
                      '{ team = "%{if true}prod%{endif}" }', '{ env = file("notes") }'):
            with self.subTest(value=value), self.assertRaises(ValueError):
                self.validate(self.edit("labels = " + value))
        for setting in ('timeout = "0s"', 'timeout = "3601s"', 'timeout = "1.5s"',
                        'timeout = "30s"\ntimeout = "40s"', 'timeout = format("30s")',
                        'max_instance_request_concurrency = 1001', 'max_instance_request_concurrency = false',
                        'max_instance_request_concurrency = 0', 'max_instance_request_concurrency = 1 + 1'):
            with self.subTest(setting=setting), self.assertRaises(ValueError):
                self.validate(self.edit(template=setting))

    def test_protected_ast(self):
        for custom in (
            self.upstream.replace('"app"', '"other"'),
            self.upstream.replace("var.project_id", 'file("project")'),
            self.upstream.replace("var.image", '"${var.image}"'),
            self.upstream.replace("var.runtime_service_account.email", "var.runtime_service_account.name"),
            self.upstream.replace("INGRESS_TRAFFIC_INTERNAL_ONLY", "INGRESS_TRAFFIC_ALL"),
            self.upstream.replace("= true", "= false"),
            self.upstream.replace("max_instance_count = 2", "max_instance_count = 3"),
            self.upstream.replace("false\n      )", "false...\n      )"),
            self.edit('provider = google.other'),
            self.edit('lifecycle { ignore_changes = all }'),
            self.edit('provisioner "local-exec" { command = "echo demo" }'),
            self.edit('timeout = "60s"'),
            self.edit(template='labels = { team = "api" }'),
            self.upstream + 'data "external" "test" {}',
            self.upstream * 2,
            self.upstream[:-2],
        ):
            with self.subTest(custom=custom), self.assertRaises(ValueError):
                self.validate(custom)
