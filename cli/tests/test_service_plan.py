"""Exercise saved Terraform plan review with synthetic resources only."""

import unittest

import project
from customization import service_plan


def resource(address, after, action="no-op", unknown=None):
    return {
        "address": address, "mode": "managed",
        "change": {"actions": [action], "after": after, "after_unknown": unknown or {}},
    }


class ServicePlanTests(unittest.TestCase):
    def setUp(self):
        self.app = project.Workload("orders", project.DEMO, 8080, "/healthz")
        self.cloud = project.cloud_settings("example-project", "us-central1", False)
        self.email = "orders-run@example-project.iam.gserviceaccount.com"
        self.cloud["runtime_service_account"] = {"email": self.email}
        self.container = {
            "image": self.app.image,
            "ports": [{"container_port": 8080}],
            "resources": [{"cpu_idle": True, "limits": {"cpu": "1", "memory": "512Mi"}}],
            "startup_probe": [{
                "http_get": [{"path": "/healthz", "port": 8080}],
                "period_seconds": 5, "failure_threshold": 12,
            }],
        }
        self.template = {
            "containers": [self.container], "service_account": self.email,
            "scaling": [{"min_instance_count": 0, "max_instance_count": 2}],
        }
        self.service = {
            "project": "example-project", "location": "us-central1", "name": "orders",
            "ingress": "INGRESS_TRAFFIC_INTERNAL_ONLY", "deletion_protection": True,
            "template": [self.template],
        }
        self.changes = [resource(service_plan.SERVICE, self.service)]

    def check(self, **edits):
        service_plan.review({"resource_changes": self.changes}, self.app, self.cloud, edits)

    def test_only_reviewed_edits(self):
        self.check()
        self.changes[0]["change"]["actions"] = ["update"]
        self.template.update(timeout="120s", max_instance_request_concurrency=40)
        self.service["labels"] = {"team": "example"}
        self.check(labels={"team": "example"}, timeout="120s", max_instance_request_concurrency=40)
        with self.assertRaisesRegex(ValueError, "timeout"):
            self.check(labels={"team": "example"}, timeout="10s")
        with self.assertRaisesRegex(ValueError, "labels"):
            self.check(labels={"team": "different"})

    def test_refuse_changes_even_on_no_op(self):
        for values, field, changed in (
            (self.service, "ingress", "INGRESS_TRAFFIC_ALL"),
            (self.service, "deletion_protection", False),
            (self.service, "project", "other-project"),
            (self.template, "service_account", None),
            (self.template, "containers", [self.container, {}]),
            (self.template["scaling"][0], "max_instance_count", 3),
            (self.container, "image", "image:latest"),
            (self.container["resources"][0]["limits"], "memory", "4Gi"),
            (self.container["ports"][0], "container_port", 80),
            (self.container["startup_probe"][0]["http_get"][0], "path", "/"),
        ):
            with self.subTest(field=field):
                original = values[field]
                values[field] = changed
                with self.assertRaises(ValueError):
                    self.check()
                values[field] = original

    def test_initial_managed_identity_requires_verified_binding(self):
        del self.cloud["runtime_service_account"]
        del self.template["service_account"]
        account = {"project": "example-project", "account_id": "orders-run"}
        self.changes.append(resource(service_plan.IDENTITY, account, "create", {"email": True}))
        self.changes[0]["change"].update(
            actions=["create"], after_unknown={"template": [{"service_account": True}]}
        )
        self.check()
        account["account_id"] = "other"
        with self.assertRaisesRegex(ValueError, "account_id"):
            self.check()
        self.changes[1] = resource(service_plan.IDENTITY, {**account, "account_id": "orders-run", "email": self.email})
        with self.assertRaisesRegex(ValueError, "service_account"):
            self.check()

    def test_known_managed_identity(self):
        del self.cloud["runtime_service_account"]
        account = {"project": "example-project", "account_id": "orders-run", "email": self.email}
        self.changes.append(resource(service_plan.IDENTITY, account))
        self.check()
        self.template["service_account"] = "other@example-project.iam.gserviceaccount.com"
        with self.assertRaisesRegex(ValueError, "service_account"):
            self.check()

    def test_unknown_values_and_ownership_changes(self):
        change = self.changes[0]["change"]
        for mask in ({"ingress": True}, {"template": [{"service_account": True}]},
                     {"labels": True}, {"labels": {"team": True}}):
            change["after_unknown"] = mask
            with self.assertRaisesRegex(ValueError, "unknown"):
                self.check()
        change["after_unknown"] = {}
        change["actions"] = ["delete", "create"]
        with self.assertRaisesRegex(ValueError, "Unexpected operation"):
            self.check()

    def test_resource_ownership(self):
        self.cloud["manage_project_services"] = True
        with self.assertRaisesRegex(ValueError, "Incomplete"):
            self.check()
        for api in service_plan.APIS:
            self.changes.append(resource(f'module.appbloc.google_project_service.api["{api}"]', {
                "project": "example-project", "service": api, "disable_on_destroy": False,
            }))
        self.check()
        self.changes.append(resource("module.appbloc.unexpected.service", {}, "create"))
        with self.assertRaisesRegex(ValueError, "Unexpected resource"):
            self.check()
