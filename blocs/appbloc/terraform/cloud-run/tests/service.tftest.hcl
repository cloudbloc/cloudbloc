mock_provider "google" {}

variables {
  project_id     = "example-project"
  region         = "us-central1"
  app_name       = "demo"
  container_port = 8080
  image          = "registry.example.invalid/demo@sha256:aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa"
}

run "private_by_default" {
  command = plan
  assert {
    condition = (
      google_cloud_run_v2_service.app.ingress == "INGRESS_TRAFFIC_INTERNAL_ONLY" &&
      google_cloud_run_v2_service.app.deletion_protection &&
      length(google_service_account.runtime) == 1 &&
      google_service_account.runtime[0].account_id == "demo-run" &&
      google_cloud_run_v2_service.app.template[0].scaling[0].min_instance_count == 0 &&
      google_cloud_run_v2_service.app.template[0].scaling[0].max_instance_count == 2 &&
      google_cloud_run_v2_service.app.template[0].containers[0].image == var.image &&
      google_cloud_run_v2_service.app.template[0].containers[0].resources[0].limits["memory"] == "512Mi" &&
      google_cloud_run_v2_service.app.template[0].containers[0].startup_probe[0].http_get[0].port == var.container_port &&
      length(google_project_service.api) == 0
    )
    error_message = "Private access, image, health check, API ownership or scale defaults changed."
  }
}
run "use_existing_identity" {
  command = plan
  variables {
    runtime_service_account = { email = "orders-app@example-project.iam.gserviceaccount.com" }
  }
  assert {
    condition = (
      length(google_service_account.runtime) == 0 &&
      length(google_project_service.api) == 0 &&
      google_cloud_run_v2_service.app.template[0].service_account == var.runtime_service_account.email
    )
    error_message = "Use the supplied identity without managing it or enabling shared APIs."
  }
}

run "reject_other_project" {
  command = plan
  variables {
    runtime_service_account = { email = "orders-app@other-project.iam.gserviceaccount.com" }
  }
  expect_failures = [google_cloud_run_v2_service.app]
}

run "reject_invalid_account" {
  command = plan
  variables {
    runtime_service_account = { email = "bad@example-project.iam.gserviceaccount.com" }
  }
  expect_failures = [var.runtime_service_account]
}

run "bootstrap" {
  command = plan
  variables { manage_project_services = true }
  assert {
    condition     = length(google_project_service.api) == 2 && !google_project_service.api["run.googleapis.com"].disable_on_destroy
    error_message = "Keep shared APIs enabled."
  }
}
run "reject_mutable_image" {
  command = plan
  variables { image = "nginx:latest" }
  expect_failures = [var.image]
}

run "custom_memory" {
  command = plan
  variables { memory_mib = 1024 }
  assert {
    condition     = google_cloud_run_v2_service.app.template[0].containers[0].resources[0].limits["memory"] == "1024Mi"
    error_message = "The memory override must reach the service."
  }
}

run "reject_invalid_memory" {
  command = plan
  variables { memory_mib = 513 }
  expect_failures = [var.memory_mib]
}
