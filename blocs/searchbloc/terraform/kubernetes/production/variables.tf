variable "namespace" {
  type        = string
  nullable    = false
  description = "Existing namespace for the service, volumes and backup job."
}

variable "name" {
  type        = string
  default     = "searchbloc"
  nullable    = false
  description = "Leave room for the CronJob and PVC suffixes."
  validation {
    condition     = can(regex("^[a-z]([-a-z0-9]{0,43}[a-z0-9])?$", var.name))
    error_message = "Use a DNS label starting with a letter, up to 45 characters."
  }
}

variable "image" {
  type        = string
  nullable    = false
  description = "Digest-pinned Meilisearch image."
}

variable "key_secret" {
  type        = string
  nullable    = false
  description = "Name of the existing Secret with MEILI_MASTER_KEY."
}

variable "resources" {
  type = object({
    requests = map(string)
    limits   = map(string)
  })
  default     = null
  description = "Optional override for the underlying deployment's resource budget."
}

variable "clients" {
  type        = set(object({ namespace = string, app = string }))
  nullable    = false
  description = "Allowed namespace and app.kubernetes.io/name pairs."
  validation {
    condition = length(var.clients) > 0 && alltrue([for client in var.clients :
      can(regex("^[a-z0-9]([-a-z0-9]{0,61}[a-z0-9])?$", client.namespace)) &&
      can(regex("^[a-z0-9]([-a-z0-9_.]{0,61}[a-z0-9])?$", client.app))
    ])
    error_message = "Supply at least one explicit namespace and application label."
  }
}

variable "claims" {
  type        = object({ data = string, snapshots = string })
  default     = null
  description = "Existing dedicated PVCs. Omit to provision a protected pair."
  validation {
    condition = var.claims == null ? true : (
      var.claims.data != var.claims.snapshots && alltrue([
        for name in values(var.claims) : can(regex("^[a-z0-9]([-a-z0-9.]*[a-z0-9])?$", name))
      ])
    )
    error_message = "Use distinct, named claims for data and snapshots."
  }
}

variable "storage" {
  type = object({
    class         = optional(string)
    data_gib      = optional(number, 10)
    snapshots_gib = optional(number, 10)
  })
  nullable    = false
  default     = {}
  description = "Managed claim sizes and optional StorageClass. Ignored for existing claims."
  validation {
    condition     = alltrue([for size in [var.storage.data_gib, var.storage.snapshots_gib] : size >= 1 && floor(size) == size])
    error_message = "Supply positive, whole GiB sizes."
  }
}

variable "archive" {
  type = object({
    bucket             = string
    image              = string
    service_account    = optional(string)
    credentials_secret = optional(string)
    max_snapshot_mib   = optional(number, 1024)
  })
  nullable    = false
  description = "Dedicated GCS bucket, pinned Cloud CLI image, one writer identity and export size limit."
  validation {
    condition = (
      can(regex("^[a-z0-9][a-z0-9-]{1,61}[a-z0-9]$", var.archive.bucket)) &&
      can(regex("^[^ @]+@sha256:[0-9a-f]{64}$", var.archive.image)) &&
      var.archive.max_snapshot_mib >= 1 && floor(var.archive.max_snapshot_mib) == var.archive.max_snapshot_mib
    )
    error_message = "Use a simple bucket name, digest-pinned uploader and positive whole MiB limit."
  }
  validation {
    condition = (
      (var.archive.service_account == null) != (var.archive.credentials_secret == null) &&
      alltrue([for name in [var.archive.service_account, var.archive.credentials_secret] :
        name == null || can(regex("^[a-z0-9]([-a-z0-9.]*[a-z0-9])?$", name))
      ]) &&
      var.archive.credentials_secret != var.key_secret
    )
    error_message = "Select either a workload service account or a separate credentials Secret."
  }
}

variable "restore_claim" {
  type        = string
  default     = null
  description = "Isolated first boot only. Read restore.snapshot from this separate claim."
  validation {
    condition = var.restore_claim == null ? true : (
      var.claims == null && endswith(var.name, "-recovery") &&
      can(regex("^[a-z0-9]([-a-z0-9.]*[a-z0-9])?$", var.restore_claim)) &&
      !contains(["${var.name}-data", "${var.name}-snapshots"], var.restore_claim)
    )
    error_message = "Restore into a new -recovery instance with managed empty storage and a separate import claim."
  }
}
