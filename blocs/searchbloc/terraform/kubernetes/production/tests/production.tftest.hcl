mock_provider "kubernetes" {}

variables {
  namespace  = "catalog"
  key_secret = "index-key"
  image      = "example.invalid/search@sha256:aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa"
  clients    = [{ namespace = "store", app = "api" }]
  archive = {
    bucket          = "synthetic-archive"
    image           = "example.invalid/cloud-cli@sha256:bbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbb"
    service_account = "exporter"
  }
}

run "private_service" {
  command = plan
  assert {
    condition = (
      output.health_url == "http://searchbloc.catalog.svc:7700/health" &&
      output.claims.data == "searchbloc-data" &&
      output.claims.snapshots == "searchbloc-snapshots" &&
      output.capacity.managed_gib == 20 &&
      alltrue([for pvc in kubernetes_persistent_volume_claim_v1.storage :
        !pvc.wait_until_bound && pvc.spec[0].resources[0].requests.storage == "10Gi"
      ])
    )
    error_message = "Provision separate claims and allow delayed volume binding."
  }
  assert {
    condition = (
      kubernetes_network_policy_v1.private.spec[0].pod_selector[0].match_labels["app.kubernetes.io/instance"] == "searchbloc" &&
      length(kubernetes_network_policy_v1.private.spec[0].egress) == 0 &&
      contains(kubernetes_network_policy_v1.private.spec[0].policy_types, "Egress") &&
      one(kubernetes_network_policy_v1.private.spec[0].ingress[0].ports).port == "7700" &&
      one(kubernetes_network_policy_v1.private.spec[0].ingress[0].from).namespace_selector[0].match_labels["kubernetes.io/metadata.name"] == "store" &&
      one(kubernetes_network_policy_v1.private.spec[0].ingress[0].from).pod_selector[0].match_labels["app.kubernetes.io/name"] == "api"
    )
    error_message = "Keep the namespace AND pod selectors in a single peer."
  }
  assert {
    condition = (
      !kubernetes_cron_job_v1.export.spec[0].suspend &&
      kubernetes_cron_job_v1.export.spec[0].concurrency_policy == "Forbid" &&
      kubernetes_cron_job_v1.export.spec[0].timezone == "Etc/UTC" &&
      length(yamldecode(output.prometheus_rules).groups[0].rules) == 4 &&
      output.capacity.daily_snapshot_mib == 1024
    )
    error_message = "Schedule one daily archive and expose alerts and sizing."
  }
  assert {
    condition = alltrue([for pod in kubernetes_cron_job_v1.export.spec[0].job_template[0].spec[0].template[0].spec :
      pod.service_account_name == "exporter" && !pod.automount_service_account_token &&
      pod.container[0].security_context[0].read_only_root_filesystem &&
      pod.affinity[0].pod_affinity[0].required_during_scheduling_ignored_during_execution[0].label_selector[0].match_labels == kubernetes_network_policy_v1.private.spec[0].pod_selector[0].match_labels &&
      length(pod.volume) == 2 && pod.volume[0].persistent_volume_claim[0].read_only &&
      pod.volume[0].persistent_volume_claim[0].claim_name == "searchbloc-snapshots" &&
      pod.container[0].volume_mount[0].read_only &&
      pod.container[0].command[5] == "upload" &&
      !contains([for e in pod.container[0].env : e.name], "CLOUDSDK_AUTH_CREDENTIAL_FILE_OVERRIDE")
    ])
    error_message = "Export alongside the writer using only a read-only snapshot mount and private scratch."
  }
}

run "existing_storage_and_secret" {
  command = plan
  variables {
    claims = { data = "existing-index", snapshots = "existing-backup" }
    archive = {
      bucket             = var.archive.bucket
      image              = var.archive.image
      credentials_secret = "archive-key"
      max_snapshot_mib   = 512
    }
  }
  assert {
    condition = (
      length(kubernetes_persistent_volume_claim_v1.storage) == 0 &&
      output.capacity.managed_gib == null && output.capacity.scratch_mib == 768 &&
      alltrue([for pod in kubernetes_cron_job_v1.export.spec[0].job_template[0].spec[0].template[0].spec :
        pod.volume[0].persistent_volume_claim[0].claim_name == "existing-backup" &&
        pod.volume[2].secret[0].secret_name == "archive-key" &&
        pod.volume[2].secret[0].items[0].key == "credentials.json" &&
        pod.container[0].volume_mount[2].read_only
      ])
    )
    error_message = "Reference only the existing claims and selected credential file."
  }
}

run "restore_isolated" {
  command = plan
  variables {
    name          = "index-recovery"
    restore_claim = "verified"
  }
  assert {
    condition = (
      kubernetes_cron_job_v1.export.spec[0].suspend &&
      output.claims.data == "index-recovery-data" &&
      !strcontains(output.prometheus_rules, "SearchArchiveOverdue")
    )
    error_message = "Keep exports suspended during first boot."
  }
}

run "refuse_in_place_import" {
  command = plan
  variables { restore_claim = "incoming" }
  expect_failures = [var.restore_claim]
}

run "reject_empty_allowlist" {
  command = plan
  variables { clients = [] }
  expect_failures = [var.clients]
}

run "reject_shared_storage" {
  command = plan
  variables { claims = { data = "one", snapshots = "one" } }
  expect_failures = [var.claims]
}

run "reject_implicit_credentials" {
  command = plan
  variables { archive = { bucket = var.archive.bucket, image = var.archive.image } }
  expect_failures = [var.archive]
}

run "reject_mixed_credentials" {
  command = plan
  variables { archive = merge(var.archive, { credentials_secret = "key" }) }
  expect_failures = [var.archive]
}

run "reject_mutable_uploader" {
  command = plan
  variables { archive = merge(var.archive, { image = "example.invalid/cli:latest" }) }
  expect_failures = [var.archive]
}
