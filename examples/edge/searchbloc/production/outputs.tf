output "health_url" {
  value = module.search.health_url
}

output "endpoint" {
  value = module.search.endpoint
}

output "prometheus_rules" {
  value = module.search.prometheus_rules
}

output "capacity" {
  description = "Sizing estimate assuming one full-size upload daily. Actual usage can vary."
  value = merge(module.search.capacity, {
    archive_gib = module.search.capacity.daily_snapshot_mib * module.backups.storage_window_days / 1024
  })
}
