"""Verify the Searchbloc composition's initial plan, replay and image-only update."""

import sys
from collections import Counter
from pathlib import Path

from terraform_mock import plans


def verify(root: Path) -> None:
    reports = plans(root)
    expected = Counter({
        "google_storage_bucket": 1,
        "google_storage_bucket_iam_member": 1,
        "kubernetes_persistent_volume_claim_v1": 2,
        "kubernetes_network_policy_v1": 1,
        "kubernetes_deployment_v1": 1,
        "kubernetes_service_v1": 1,
        "kubernetes_cron_job_v1": 1,
    })
    initial = reports["new_instance"]["resource_changes"]
    assert Counter(r["type"] for r in initial) == expected
    assert all(r["change"]["actions"] == ["create"] for r in initial)
    for name in ("replay", "refresh_image"):
        resources = reports[name]["resource_changes"]
        assert Counter(r["type"] for r in resources) == expected
        for resource in resources:
            change = resource["change"]
            if name == "refresh_image" and resource["type"] == "kubernetes_deployment_v1":
                assert change["actions"] == ["update"]
                before = change["before"]
                container = before["spec"][0]["template"][0]["spec"][0]["container"][0]
                container["image"] = "example.invalid/search@sha256:" + "c" * 64
                assert before == change["after"], "Unexpected change beyond the image"
            else:
                assert change["actions"] == ["no-op"], (name, resource["address"])
    print("Searchbloc production: stable replay, image-only update")


if __name__ == "__main__":
    verify(Path(sys.argv[1]).resolve())
