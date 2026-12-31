resource "google_project_service" "api" {
  for_each           = var.manage_project_services ? toset(["run.googleapis.com", "iam.googleapis.com"]) : toset([])
  project            = var.project_id
  service            = each.key
  disable_on_destroy = false
}

resource "google_service_account" "runtime" {
  project    = var.project_id
  account_id = "${var.app_name}-run"
  depends_on = [google_project_service.api]
}

resource "google_cloud_run_v2_service" "app" {
  project             = var.project_id
  name                = var.app_name
  location            = var.region
  ingress             = "INGRESS_TRAFFIC_INTERNAL_ONLY"
  deletion_protection = true

  template {
    service_account = google_service_account.runtime.email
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
