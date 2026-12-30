# Preserve existing objects during a type migration. See docs/kubernetes-v1.md.

removed {
  from = kubernetes_cluster_role.prometheus
  lifecycle { destroy = false }
}

removed {
  from = kubernetes_cluster_role_binding.prometheus
  lifecycle { destroy = false }
}

removed {
  from = kubernetes_config_map.alertmanager_config
  lifecycle { destroy = false }
}

removed {
  from = kubernetes_config_map.grafana_dashboard_provider
  lifecycle { destroy = false }
}

removed {
  from = kubernetes_config_map.grafana_dashboards
  lifecycle { destroy = false }
}

removed {
  from = kubernetes_config_map.grafana_datasource
  lifecycle { destroy = false }
}

removed {
  from = kubernetes_config_map.grafana_ini
  lifecycle { destroy = false }
}

removed {
  from = kubernetes_config_map.prometheus
  lifecycle { destroy = false }
}

removed {
  from = kubernetes_config_map.prometheus_rules
  lifecycle { destroy = false }
}

removed {
  from = kubernetes_deployment.alertmanager
  lifecycle { destroy = false }
}

removed {
  from = kubernetes_deployment.grafana
  lifecycle { destroy = false }
}

removed {
  from = kubernetes_deployment.prometheus
  lifecycle { destroy = false }
}

removed {
  from = kubernetes_namespace.namespace
  lifecycle { destroy = false }
}

removed {
  from = kubernetes_persistent_volume_claim.prometheus
  lifecycle { destroy = false }
}

removed {
  from = kubernetes_service.alertmanager
  lifecycle { destroy = false }
}

removed {
  from = kubernetes_service.grafana
  lifecycle { destroy = false }
}

removed {
  from = kubernetes_service.prometheus
  lifecycle { destroy = false }
}

removed {
  from = kubernetes_service_account.prometheus
  lifecycle { destroy = false }
}
