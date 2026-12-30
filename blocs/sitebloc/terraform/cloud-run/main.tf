resource "google_project_service" "api" {
  for_each           = var.manage_project_services ? toset(["run.googleapis.com", "artifactregistry.googleapis.com", "storage.googleapis.com", "iam.googleapis.com"]) : toset([])
  project            = var.project_id
  service            = each.key
  disable_on_destroy = false
}
resource "google_artifact_registry_repository" "images" {
  depends_on             = [google_project_service.api]
  project                = var.project_id
  repository_id          = var.name
  location               = var.region
  format                 = "DOCKER"
  cleanup_policy_dry_run = false
  cleanup_policies {
    id     = "remove-old"
    action = "DELETE"
    condition {
      tag_state  = "UNTAGGED"
      older_than = "604800s"
    }
  }
  cleanup_policies {
    id     = "keep-two"
    action = "KEEP"
    most_recent_versions { keep_count = 2 }
  }
}
resource "google_service_account" "app" {
  depends_on = [google_project_service.api]
  project    = var.project_id
  account_id = var.name
}
resource "google_storage_bucket" "documents" {
  depends_on                  = [google_project_service.api]
  project                     = var.project_id
  name                        = "${var.project_id}-${var.name}-docs"
  location                    = var.region
  public_access_prevention    = "enforced"
  uniform_bucket_level_access = true
  lifecycle_rule {
    action { type = "Delete" }
    condition {
      age            = 90
      matches_prefix = ["pending/"]
    }
  }
  lifecycle { prevent_destroy = true }
}
resource "google_storage_bucket_iam_member" "scope" {
  for_each = { pending = "roles/storage.objectCreator", published = "roles/storage.objectViewer" }
  bucket   = google_storage_bucket.documents.name
  role     = each.value
  member   = "serviceAccount:${google_service_account.app.email}"
  condition {
    title      = each.key
    expression = "resource.name.startsWith('projects/_/buckets/${google_storage_bucket.documents.name}/objects/${each.key}/')"
  }
}
resource "google_cloud_run_v2_service" "web" {
  count               = var.image == "" ? 0 : 1
  project             = var.project_id
  location            = var.region
  name                = var.name
  depends_on          = [google_storage_bucket_iam_member.scope]
  deletion_protection = true
  template {
    service_account                  = google_service_account.app.email
    max_instance_request_concurrency = 16
    scaling {
      min_instance_count = 0
      max_instance_count = 2
    }
    timeout = "20s"
    containers {
      image = var.image
      env {
        name  = "DOCUMENT_BUCKET"
        value = google_storage_bucket.documents.name
      }
      resources {
        limits   = { cpu = "1", memory = "512Mi" }
        cpu_idle = true
      }
    }
  }
}
