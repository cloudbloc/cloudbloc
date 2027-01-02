"""Offline checks for bindings copied into a Terraform JSON module call."""

import re
from collections.abc import Callable
from dataclasses import dataclass

REFERENCE = r"[a-z0-9](?:[-a-z0-9.]*[a-z0-9])?"
NAME = r"[a-z0-9](?:[-a-z0-9]{0,61}[a-z0-9])?"
IMAGE = r"[a-z0-9][a-z0-9.:/_-]*@sha256:[0-9a-f]{64}"


def fields(value: dict, required: set[str], *optional: str) -> None:
    if not isinstance(value, dict) or not required <= value.keys() or value.keys() - required - set(optional):
        allowed = ", ".join(sorted(required | set(optional)))
        raise ValueError(f"Check required or unknown inputs. Allowed fields: {allowed}.")


def check(value: str, pattern: str, field: str) -> None:
    if not isinstance(value, str) or not re.fullmatch(pattern, value):
        raise ValueError(f"Invalid {field}.")


def monitoring(values: dict) -> None:
    fields(values, {"namespace", "images", "admin_secret"}, "name", "retention_hours",
           "metrics_claim", "probe_targets", "scrape_targets")
    check(values["admin_secret"], REFERENCE, "admin_secret")
    if "metrics_claim" in values:
        check(values["metrics_claim"], REFERENCE, "metrics_claim")
    images = values["images"]
    fields(images, {"grafana", "prometheus"}, "probe", "alertmanager")
    for image in images.values():
        check(image, IMAGE, "pinned image")
    hours = values.get("retention_hours")
    if "retention_hours" in values and (type(hours) is not int or not 1 <= hours <= 720):
        raise ValueError("Use 1 to 720 whole hours for retention_hours.")
    if ("probe" in images) != bool(values.get("probe_targets")):
        raise ValueError("Supply the probe image and targets together.")
    for key, pattern in (
        ("probe_targets", r"https?://[a-zA-Z0-9.-]+(:[0-9]+)?(/[a-zA-Z0-9_/-]*)?"),
        ("scrape_targets", r"[a-zA-Z0-9.-]+:[0-9]+"),
    ):
        endpoints = values.get(key, [])
        if not isinstance(endpoints, list):
            raise ValueError(f"Use a list for {key}.")
        for endpoint in endpoints:
            check(endpoint, pattern, key)


def search(values: dict) -> None:
    fields(values, {"namespace", "image", "key_secret", "data_claim"}, "name", "snapshots", "resources")
    check(values["image"], IMAGE, "pinned image")
    check(values["data_claim"], REFERENCE, "data_claim")
    secret = values["key_secret"]
    fields(secret, {"name"}, "key")
    check(secret["name"], REFERENCE, "Secret name")
    if "key" in secret:
        check(secret["key"], r"[-a-zA-Z0-9_.]+", "Secret key reference")
    if "snapshots" in values:
        snapshots = values["snapshots"]
        fields(snapshots, {"claim"}, "interval_seconds")
        check(snapshots["claim"], REFERENCE, "snapshot claim")
        if snapshots["claim"] == values["data_claim"]:
            raise ValueError("Use separate data and snapshot claims.")
        interval = snapshots.get("interval_seconds")
        if "interval_seconds" in snapshots and (type(interval) is not int or interval < 60):
            raise ValueError("Use a snapshot interval of at least 60 seconds.")
    if "resources" in values:
        fields(values["resources"], {"requests", "limits"})
        for group in values["resources"].values():
            fields(group, {"cpu", "memory"})
            for quantity in group.values():
                check(quantity, r"[0-9]+(?:[.][0-9]+)?[a-zA-Z]*", "resource quantity")


@dataclass(frozen=True)
class Product:
    deployment: str
    check_inputs: Callable[[dict], None]
    editable: frozenset[str]
    bindings: tuple[str, ...]


PRODUCTS = {
    "obsbloc": Product("monitor", monitoring, frozenset({"retention_hours"}), ("admin_secret", "metrics_claim")),
    "searchbloc": Product("search", search, frozenset({"resources"}), ("key_secret", "data_claim")),
}


def validate(product: str, values: dict) -> dict:
    """Reject non-module inputs, including Terraform meta-arguments and expressions."""
    contract = PRODUCTS[product]
    contract.check_inputs(values)
    check(values["namespace"], NAME, "namespace")
    name = values.get("name", product)
    check(name, r"(?=[a-z])" + NAME, "service name")
    return {**values, "name": name}
