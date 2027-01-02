locals {
  restoring = var.restore_claim != null
  selector  = { "app.kubernetes.io/name" = "meilisearch", "app.kubernetes.io/instance" = var.name }
  sizes     = { data = var.storage.data_gib, snapshots = var.storage.snapshots_gib }
  claims    = var.claims != null ? var.claims : { for key, pvc in kubernetes_persistent_volume_claim_v1.storage : key => pvc.metadata[0].name }
}

resource "kubernetes_persistent_volume_claim_v1" "storage" {
  for_each = var.claims == null ? local.sizes : {}
  metadata {
    name      = "${var.name}-${each.key}"
    namespace = var.namespace
  }
  spec {
    access_modes       = ["ReadWriteOnce"]
    storage_class_name = var.storage.class
    resources { requests = { storage = "${each.value}Gi" } }
  }
  # Some classes bind only after a pod is scheduled.
  wait_until_bound = false
  lifecycle { prevent_destroy = true }
}

resource "kubernetes_network_policy_v1" "private" {
  metadata {
    name      = var.name
    namespace = var.namespace
  }
  spec {
    pod_selector { match_labels = local.selector }
    policy_types = ["Ingress", "Egress"]
    ingress {
      ports {
        port     = "7700"
        protocol = "TCP"
      }
      dynamic "from" {
        for_each = var.clients
        content {
          namespace_selector { match_labels = { "kubernetes.io/metadata.name" = from.value.namespace } }
          pod_selector { match_labels = { "app.kubernetes.io/name" = from.value.app } }
        }
      }
    }
  }
}

module "search" {
  source     = "../"
  name       = var.name
  namespace  = var.namespace
  image      = var.image
  key_secret = { name = var.key_secret }
  resources  = var.resources
  data_claim = local.claims.data
  snapshots = {
    claim            = local.restoring ? var.restore_claim : local.claims.snapshots
    interval_seconds = 21600
    restore_file     = local.restoring ? "restore.snapshot" : null
  }
  depends_on = [kubernetes_network_policy_v1.private]
}
