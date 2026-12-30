# Preserve existing objects during a type migration. See docs/kubernetes-v1.md.

removed {
  from = kubernetes_config_map.cloudflared_config
  lifecycle { destroy = false }
}

removed {
  from = kubernetes_deployment.cloudflared
  lifecycle { destroy = false }
}

removed {
  from = kubernetes_secret.cloudflared_credentials
  lifecycle { destroy = false }
}
