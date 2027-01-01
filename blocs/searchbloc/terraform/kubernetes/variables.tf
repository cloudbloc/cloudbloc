variable "namespace" {
  type        = string
  description = "Existing namespace containing the claims and Secret."
  nullable    = false
  validation {
    condition     = can(regex("^[a-z0-9]([-a-z0-9]{0,61}[a-z0-9])?$", var.namespace))
    error_message = "Use a Kubernetes namespace label."
  }
}

variable "name" {
  type        = string
  description = "Deployment and internal service name."
  default     = "searchbloc"
  nullable    = false
  validation {
    condition     = can(regex("^[a-z]([-a-z0-9]{0,61}[a-z0-9])?$", var.name))
    error_message = "Use a service label starting with a letter."
  }
}

variable "data_claim" {
  type        = string
  description = "Existing writable PVC dedicated to this instance. Use an empty claim for a new database."
  nullable    = false
  validation {
    condition     = length(trimspace(var.data_claim)) > 0
    error_message = "Supply the name of a data claim."
  }
}

variable "key_secret" {
  type = object({
    name = string
    key  = optional(string, "MEILI_MASTER_KEY")
  })
  description = "Reference to an existing Kubernetes Secret. Supply only the name and field."
  nullable    = false
  validation {
    condition     = can(regex("^[a-z0-9]([-a-z0-9.]*[a-z0-9])?$", var.key_secret.name)) && can(regex("^[-a-zA-Z0-9_.]+$", var.key_secret.key))
    error_message = "Supply a Secret name and a valid key reference."
  }
}

variable "image" {
  type        = string
  description = "Reviewed Meilisearch image pinned by digest."
  nullable    = false
  validation {
    condition     = can(regex("^[^ @]+@sha256:[0-9a-f]{64}$", var.image))
    error_message = "Supply a digest-pinned Meilisearch image."
  }
}

variable "resources" {
  type = object({
    requests = map(string)
    limits   = map(string)
  })
  default = {
    requests = { cpu = "100m", memory = "256Mi" }
    limits   = { cpu = "1", memory = "1Gi" }
  }
  nullable = false
}

variable "snapshots" {
  description = "Optional separate PVC for scheduled snapshots or one-time restore from a snapshot filename."
  type = object({
    claim            = string
    interval_seconds = optional(number, 86400)
    restore_file     = optional(string)
  })
  default = null
  validation {
    condition = var.snapshots == null ? true : (
      try(length(trimspace(var.snapshots.claim)) > 0, false) &&
      var.snapshots.interval_seconds >= 60 &&
      floor(var.snapshots.interval_seconds) == var.snapshots.interval_seconds &&
      (var.snapshots.restore_file == null || can(regex("^[a-zA-Z0-9_-][a-zA-Z0-9_.-]*[.]snapshot$", var.snapshots.restore_file)))
    )
    error_message = "Use a claim, an integer interval of at least 60 seconds and a plain .snapshot filename for restore."
  }
}
