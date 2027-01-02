mock_provider "kubernetes" {}
variables {
  namespace    = "sample"
  admin_secret = "existing"
  images = {
    prometheus = "example.invalid/prom@sha256:aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa"
    grafana    = "example.invalid/grafana@sha256:bbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbb"
  }
}
run "standalone" {
  command = plan
  assert {
    condition = (
      length(kubernetes_deployment_v1.monitor.spec[0].template[0].spec[0].container) == 2 &&
      !kubernetes_deployment_v1.monitor.spec[0].template[0].spec[0].automount_service_account_token &&
      kubernetes_service_v1.grafana.spec[0].type == "ClusterIP" &&
      length(kubernetes_service_v1.grafana.spec[0].port) == 1 &&
      length(local.jobs) == 1 &&
      length(jsondecode(local.config["overview.json"]).panels) == 8
    )
    error_message = "Only the internal dashboard and self-monitoring should be enabled."
  }
}
run "monitor_services" {
  command = plan
  variables {
    images = merge(var.images, {
      probe        = "example.invalid/probe@sha256:cccccccccccccccccccccccccccccccccccccccccccccccccccccccccccccccc"
      alertmanager = "example.invalid/alerts@sha256:dddddddddddddddddddddddddddddddddddddddddddddddddddddddddddddddd"
    })
    metrics_claim  = "metrics"
    probe_targets  = ["http://catalog.demo.svc:7700/health"]
    scrape_targets = ["app.demo.svc:9090"]
  }
  assert {
    condition = (
      length(local.jobs) == 4 &&
      length(kubernetes_deployment_v1.monitor.spec[0].template[0].spec[0].container) == 4 &&
      kubernetes_deployment_v1.monitor.spec[0].template[0].spec[0].volume[1].persistent_volume_claim[0].claim_name == "metrics" &&
      yamldecode(local.config["prometheus.yml"]).scrape_configs[3].metrics_path == "/probe"
    )
    error_message = "Enable the probe, custom scrapes, alerts and persistent metrics."
  }
}
run "missing_probe" {
  command = plan
  variables { probe_targets = ["http://app.demo.svc/health"] }
  expect_failures = [kubernetes_config_map_v1.config]
}
run "reject_credentials" {
  command = plan
  variables { probe_targets = ["https://example.invalid/health?param=private"] }
  expect_failures = [var.probe_targets]
}
run "reject_unpinned" {
  command = plan
  variables { images = merge(var.images, { grafana = "example.invalid/dashboard:latest" }) }
  expect_failures = [var.images]
}
