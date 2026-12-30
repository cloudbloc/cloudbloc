# Preserve existing objects during a type migration. See docs/kubernetes-v1.md.

removed {
  from = kubernetes_config_map.nginx_conf
  lifecycle { destroy = false }
}

removed {
  from = kubernetes_config_map.ui
  lifecycle { destroy = false }
}

removed {
  from = kubernetes_deployment.meili
  lifecycle { destroy = false }
}

removed {
  from = kubernetes_persistent_volume_claim.data
  lifecycle { destroy = false }
}

removed {
  from = kubernetes_secret.meili
  lifecycle { destroy = false }
}

removed {
  from = kubernetes_service.meili
  lifecycle { destroy = false }
}

removed {
  from = kubernetes_service_account.backup
  lifecycle { destroy = false }
}
