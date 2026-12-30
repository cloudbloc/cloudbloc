variable "namespace" {
  description = "Kubernetes namespace for ObsBloc"
  type        = string
}

variable "edge_ip_name" {
  description = "Name of the global static IP for the GCE Ingress"
  type        = string
}

variable "app_name" {
  description = "Base name used for Grafana resources (svc/ingress/cert)"
  type        = string
  default     = "obsbloc"
}

variable "replicas" {
  description = "Grafana replicas"
  type        = number
  default     = 1
}

variable "labels" {
  description = "Labels applied to resources"
  type        = map(string)
  default     = {}
}

variable "domains" {
  description = "Hostnames served by this Ingress (e.g., [\"obsbloc.cloudbloc.io\"])"
  type        = list(string)
}

variable "grafana_image" {
  description = "Grafana container image"
  type        = string
  default     = "grafana/grafana:10.4.5@sha256:c2f484c66179ddd2acae789ecaf8f283359a5ebc597e28253c794a229eb2d3f6"
}

variable "prometheus_image" {
  description = "Prometheus container image"
  type        = string
  default     = "prom/prometheus:v2.53.0@sha256:075b1ba2c4ebb04bc3a6ab86c06ec8d8099f8fda1c96ef6d104d9bb1def1d8bc"
}

# Use an existing Cloud DNS managed zone (do NOT create a zone here)
variable "zone_name" {
  description = "Existing Cloud DNS managed zone NAME (not DNS name). Example: 'cloudbloc-io'"
  type        = string

  validation {
    condition     = length(var.zone_name) > 0
    error_message = "zone_name must be a non-empty managed zone NAME."
  }
}

# Optional: name of an existing Cloud Armor policy to attach
variable "cloudarmor_policy" {
  description = "Cloud Armor security policy name to attach to the GCE Ingress"
  type        = string
  default     = null
}

# Optional: let callers add any extra annotations
variable "extra_ingress_annotations" {
  description = "Additional annotations to merge into the Ingress"
  type        = map(string)
  default     = {}
}

variable "enable_searchbloc" {
  type    = bool
  default = false
}

variable "searchbloc_domains" {
  type    = list(string)
  default = [] # e.g. ["searchbloc.cloudbloc.io","www.searchbloc.cloudbloc.io"]
}

variable "searchbloc_service" {
  type    = string
  default = "searchbloc"
}

variable "searchbloc_port" {
  type    = number
  default = 80 # fronted port
}

variable "dashboards_json" {
  description = "Map of filename -> dashboard JSON. If empty, a tiny default is created."
  type        = map(string)
  default     = {}
}

variable "prometheus_retention" {
  description = "Prometheus TSDB retention period"
  type        = string
  default     = "3d"
}

variable "prometheus_retention_size" {
  description = "Prometheus TSDB retention size in GB"
  type        = string
  default     = "8GB"
}

variable "prometheus_storage_size" {
  description = "PVC size for Prometheus TSDB"
  type        = string
  default     = "10Gi"
}

variable "prometheus_storage_class" {
  description = "Optional StorageClass name for the PVC"
  type        = string
  default     = "standard-rwo"
}

variable "data_rev" {
  description = "Bump to force a brand-new volume and Prom DB directory"
  type        = number
  default     = 1
}

variable "additional_routes" {
  description = "Extra ingress hosts mapped to services in this namespace."
  type = map(object({
    service = string
    port    = optional(number, 80)
  }))
  default  = {}
  nullable = false

  validation {
    condition = alltrue([
      for host, route in var.additional_routes :
      can(regex("^[a-z0-9][a-z0-9.-]*[a-z0-9]$", host)) &&
      trimspace(route.service) != "" &&
      route.port >= 1 && route.port <= 65535 && floor(route.port) == route.port
    ])
    error_message = "Specify a lowercase hostname, a service name and an integer port from 1 to 65535."
  }
}

variable "busybox_image" {
  type        = string
  description = "Container image for busybox. Preserve the current reference during upgrades."
  default     = "busybox:1.36@sha256:73aaf090f3d85aa34ee199857f03fa3a95c8ede2ffd4cc2cdb5b94e566b11662"
}

variable "alertmanager_image" {
  type        = string
  description = "Container image for quay.io/prometheus/alertmanager. Preserve the current reference during upgrades."
  default     = "quay.io/prometheus/alertmanager:v0.27.0@sha256:e13b6ed5cb929eeaee733479dce55e10eb3bc2e9c4586c705a4e8da41e5eacf5"
}
