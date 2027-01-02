output "endpoint" {
  value       = module.search.endpoint
  description = "Internal HTTP endpoint. Restrict client keys to the indexes and operations needed."
}

output "health_url" {
  value       = "${module.search.endpoint}/health"
  description = "Optional Obsbloc probe target. Include the probe pod among the allowed clients."
}

output "claims" {
  value = local.claims
}

output "capacity" {
  description = "Requested managed storage, export scratch and daily upload budget. Existing PVC sizes are unknown."
  value = {
    managed_gib        = var.claims == null ? sum(values(local.sizes)) : null
    scratch_mib        = var.archive.max_snapshot_mib + 256
    daily_snapshot_mib = var.archive.max_snapshot_mib
  }
}

output "prometheus_rules" {
  description = "Install in a Prometheus scraping kube-state-metrics and kubelet volume stats."
  value = yamlencode({
    groups = [{
      name = "${var.namespace}.${var.name}"
      rules = concat([{
        alert       = "SearchUnavailable"
        expr        = "${local.available} < 1 or absent(${local.available})"
        for         = "5m"
        labels      = local.alert_labels
        annotations = { summary = "Check the search deployment, readiness and metrics scrape." }
        }], local.restoring ? [] : [{
        alert       = "SearchArchiveOverdue"
        expr        = "time() - (${local.last_export} or on(namespace, cronjob) ${local.created}) > 108000 or absent(${local.created})"
        for         = "10m"
        labels      = local.alert_labels
        annotations = { summary = "No successful export in 30 hours. Check the CronJob and verify the latest object." }
        }], [for role, claim in local.claims : {
        alert       = "SearchVolumeLow"
        expr        = "kubelet_volume_stats_available_bytes{namespace=\"${var.namespace}\",persistentvolumeclaim=\"${claim}\"} / kubelet_volume_stats_capacity_bytes{namespace=\"${var.namespace}\",persistentvolumeclaim=\"${claim}\"} < 0.15"
        for         = "10m"
        labels      = merge(local.alert_labels, { volume = role })
        annotations = { summary = "Less than 15% free on the search ${role} volume." }
      }])
    }]
  })
}

locals {
  alert_labels = { severity = "warning", searchbloc = var.name, namespace = var.namespace }
  available    = "kube_deployment_status_replicas_available{namespace=\"${var.namespace}\",deployment=\"${var.name}\"}"
  job_labels   = "namespace=\"${var.namespace}\",cronjob=\"${local.job_name}\""
  last_export  = "kube_cronjob_status_last_successful_time{${local.job_labels}}"
  created      = "kube_cronjob_created{${local.job_labels}}"
}
