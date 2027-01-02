variable "namespace" {
  type        = string
  nullable    = false
  description = "Existing namespace for the monitoring pod and its configuration."
}
variable "name" {
  type     = string
  default  = "obsbloc"
  nullable = false
  validation {
    condition     = can(regex("^[a-z]([-a-z0-9]{0,61}[a-z0-9])?$", var.name))
    error_message = "Use a Kubernetes service name."
  }
}
variable "admin_secret" {
  type        = string
  nullable    = false
  description = "Existing Secret containing the Grafana admin-password field."
  validation {
    condition     = length(trimspace(var.admin_secret)) > 0
    error_message = "Provide a Secret name."
  }
}
variable "images" {
  type = object({
    grafana      = string
    prometheus   = string
    alertmanager = optional(string)
    probe        = optional(string)
  })
  nullable    = false
  description = "Digest-pinned images. Supply alertmanager to enable local alerts and probe for HTTP health checks."
  validation {
    condition     = alltrue([for image in concat([var.images.grafana, var.images.prometheus], var.images.alertmanager[*], var.images.probe[*]) : can(regex("^[^ @]+@sha256:[0-9a-f]{64}$", image))])
    error_message = "Use image references pinned by SHA-256 digest."
  }
}
variable "metrics_claim" {
  type        = string
  default     = null
  description = "Optional existing Prometheus PVC. Without it metrics are temporary."
}
variable "retention_hours" {
  type     = number
  default  = 24
  nullable = false
  validation {
    condition     = var.retention_hours >= 1 && var.retention_hours <= 720 && floor(var.retention_hours) == var.retention_hours
    error_message = "Select 1–720 whole hours."
  }
}
variable "probe_targets" {
  type        = list(string)
  default     = []
  nullable    = false
  description = "Trusted HTTP service health URLs without credentials or query parameters."
  validation {
    condition     = alltrue([for url in var.probe_targets : can(regex("^https?://[a-zA-Z0-9.-]+(:[0-9]+)?(/[a-zA-Z0-9_/-]*)?$", url))])
    error_message = "Provide plain HTTP or HTTPS health URLs."
  }
}
variable "scrape_targets" {
  type        = list(string)
  default     = []
  nullable    = false
  description = "Optional trusted Prometheus metrics endpoints (host:port)."
  validation {
    condition     = alltrue([for target in var.scrape_targets : can(regex("^[a-zA-Z0-9.-]+:[0-9]+$", target))])
    error_message = "Provide host:port targets."
  }
}
