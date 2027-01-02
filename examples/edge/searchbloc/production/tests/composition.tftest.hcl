mock_provider "kubernetes" {}
mock_provider "google" {}

variables {
  context   = "synthetic"
  namespace = "catalog"
  images = {
    search = "example.invalid/search@sha256:aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa"
    export = "example.invalid/export@sha256:bbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbb"
  }
  key_secret         = "index-key"
  clients            = [{ namespace = "store", app = "api" }]
  project_id         = "example-project"
  bucket             = "synthetic-archive"
  location           = "US-CENTRAL1"
  writer             = "serviceAccount:exporter@example-project.iam.gserviceaccount.com"
  credentials_secret = "writer-key"
}

run "new_instance" {
  command = plan
  assert {
    condition     = output.capacity.archive_gib == 21 && output.capacity.managed_gib == 20 && output.endpoint == "http://searchbloc.catalog.svc:7700"
    error_message = "Expose storage estimates and a private endpoint across both modules."
  }
}

# Both providers are mocked, including this in-memory apply.
run "bootstrap" { command = apply }
run "replay" { command = plan }
run "refresh_image" {
  command = plan
  variables {
    images = merge(var.images, { search = "example.invalid/search@sha256:cccccccccccccccccccccccccccccccccccccccccccccccccccccccccccccccc" })
  }
}
