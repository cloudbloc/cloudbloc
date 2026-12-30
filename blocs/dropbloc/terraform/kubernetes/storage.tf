# StorageClass for local hostPath PVs (no provisioner)
resource "kubernetes_storage_class_v1" "nextcloud_local" {
  metadata {
    name = var.storage_class_name
  }

  storage_provisioner = "kubernetes.io/no-provisioner"
  volume_binding_mode = "WaitForFirstConsumer"
}

# Static PV backed by hostPath on local
resource "kubernetes_persistent_volume_v1" "nextcloud_data" {
  metadata {
    name = "nextcloud-data-pv"
  }

  spec {
    capacity = {
      storage = var.data_size
    }

    access_modes                     = ["ReadWriteOnce"]
    persistent_volume_reclaim_policy = "Retain"
    storage_class_name               = var.storage_class_name

    persistent_volume_source {
      host_path {
        path = var.data_host_path
        type = "DirectoryOrCreate"
      }
    }
  }

  depends_on = [kubernetes_storage_class_v1.nextcloud_local]
}

# PVC in the same namespace, bound to the PV above
resource "kubernetes_persistent_volume_claim_v1" "nextcloud_data" {
  metadata {
    name      = "nextcloud-data-pvc"
    namespace = kubernetes_namespace_v1.this.metadata[0].name
  }

  wait_until_bound = true

  spec {
    access_modes = ["ReadWriteOnce"]

    resources {
      requests = {
        storage = var.data_size
      }
    }

    storage_class_name = var.storage_class_name
    volume_name        = kubernetes_persistent_volume_v1.nextcloud_data.metadata[0].name
  }
}
