output "uri" {
  description = "Internal service URL. Callers need network access and permission to invoke."
  value       = google_cloud_run_v2_service.app.uri
}
