# Preserve existing objects during a type migration. See docs/kubernetes-v1.md.

removed {
  from = kubernetes_config_map.web_html
  lifecycle { destroy = false }
}

removed {
  from = kubernetes_deployment.app
  lifecycle { destroy = false }
}

removed {
  from = kubernetes_namespace.namespace
  lifecycle { destroy = false }
}

removed {
  from = kubernetes_service.web
  lifecycle { destroy = false }
}
