locals {
  labels = { "app.kubernetes.io/instance" = var.name, "app.kubernetes.io/name" = "obsbloc" }
  # Only Grafana listens beyond the pod. Companion services share loopback.
  components = {
    prometheus = {
      uid    = 65534
      memory = "384Mi"
      args   = ["--config.file=/config/prometheus.yml", "--web.listen-address=127.0.0.1:9090", "--storage.tsdb.path=/prometheus", "--storage.tsdb.retention.time=${var.retention_hours}h", "--storage.tsdb.retention.size=512MB"]
    }
    grafana      = { uid = 472, memory = "320Mi", args = [] }
    probe        = { uid = 65534, memory = "64Mi", args = ["--config.file=/config/probe.yml", "--web.listen-address=127.0.0.1:9115"] }
    alertmanager = { uid = 65534, memory = "96Mi", args = ["--config.file=/config/alertmanager.yml", "--web.listen-address=127.0.0.1:9093", "--cluster.listen-address=", "--storage.path=/alerts"] }
  }
  grafana_env = {
    GF_ANALYTICS_REPORTING_ENABLED            = "false"
    GF_ANALYTICS_CHECK_FOR_UPDATES            = "false"
    GF_ANALYTICS_CHECK_FOR_PLUGIN_UPDATES     = "false"
    GF_PLUGINS_PREINSTALL_DISABLED            = "true"
    GF_SECURITY_DISABLE_GRAVATAR              = "true"
    GF_AUTH_ANONYMOUS_ENABLED                 = "false"
    GF_USERS_ALLOW_SIGN_UP                    = "false"
    GF_DASHBOARDS_DEFAULT_HOME_DASHBOARD_PATH = "/dashboards/overview.json"
  }
  files = {
    "datasource.yaml" = "/etc/grafana/provisioning/datasources/obsbloc.yaml"
    "provider.yaml"   = "/etc/grafana/provisioning/dashboards/obsbloc.yaml"
    "overview.json"   = "/dashboards/overview.json"
  }
}

resource "kubernetes_deployment_v1" "monitor" {
  metadata {
    name      = var.name
    namespace = var.namespace
    labels    = local.labels
  }
  spec {
    replicas = 1
    strategy { type = "Recreate" }
    selector { match_labels = local.labels }
    template {
      metadata {
        labels      = local.labels
        annotations = { "obsbloc/config" = sha256(jsonencode(local.config)) }
      }
      spec {
        automount_service_account_token = false
        enable_service_links            = false
        security_context {
          run_as_non_root = true
          fs_group        = 2000
          seccomp_profile { type = "RuntimeDefault" }
        }
        dynamic "container" {
          for_each = { for name, spec in local.components : name => spec if var.images[name] != null }
          content {
            name  = container.key
            image = var.images[container.key]
            args  = container.value.args
            security_context {
              run_as_user                = container.value.uid
              allow_privilege_escalation = false
              capabilities { drop = ["ALL"] }
            }
            resources {
              requests = { cpu = "25m", memory = "48Mi" }
              limits   = { cpu = "500m", memory = container.value.memory }
            }
            dynamic "env" {
              for_each = container.key == "grafana" ? local.grafana_env : {}
              content {
                name  = env.key
                value = env.value
              }
            }
            dynamic "env" {
              for_each = container.key == "grafana" ? [var.admin_secret] : []
              content {
                name = "GF_SECURITY_ADMIN_PASSWORD"
                value_from {
                  secret_key_ref {
                    name     = env.value
                    key      = "admin-password"
                    optional = false
                  }
                }
              }
            }
            dynamic "readiness_probe" {
              for_each = container.key == "grafana" ? [1] : []
              content {
                http_get {
                  path = "/api/health"
                  port = 3000
                }
                timeout_seconds = 3
              }
            }
            dynamic "volume_mount" {
              for_each = container.key == "grafana" ? local.files : {}
              content {
                name       = "config"
                mount_path = volume_mount.value
                sub_path   = volume_mount.key
                read_only  = true
              }
            }
            dynamic "volume_mount" {
              for_each = container.key == "grafana" ? {} : { "config" = "/config" }
              content {
                name       = "config"
                mount_path = volume_mount.value
                read_only  = true
              }
            }
            dynamic "volume_mount" {
              for_each = container.key == "prometheus" ? ["prometheus"] : []
              content {
                name       = "metrics"
                mount_path = "/prometheus"
              }
            }
            dynamic "volume_mount" {
              for_each = container.key == "alertmanager" ? ["alerts"] : []
              content {
                name       = "alerts"
                mount_path = "/alerts"
              }
            }
          }
        }
        volume {
          name = "config"
          config_map { name = kubernetes_config_map_v1.config.metadata[0].name }
        }
        volume {
          name = "metrics"
          dynamic "empty_dir" {
            for_each = var.metrics_claim == null ? [1] : []
            content { size_limit = "1Gi" }
          }
          dynamic "persistent_volume_claim" {
            for_each = var.metrics_claim[*]
            content { claim_name = persistent_volume_claim.value }
          }
        }
        dynamic "volume" {
          for_each = local.alerts ? [1] : []
          content {
            name = "alerts"
            empty_dir { size_limit = "128Mi" }
          }
        }
      }
    }
  }
}

resource "kubernetes_service_v1" "grafana" {
  metadata {
    name      = var.name
    namespace = var.namespace
  }
  spec {
    type     = "ClusterIP"
    selector = local.labels
    port {
      name        = "http"
      port        = 3000
      target_port = 3000
    }
  }
}
