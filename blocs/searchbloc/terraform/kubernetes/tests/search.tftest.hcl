mock_provider "kubernetes" {}

variables {
  namespace  = "catalog"
  data_claim = "index-data"
  key_secret = { name = "index-key" }
  image      = "example.invalid/search@sha256:aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa"
}

run "standalone" {
  command = plan
  assert {
    condition = (
      kubernetes_service_v1.search.spec[0].type == "ClusterIP" &&
      kubernetes_service_v1.search.spec[0].selector == kubernetes_deployment_v1.search.spec[0].selector[0].match_labels &&
      tonumber(kubernetes_deployment_v1.search.spec[0].replicas) == 1 &&
      kubernetes_deployment_v1.search.spec[0].strategy[0].type == "Recreate" &&
      output.endpoint == "http://searchbloc.catalog.svc:7700"
    )
    error_message = "Keep one private writer behind a matching service."
  }
  assert {
    condition = (
      !kubernetes_deployment_v1.search.spec[0].template[0].spec[0].automount_service_account_token &&
      kubernetes_deployment_v1.search.spec[0].template[0].spec[0].security_context[0].run_as_non_root &&
      length(kubernetes_deployment_v1.search.spec[0].template[0].spec[0].volume) == 1 &&
      kubernetes_deployment_v1.search.spec[0].template[0].spec[0].volume[0].persistent_volume_claim[0].claim_name == "index-data" &&
      one([for e in kubernetes_deployment_v1.search.spec[0].template[0].spec[0].container[0].env : e if e.name == "MEILI_MASTER_KEY"]).value_from[0].secret_key_ref[0].name == "index-key"
    )
    error_message = "Use an existing claim and reference the existing key without mounting API credentials."
  }
}

run "scheduled" {
  command = plan
  variables { snapshots = { claim = "backups", interval_seconds = 3600 } }
  assert {
    condition = (
      !kubernetes_deployment_v1.search.spec[0].template[0].spec[0].volume[1].persistent_volume_claim[0].read_only &&
      one([for e in kubernetes_deployment_v1.search.spec[0].template[0].spec[0].container[0].env : e.value if e.name == "MEILI_SCHEDULE_SNAPSHOT"]) == "3600"
    )
    error_message = "Schedule snapshots only on the second volume."
  }
}

run "restore" {
  command = plan
  variables { snapshots = { claim = "backups", restore_file = "db.snapshot" } }
  assert {
    condition = (
      kubernetes_deployment_v1.search.spec[0].template[0].spec[0].volume[1].persistent_volume_claim[0].read_only &&
      one([for e in kubernetes_deployment_v1.search.spec[0].template[0].spec[0].container[0].env : e.value if e.name == "MEILI_IMPORT_SNAPSHOT"]) == "/snapshots/db.snapshot" &&
      !contains([for e in kubernetes_deployment_v1.search.spec[0].template[0].spec[0].container[0].env : e.name], "MEILI_SCHEDULE_SNAPSHOT")
    )
    error_message = "Restore must never overwrite the snapshot."
  }
}

run "reject_shared_claim" {
  command = plan
  variables { snapshots = { claim = "index-data" } }
  expect_failures = [kubernetes_deployment_v1.search]
}

run "reject_path" {
  command = plan
  variables { snapshots = { claim = "backups", restore_file = "../db.snapshot" } }
  expect_failures = [var.snapshots]
}

run "reject_mutable_image" {
  command = plan
  variables { image = "example.invalid/search:latest" }
  expect_failures = [var.image]
}
