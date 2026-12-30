locals {
  web_labels = merge({ app = var.app_name }, var.labels)
  # Trigger a rollout when the environment changes.
  env_checksum = sha256(jsonencode(var.env))
}

resource "kubernetes_config_map_v1" "web_html" {
  count = var.enable_static_html ? 1 : 0

  metadata {
    name      = "web-html"
    namespace = local.namespace_name
  }

  data = {
    "index.html" = file(var.html_path)
  }
}

resource "kubernetes_deployment_v1" "app" {
  metadata {
    name      = var.app_name
    namespace = local.namespace_name
    labels    = local.web_labels
  }

  spec {
    replicas = var.replicas

    selector {
      match_labels = {
        app = var.app_name
      }
    }

    template {
      metadata {
        labels = local.web_labels
        annotations = {
          "cloudbloc.io/env-checksum" = local.env_checksum
        }
      }

      spec {
        container {
          name  = "web"
          image = var.image

          dynamic "env" {
            for_each = var.env
            content {
              name  = env.key
              value = env.value
            }
          }

          port {
            container_port = var.container_port
          }

          # small default resources – tweak per app
          resources {
            requests = {
              cpu    = "100m"
              memory = "128Mi"
            }
            limits = {
              cpu    = "500m"
              memory = "256Mi"
            }
          }

          liveness_probe {
            http_get {
              path = "/"
              port = var.container_port
            }
            initial_delay_seconds = 10
            period_seconds        = 10
          }

          readiness_probe {
            http_get {
              path = "/"
              port = var.container_port
            }
            initial_delay_seconds = 5
            period_seconds        = 5
          }

          # serve our HTML from ConfigMap if enabled
          dynamic "volume_mount" {
            for_each = var.enable_static_html ? [1] : []
            content {
              name       = "html"
              mount_path = "/usr/share/nginx/html"
              read_only  = true
            }
          }
        }

        dynamic "image_pull_secrets" {
          for_each = var.worker_image_pull_secret != null ? [1] : []
          content {
            name = var.worker_image_pull_secret
          }
        }

        dynamic "volume" {
          for_each = var.enable_static_html ? [kubernetes_config_map_v1.web_html[0].metadata[0].name] : []
          content {
            name = "html"

            config_map {
              name = volume.value
            }
          }
        }
      }
    }
  }
}

resource "kubernetes_service_v1" "web" {
  metadata {
    name      = "${var.app_name}-svc"
    namespace = local.namespace_name
    labels    = var.labels
  }

  spec {
    # homelab: expose via NodePort to LAN or Cloudflare tunnel
    type = "NodePort"

    selector = {
      app = var.app_name
    }

    port {
      name        = "http"
      port        = 80
      target_port = var.container_port
      protocol    = "TCP"
      node_port   = var.node_port
    }
  }
}
