locals {
  alerts     = var.images.alertmanager != null
  probes     = var.images.probe != null
  datasource = { type = "prometheus", uid = "obs-prom" }
  jobs = concat(
    [{ job_name = "prometheus", static_configs = [{ targets = ["127.0.0.1:9090"] }] }],
    length(var.scrape_targets) > 0 ? [{ job_name = "services", static_configs = [{ targets = var.scrape_targets }] }] : [],
    local.alerts ? [{ job_name = "alertmanager", static_configs = [{ targets = ["127.0.0.1:9093"] }] }] : [],
    local.probes ? [{
      job_name       = "http"
      metrics_path   = "/probe"
      params         = { module = ["health"] }
      static_configs = [{ targets = var.probe_targets }]
      relabel_configs = [
        { source_labels = ["__address__"], target_label = "__param_target" },
        { source_labels = ["__param_target"], target_label = "instance" },
        { target_label = "__address__", replacement = "127.0.0.1:9115" }
      ]
    }] : []
  )
  config = {
    "prometheus.yml" = yamlencode(merge({
      global         = { scrape_interval = "15s", evaluation_interval = "15s" }
      scrape_configs = local.jobs
      rule_files     = ["/config/rules.yml"]
    }, local.alerts ? { alerting = { alertmanagers = [{ static_configs = [{ targets = ["127.0.0.1:9093"] }] }] } } : {}))
    "rules.yml" = yamlencode({ groups = [{ name = "availability", rules = [{
      alert       = "TargetUnavailable", expr = "up == 0 or probe_success == 0", for = "2m",
      annotations = { summary = "Check {{ $labels.instance }}" }
    }] }] })
    "alertmanager.yml" = yamlencode({ route = { receiver = "local" }, receivers = [{ name = "local" }] })
    "probe.yml"        = yamlencode({ modules = { health = { prober = "http", timeout = "5s", http = { preferred_ip_protocol = "ip4", follow_redirects = false } } } })
    "datasource.yaml" = yamlencode({ apiVersion = 1, datasources = [merge(local.datasource, {
      name = "Prometheus", access = "proxy", url = "http://127.0.0.1:9090", isDefault = true, editable = false
    })] })
    "provider.yaml" = yamlencode({ apiVersion = 1, providers = [{
      name = "Obsbloc", type = "file", disableDeletion = true, options = { path = "/dashboards" }
    }] })
    "overview.json" = jsonencode(local.overview)
  }
}

resource "kubernetes_config_map_v1" "config" {
  metadata {
    name      = var.name
    namespace = var.namespace
  }
  data = local.config
  lifecycle {
    precondition {
      condition     = local.probes == (length(var.probe_targets) > 0)
      error_message = "Configure the probe image and HTTP targets together."
    }
  }
}
