# Secret with tunnel credentials
resource "kubernetes_secret_v1" "cloudflared_credentials" {
  count = var.enable_cloudflared ? 1 : 0

  metadata {
    name      = "cloudflared-credentials"
    namespace = local.namespace_name
  }

  data = {
    # Cloudflare expects <tunnel_id>.json
    "${var.cloudflared_tunnel_id}.json" = var.cloudflared_credentials_json
  }

  type = "Opaque"
}

# ConfigMap with config.yaml
resource "kubernetes_config_map_v1" "cloudflared_config" {
  count = var.enable_cloudflared ? 1 : 0

  metadata {
    name      = "cloudflared-config"
    namespace = local.namespace_name
  }

  data = {
    "config.yaml" = <<-EOF
    tunnel: ${var.cloudflared_tunnel_id}
    credentials-file: /etc/cloudflared/credentials/${var.cloudflared_tunnel_id}.json

    ingress:
      - hostname: ${var.cloudflared_hostname}
        service: http://${kubernetes_service_v1.web.metadata[0].name}.${var.namespace}.svc.cluster.local:80

      - hostname: www.${var.cloudflared_hostname}
        service: http://${kubernetes_service_v1.web.metadata[0].name}.${var.namespace}.svc.cluster.local:80

      - service: http_status:404
    EOF
  }
}

# cloudflared Deployment
resource "kubernetes_deployment_v1" "cloudflared" {
  count = var.enable_cloudflared ? 1 : 0

  metadata {
    name      = "cloudflared"
    namespace = local.namespace_name
    labels = {
      app = "cloudflared"
    }
  }

  spec {
    replicas = 1

    selector {
      match_labels = {
        app = "cloudflared"
      }
    }

    template {
      metadata {
        labels = {
          app = "cloudflared"
        }
      }

      spec {
        container {
          name  = "cloudflared"
          image = "cloudflare/cloudflared:latest"

          args = [
            "tunnel",
            "--config",
            "/etc/cloudflared/config/config.yaml",
            "run",
          ]

          volume_mount {
            name       = "config"
            mount_path = "/etc/cloudflared/config"
          }

          volume_mount {
            name       = "credentials"
            mount_path = "/etc/cloudflared/credentials"
            read_only  = true
          }
        }

        volume {
          name = "config"

          config_map {
            name = kubernetes_config_map_v1.cloudflared_config[0].metadata[0].name

            items {
              key  = "config.yaml"
              path = "config.yaml"
            }
          }
        }

        volume {
          name = "credentials"

          secret {
            secret_name = kubernetes_secret_v1.cloudflared_credentials[0].metadata[0].name
          }
        }
      }
    }
  }
}
