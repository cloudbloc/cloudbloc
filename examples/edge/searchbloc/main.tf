resource "kubernetes_persistent_volume_claim_v1" "storage" {
  for_each = var.enable_snapshots ? toset(["data", "snapshots"]) : toset(["data"])
  metadata {
    name      = "searchbloc-${each.key}"
    namespace = var.namespace
  }
  spec {
    access_modes       = ["ReadWriteOnce"]
    storage_class_name = var.storage_class
    resources {
      requests = { storage = "2Gi" }
    }
  }
  # A WaitForFirstConsumer provisioner needs the pod before it can bind.
  wait_until_bound = false
  lifecycle {
    prevent_destroy = true
  }
}

module "searchbloc" {
  source     = "../../../blocs/searchbloc/terraform/kubernetes"
  namespace  = var.namespace
  image      = var.image
  key_secret = { name = "searchbloc-key" }
  data_claim = kubernetes_persistent_volume_claim_v1.storage["data"].metadata[0].name
  snapshots = var.enable_snapshots ? {
    claim = kubernetes_persistent_volume_claim_v1.storage["snapshots"].metadata[0].name
  } : null
}
