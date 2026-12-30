output "deployment" {
  description = "Apply this manifest after creating the namespace and secrets. No inbound Service is required."
  value       = local.deployment
}
