mock_provider "google" {}
variables {
  project_id = "example-project"
  name       = "synthetic-archive"
  location   = "US-CENTRAL1"
  writer     = "serviceAccount:exporter@example-project.iam.gserviceaccount.com"
}
run "dedicated_archive" {
  command = plan
  assert {
    condition = (
      !google_storage_bucket.archive.force_destroy &&
      google_storage_bucket.archive.uniform_bucket_level_access &&
      google_storage_bucket.archive.public_access_prevention == "enforced" &&
      one(one(google_storage_bucket.archive.lifecycle_rule).condition).age == 14 &&
      google_storage_bucket.archive.soft_delete_policy[0].retention_duration_seconds == 604800 &&
      output.storage_window_days == 21 &&
      google_storage_bucket_iam_member.writer.role == "roles/storage.objectCreator"
    )
    error_message = "Keep archives private with a bounded lifecycle and a create-only writer."
  }
}
run "no_public_writer" {
  command = plan
  variables { writer = "allUsers" }
  expect_failures = [var.writer]
}
run "no_immediate_expiry" {
  command = plan
  variables { expire_days = 0 }
  expect_failures = [var.expire_days]
}
