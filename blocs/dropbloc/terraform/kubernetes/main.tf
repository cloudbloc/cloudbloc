locals {
  # If user doesn’t specify a canonical host, fall back to domain
  nextcloud_canonical_host = (
    var.nextcloud_canonical_host != "" ?
    var.nextcloud_canonical_host :
    var.nextcloud_hostname
  )

  nextcloud_canonical_protocol = var.nextcloud_canonical_protocol
}

resource "kubernetes_namespace_v1" "this" {
  metadata {
    # Match the empty maps returned by the Kubernetes provider on refresh.
    name        = var.namespace
    annotations = {}
    labels      = {}
  }
}

# Nextcloud Helm release
resource "helm_release" "nextcloud" {
  name      = "nextcloud"
  namespace = kubernetes_namespace_v1.this.metadata[0].name

  repository = "https://nextcloud.github.io/helm/"
  chart      = "nextcloud"
  version    = var.chart_version

  timeout = 600
  wait    = true

  values = [
    yamlencode({
      service = {
        type       = "NodePort"
        port       = 80
        targetPort = 80
        nodePort   = var.service_node_port
      }

      image = {
        registry   = var.nextcloud_image_registry
        repository = var.nextcloud_image_repository
        tag        = var.nextcloud_image_tag
      }

      ingress = {
        enabled = false
        hosts   = []
      }

      cronjob = {
        enabled = true
        type    = "cronjob"

        cronjob = {
          schedule = var.nextcloud_cron_schedule
          command = [
            "/bin/sh",
            "-lc",
            join(
              "\n",
              concat(
                [
                  "set -euo pipefail",
                  "php -f /var/www/html/cron.php -- --verbose",
                ],
                flatten([
                  for path in var.nextcloud_files_scan_paths : [
                    "echo \"[scan] ${path}\"",
                    "php -f /var/www/html/occ files:scan --path='${path}' -v",
                  ]
                  if trimspace(path) != ""
                ])
              )
            )
          ]

        }
      }

      nextcloud = {
        host = "${var.node_ip}:${var.service_node_port}"

        trustedDomains = [
          var.node_ip,
          "${var.node_ip}:${var.service_node_port}",
          local.nextcloud_canonical_host,
        ]

        extraEnv = [
          {
            name  = "OVERWRITEHOST"
            value = local.nextcloud_canonical_host

          },
          {
            name  = "OVERWRITEPROTOCOL"
            value = local.nextcloud_canonical_protocol

          },
          {
            name  = "PHP_MEMORY_LIMIT"
            value = var.php_memory_limit
          },
          {
            name  = "PHP_UPLOAD_LIMIT"
            value = var.php_upload_limit
          },
          {
            name  = "PHP_MAX_EXECUTION_TIME"
            value = var.php_max_execution_time
          },
        ]

        phpConfigs = {
          "zz-custom.ini" = <<-EOT
memory_limit = ${var.php_memory_limit}
upload_max_filesize = ${var.php_upload_limit}
post_max_size = ${var.php_upload_limit}
max_execution_time = ${var.php_max_execution_time}
max_input_time = ${var.php_max_execution_time}
EOT
        }

        username = var.admin_username
        password = var.admin_password
      }

      podSecurityContext = {
        fsGroup             = 33
        fsGroupChangePolicy = "OnRootMismatch"
      }

      securityContext = {
        runAsUser              = 33
        runAsGroup             = 33
        runAsNonRoot           = true
        readOnlyRootFilesystem = false
      }

      internalDatabase = {
        enabled = true
      }

      persistence = {
        enabled = true

        nextcloudData = {
          enabled       = true
          existingClaim = kubernetes_persistent_volume_claim_v1.nextcloud_data.metadata[0].name
        }
      }

      livenessProbe = {
        enabled = false
      }
      readinessProbe = {
        enabled = false
      }
    })
  ]

  depends_on = [
    kubernetes_namespace_v1.this,
    kubernetes_persistent_volume_claim_v1.nextcloud_data,
  ]
}
