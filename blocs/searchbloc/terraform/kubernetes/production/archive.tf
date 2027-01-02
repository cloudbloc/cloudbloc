locals {
  job_name = "${var.name}-export"
  scratch  = "${var.archive.max_snapshot_mib + 256}Mi"
  environment = merge({
    BUCKET                                             = var.archive.bucket
    INSTANCE                                           = "${var.namespace}-${var.name}"
    MAX_MIB                                            = tostring(var.archive.max_snapshot_mib)
    HOME                                               = "/tmp"
    CLOUDSDK_CONFIG                                    = "/tmp/gcloud"
    CLOUDSDK_CORE_DISABLE_PROMPTS                      = "1"
    CLOUDSDK_STORAGE_PARALLEL_COMPOSITE_UPLOAD_ENABLED = "false"
    }, var.archive.credentials_secret == null ? {} : {
    CLOUDSDK_AUTH_CREDENTIAL_FILE_OVERRIDE = "/credentials/credentials.json"
  })
}

resource "kubernetes_cron_job_v1" "export" {
  metadata {
    name      = local.job_name
    namespace = var.namespace
  }
  spec {
    schedule                      = "15 3 * * *"
    timezone                      = "Etc/UTC"
    suspend                       = local.restoring
    concurrency_policy            = "Forbid"
    starting_deadline_seconds     = 3600
    failed_jobs_history_limit     = 3
    successful_jobs_history_limit = 1
    job_template {
      metadata {}
      spec {
        backoff_limit           = 2
        active_deadline_seconds = 1800
        template {
          metadata { labels = { "app.kubernetes.io/name" = local.job_name } }
          spec {
            service_account_name            = var.archive.service_account
            automount_service_account_token = false
            enable_service_links            = false
            restart_policy                  = "Never"
            security_context {
              run_as_non_root = true
              run_as_user     = 10001
              run_as_group    = 10001
              fs_group        = 10001
              seccomp_profile { type = "RuntimeDefault" }
            }
            # An RWO snapshot volume may be shared only on the same node.
            affinity {
              pod_affinity {
                required_during_scheduling_ignored_during_execution {
                  topology_key = "kubernetes.io/hostname"
                  label_selector { match_labels = local.selector }
                }
              }
            }
            container {
              name    = "export"
              image   = var.archive.image
              command = ["/bin/sh", "-eu", "-c", file("${path.module}/archive.sh"), "archive", "upload"]
              security_context {
                read_only_root_filesystem  = true
                allow_privilege_escalation = false
                capabilities { drop = ["ALL"] }
              }
              resources {
                requests = { cpu = "50m", memory = "128Mi", ephemeral-storage = local.scratch }
                limits   = { cpu = "1", memory = "512Mi", ephemeral-storage = local.scratch }
              }
              dynamic "env" {
                for_each = local.environment
                content {
                  name  = env.key
                  value = env.value
                }
              }
              volume_mount {
                name       = "snapshots"
                mount_path = "/snapshots"
                read_only  = true
              }
              volume_mount {
                name       = "scratch"
                mount_path = "/tmp"
              }
              dynamic "volume_mount" {
                for_each = var.archive.credentials_secret[*]
                content {
                  name       = "credentials"
                  mount_path = "/credentials"
                  read_only  = true
                }
              }
            }
            volume {
              name = "snapshots"
              persistent_volume_claim {
                claim_name = local.claims.snapshots
                read_only  = true
              }
            }
            volume {
              name = "scratch"
              empty_dir { size_limit = local.scratch }
            }
            dynamic "volume" {
              for_each = var.archive.credentials_secret[*]
              content {
                name = "credentials"
                secret {
                  secret_name  = volume.value
                  default_mode = "0440"
                  items {
                    key  = "credentials.json"
                    path = "credentials.json"
                  }
                }
              }
            }
          }
        }
      }
    }
  }
  depends_on = [module.search]
}
