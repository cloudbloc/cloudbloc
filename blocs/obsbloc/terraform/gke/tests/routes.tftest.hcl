mock_provider "google" {}
mock_provider "kubernetes" {}
mock_provider "random" {}

variables {
  namespace          = "demo"
  domains            = ["metrics.example.org"]
  edge_ip_name       = "demo"
  zone_name          = "demo"
  searchbloc_domains = ["search.example.org"]
}

run "standalone" {
  command = plan
  plan_options { target = [google_dns_record_set.a_records] }
  assert {
    condition     = toset(keys(google_dns_record_set.a_records)) == toset(var.domains)
    error_message = "Disabled legacy hosts must stay private."
  }
}

run "legacy" {
  command = plan
  plan_options { target = [google_dns_record_set.a_records] }
  variables { enable_searchbloc = true }
  assert {
    condition     = local.service_routes["search.example.org"].service == "searchbloc" && length(google_dns_record_set.a_records) == 2
    error_message = "Legacy inputs must retain both hosts and service routing."
  }
}

run "generic" {
  command = plan
  plan_options { target = [google_dns_record_set.a_records] }
  variables {
    additional_routes = { "search.example.org" = { service = "searchbloc" } }
  }
  assert {
    condition     = local.service_routes["search.example.org"].port == 80 && toset(keys(google_dns_record_set.a_records)) == toset(local.all_domains)
    error_message = "DNS and certificate host sets must agree."
  }
}

run "duplicate" {
  command = plan
  plan_options { target = [google_compute_global_address.edge_ip] }
  variables {
    additional_routes = { "metrics.example.org" = { service = "other" } }
  }
  expect_failures = [google_compute_global_address.edge_ip]
}
