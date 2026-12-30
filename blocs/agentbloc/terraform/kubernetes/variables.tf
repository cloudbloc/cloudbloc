variable "edge" {
  type = object({
    account  = string
    zone     = string
    hostname = string
    tunnel   = string
    audience = string
    team     = string
  })
  validation {
    condition     = can(regex("^[a-f0-9]{64}$", var.edge.audience)) && can(regex("^[a-z0-9.-]+$", var.edge.hostname))
    error_message = "Supply a dedicated Access audience and exact hostname."
  }
}

variable "enabled" {
  type    = bool
  default = false
}

variable "adapters" {
  description = "Trusted sidecar images, optional Secret names and non-sensitive configuration."
  type = map(object({
    image      = string
    secret_ref = optional(string)
    env        = optional(map(string), {})
  }))
  validation {
    condition     = length(var.adapters) > 0 && alltrue([for id, cfg in var.adapters : can(regex("^[a-z][a-z0-9-]{0,39}$", id)) && length(trimspace(cfg.image)) > 0])
    error_message = "Configure at least one adapter with a lowercase DNS label up to 40 characters starting with a letter."
  }
}

variable "namespace" {
  type    = string
  default = "agentbloc"
}

variable "image" { type = string }
variable "connector_image" { type = string }
