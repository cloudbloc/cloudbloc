output "endpoint" {
  description = "Internal service URL for clients using cluster DNS."
  value       = "http://${kubernetes_service_v1.search.metadata[0].name}.${var.namespace}.svc:7700"
}
