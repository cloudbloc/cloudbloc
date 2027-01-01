locals {
  selector  = { "app.kubernetes.io/name" = "meilisearch", "app.kubernetes.io/instance" = var.name }
  restoring = try(var.snapshots.restore_file, null) != null
  snapshot_env = var.snapshots == null ? {} : local.restoring ? {
    MEILI_IMPORT_SNAPSHOT = "/snapshots/${var.snapshots.restore_file}"
    } : {
    MEILI_SCHEDULE_SNAPSHOT = tostring(var.snapshots.interval_seconds)
    MEILI_SNAPSHOT_DIR      = "/snapshots"
  }
  environment = merge({
    MEILI_ENV          = "production"
    MEILI_HTTP_ADDR    = "0.0.0.0:7700"
    MEILI_NO_ANALYTICS = "true"
    MEILI_DB_PATH      = "/meili_data/data.ms"
    MEILI_DUMP_DIR     = "/meili_data/dumps"
    TMPDIR             = "/meili_data"
  }, local.snapshot_env)
}

resource "kubernetes_deployment_v1" "search" {
  metadata {
    name      = var.name
    namespace = var.namespace
    labels    = local.selector
  }

  lifecycle {
    precondition {
      condition     = var.snapshots == null ? true : var.snapshots.claim != var.data_claim
      error_message = "Keep snapshots on a separate claim."
    }
  }

  spec {
    replicas = 1
    strategy { type = "Recreate" }
    selector { match_labels = local.selector }
    template {
      metadata { labels = local.selector }
      spec {
        automount_service_account_token = false
        enable_service_links            = false
        security_context {
          run_as_non_root = true
          run_as_user     = 10001
          run_as_group    = 10001
          fs_group        = 10001
          seccomp_profile { type = "RuntimeDefault" }
        }
        container {
          name        = "meilisearch"
          image       = var.image
          working_dir = "/meili_data"
          security_context {
            read_only_root_filesystem  = true
            allow_privilege_escalation = false
            capabilities { drop = ["ALL"] }
          }
          resources {
            requests = var.resources.requests
            limits   = var.resources.limits
          }
          port {
            name           = "http"
            container_port = 7700
          }
          dynamic "env" {
            for_each = local.environment
            content {
              name  = env.key
              value = env.value
            }
          }
          env {
            name = "MEILI_MASTER_KEY"
            value_from {
              secret_key_ref {
                name     = var.key_secret.name
                key      = var.key_secret.key
                optional = false
              }
            }
          }
          startup_probe {
            http_get {
              path = "/health"
              port = "http"
            }
            period_seconds    = 5
            failure_threshold = 90
          }
          readiness_probe {
            http_get {
              path = "/health"
              port = "http"
            }
          }
          volume_mount {
            name       = "data"
            mount_path = "/meili_data"
          }
          dynamic "volume_mount" {
            for_each = var.snapshots[*]
            content {
              name       = "snapshots"
              mount_path = "/snapshots"
              read_only  = local.restoring
            }
          }
        }
        volume {
          name = "data"
          persistent_volume_claim { claim_name = var.data_claim }
        }
        dynamic "volume" {
          for_each = var.snapshots[*]
          content {
            name = "snapshots"
            persistent_volume_claim {
              claim_name = volume.value.claim
              read_only  = local.restoring
            }
          }
        }
      }
    }
  }
}

resource "kubernetes_service_v1" "search" {
  metadata {
    name      = var.name
    namespace = var.namespace
    labels    = local.selector
  }
  spec {
    type     = "ClusterIP"
    selector = local.selector
    port {
      name        = "http"
      port        = 7700
      target_port = "http"
    }
  }
}
