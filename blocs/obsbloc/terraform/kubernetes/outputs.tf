output "endpoint" {
  description = "Internal dashboard URL."
  value       = "http://${kubernetes_service_v1.grafana.metadata[0].name}.${var.namespace}.svc:3000"
}
