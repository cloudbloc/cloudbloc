# Keep both generations of resources at their existing state addresses.
locals {
  tunnel_credentials = var.enable_cloudflared ? file(var.cloudflared_credentials_file) : null
  tunnel_config      = <<-EOT
tunnel: ${var.cloudflared_tunnel_id}
credentials-file: /etc/cloudflared/credentials/credentials.json

ingress:
  - hostname: ${var.nextcloud_hostname}
    service: http://nextcloud.${var.namespace}.svc.cluster.local:80
  - service: http_status:404
EOT
}

# Secret: cloudflared credentials.json
resource "kubernetes_secret_v1" "cloudflared_credentials" {
  count = var.enable_cloudflared ? 1 : 0

  metadata {
    name      = "cloudflared-credentials"
    namespace = kubernetes_namespace_v1.this.metadata[0].name
  }

  data = {
    "credentials.json" = local.tunnel_credentials
  }

  type = "Opaque"
}

resource "kubernetes_config_map_v1" "cloudflared_config" {
  count = var.enable_cloudflared ? 1 : 0

  metadata {
    name      = "cloudflared-config"
    namespace = kubernetes_namespace_v1.this.metadata[0].name
  }

  data = {
    "config.yaml" = local.tunnel_config
  }
}

resource "kubernetes_secret_v1" "cloudflared_credentials_v1" {
  count = var.enable_cloudflared ? 1 : 0

  metadata {
    name      = "cloudflared-credentials-v1"
    namespace = kubernetes_namespace_v1.this.metadata[0].name
  }

  data = {
    "credentials.json" = local.tunnel_credentials
  }

  type = "Opaque"
}

resource "kubernetes_config_map_v1" "cloudflared_config_v1" {
  count = var.enable_cloudflared ? 1 : 0

  metadata {
    name      = "cloudflared-config-v1"
    namespace = kubernetes_namespace_v1.this.metadata[0].name
  }

  data = {
    "config.yaml" = local.tunnel_config
  }
}


# Deployment: cloudflared
resource "kubernetes_deployment_v1" "cloudflared" {
  count = var.enable_cloudflared ? 1 : 0

  metadata {
    name      = "cloudflared"
    namespace = kubernetes_namespace_v1.this.metadata[0].name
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
            # safe because count = 1 when enabled, 0 when disabled
            name = kubernetes_config_map_v1.cloudflared_config_v1[0].metadata[0].name

            items {
              key  = "config.yaml"
              path = "config.yaml"
            }
          }
        }

        volume {
          name = "credentials"

          secret {
            secret_name = kubernetes_secret_v1.cloudflared_credentials_v1[0].metadata[0].name
          }
        }
      }
    }
  }

  depends_on = [
    kubernetes_namespace_v1.this,
    kubernetes_config_map_v1.cloudflared_config_v1,
    kubernetes_secret_v1.cloudflared_credentials_v1,
  ]
}
