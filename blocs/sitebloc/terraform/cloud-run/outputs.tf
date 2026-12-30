output "url" { value = one(google_cloud_run_v2_service.web[*].uri) }
output "bucket" { value = google_storage_bucket.documents.name }
output "repository" { value = "${var.region}-docker.pkg.dev/${var.project_id}/${google_artifact_registry_repository.images.repository_id}" }
