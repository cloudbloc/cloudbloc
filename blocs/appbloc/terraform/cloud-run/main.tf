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
