resource "google_project_service" "api" {
  for_each           = var.manage_project_services ? toset(["run.googleapis.com", "iam.googleapis.com"]) : toset([])
  project            = var.project_id
  service            = each.key
  disable_on_destroy = false
}

# Preserve the original unindexed identity when upgrading existing stacks.
moved {
  from = google_service_account.runtime
  to   = google_service_account.runtime[0]
}

resource "google_service_account" "runtime" {
  count      = var.runtime_service_account == null ? 1 : 0
  project    = var.project_id
  account_id = "${var.app_name}-run"
  depends_on = [google_project_service.api]

  lifecycle {
    prevent_destroy = true
  }
}

resource "google_cloud_run_v2_service" "app" {
  project             = var.project_id
  name                = var.app_name
  location            = var.region
  ingress             = "INGRESS_TRAFFIC_INTERNAL_ONLY"
  deletion_protection = true
  depends_on          = [google_project_service.api]

  lifecycle {
    precondition {
      condition = var.runtime_service_account == null ? true : try(
        endswith(var.runtime_service_account.email, "@${var.project_id}.iam.gserviceaccount.com"), false
      )
      error_message = "The runtime service account must belong to the Cloud Run project."
    }
  }

  template {
    service_account = var.runtime_service_account == null ? google_service_account.runtime[0].email : var.runtime_service_account.email
    scaling {
      min_instance_count = 0
      max_instance_count = 2
    }
    containers {
      image = var.image
      ports { container_port = var.container_port }
      resources {
        cpu_idle = true
        limits   = { cpu = "1", memory = "${var.memory_mib}Mi" }
      }
      startup_probe {
        http_get {
          path = var.health_path
          port = var.container_port
        }
        period_seconds    = 5
        failure_threshold = 12
      }
    }
  }
}
