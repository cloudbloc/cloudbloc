"""Verify the saved Terraform plan independently of the customized service source."""

from project import Workload

SERVICE = "module.appbloc.google_cloud_run_v2_service.app"
IDENTITY = "module.appbloc.google_service_account.runtime[0]"
APIS = ("run.googleapis.com", "iam.googleapis.com")


def require(actual: object, expected: object, path: str, unknown: object = None) -> None:
    """Compare protected fields, allowing computed provider metadata elsewhere."""
    if unknown is True or type(actual) is not type(expected):
        raise ValueError(f"Missing or unknown protected value at {path}.")
    if isinstance(expected, dict) and isinstance(actual, dict):
        for key, value in expected.items():
            mask = unknown.get(key) if isinstance(unknown, dict) else None
            require(actual.get(key), value, f"{path}.{key}", mask)
    elif isinstance(expected, list) and isinstance(actual, list):
        # Every protected block in the service contract is a singleton.
        if len(actual) != 1:
            raise ValueError(f"Expected exactly one block at {path}.")
        mask = unknown[0] if isinstance(unknown, list) and unknown else None
        require(actual[0], expected[0], path, mask)
    elif actual != expected:
        raise ValueError(f"Unexpected protected value at {path}.")


def reviewed_resources(plan: dict, expected: dict) -> dict:
    """Require the exact resource set selected by the service and API owners."""
    changes = {}
    for resource in plan.get("resource_changes", []):
        address = resource.get("address")
        change = resource.get("change", {})
        if address not in expected or address in changes or resource.get("mode") != "managed":
            raise ValueError("Unexpected resource in the Appbloc plan.")
        if change.get("actions") not in (["create"], ["update"], ["no-op"]) or change.get("importing"):
            raise ValueError(f"Unexpected operation at {address}.")
        changes[address] = change
    if changes.keys() != expected.keys():
        raise ValueError("Incomplete Appbloc resource set.")
    return changes


def review(plan: dict, app: Workload, cloud: dict, edits: dict) -> None:
    """Check the fixed Appbloc resource set and effective values after HCL validation."""
    project = cloud["project_id"]
    account = cloud.get("runtime_service_account")
    expected: dict = {SERVICE: {"project": project}}
    if account is None:
        expected[IDENTITY] = {"project": project, "account_id": f"{app.app_name}-run"}
    if cloud["manage_project_services"]:
        for api in APIS:
            expected[f'module.appbloc.google_project_service.api["{api}"]'] = {
                "project": project, "service": api, "disable_on_destroy": False,
            }

    changes = reviewed_resources(plan, expected)
    template: dict = {
        "scaling": [{"min_instance_count": 0, "max_instance_count": 2}],
        "containers": [{
            "image": app.image,
            "ports": [{"container_port": app.container_port}],
            "resources": [{"cpu_idle": True, "limits": {"cpu": "1", "memory": f"{app.memory_mib}Mi"}}],
            "startup_probe": [{
                "http_get": [{"path": app.health_path, "port": app.container_port}],
                "period_seconds": 5,
                "failure_threshold": 12,
            }],
        }],
    }
    # For the initial creation only, the validated source binds both unknowns
    # to the same new managed account. Never infer a caller-supplied identity.
    if account is not None:
        template["service_account"] = account["email"]
    elif (changes[IDENTITY]["actions"] == ["create"]
          and changes[IDENTITY].get("after_unknown", {}).get("email") is True):
        require(changes[SERVICE].get("after_unknown"), {"template": [{"service_account": True}]}, SERVICE)
        require(changes[SERVICE].get("after"), {"template": [{"service_account": None}]}, SERVICE)
        require(changes[IDENTITY].get("after"), {"email": None}, IDENTITY)
    else:
        email = f"{app.app_name}-run@{project}.iam.gserviceaccount.com"
        expected[IDENTITY]["email"] = email
        template["service_account"] = email

    expected[SERVICE].update({
        "name": app.app_name, "location": cloud["region"], "ingress": "INGRESS_TRAFFIC_INTERNAL_ONLY",
        "deletion_protection": True, "template": [template],
    })
    for key in ("timeout", "max_instance_request_concurrency"):
        if key in edits:
            template[key] = edits[key]
    for address, fields in expected.items():
        change = changes[address]
        require(change.get("after"), fields, address, change.get("after_unknown"))
    service = changes[SERVICE]["after"]
    unknown = changes[SERVICE].get("after_unknown", {})
    if service.get("invoker_iam_disabled") or unknown.get("invoker_iam_disabled"):
        raise ValueError("Cloud Run invocation must require IAM.")
    label_mask = unknown.get("labels")
    if label_mask is True or (isinstance(label_mask, dict) and any(label_mask.values())):
        raise ValueError("Cloud Run service labels contain unknown values.")
    if (service.get("labels") or {}) != edits.get("labels", {}):
        raise ValueError("Unapproved Cloud Run service labels.")
