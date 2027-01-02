output "name" {
  value      = google_storage_bucket.archive.name
  depends_on = [google_storage_bucket_iam_member.writer]
}
output "storage_window_days" {
  description = "Rough planning window including soft delete. Lifecycle deletion is asynchronous."
  value       = var.expire_days + 7
}
