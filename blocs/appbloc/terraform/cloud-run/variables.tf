variable "runtime_service_account" {
  description = "Existing user-managed service account in this project. Omit to create a dedicated identity."
  type        = object({ email = string })
  default     = null
  validation {
    condition = var.runtime_service_account == null ? true : can(regex(
      "^[a-z][a-z0-9-]{4,28}[a-z0-9]@[a-z][a-z0-9-]{4,28}[a-z0-9][.]iam[.]gserviceaccount[.]com$",
      var.runtime_service_account.email
    ))
    error_message = "Provide a user-managed service account email."
  }
}

variable "memory_mib" {
  type        = number
  default     = 512
  nullable    = false
  description = "Memory limit per instance in MiB."
  validation {
    condition     = contains([512, 1024, 2048], var.memory_mib)
    error_message = "Use 512, 1024 or 2048 MiB."
  }
}
variable "app_name" {
  type = string
  validation {
    condition     = can(regex("^[a-z][a-z0-9-]{0,24}[a-z0-9]$", var.app_name))
    error_message = "Use a 2–26 character lowercase service name starting with a letter and ending with a letter or digit."
  }
}
variable "image" {
  type = string
  validation {
    condition     = can(regex("^[a-z0-9][a-z0-9./_-]*@sha256:[a-f0-9]{64}$", var.image))
    error_message = "Provide a registry image pinned by SHA-256 digest."
  }
}
variable "container_port" {
  type = number
  validation {
    condition     = var.container_port >= 1 && var.container_port <= 65535 && floor(var.container_port) == var.container_port
    error_message = "Use an integer TCP port from 1 to 65535."
  }
}
variable "health_path" {
  type    = string
  default = "/"
  validation {
    condition     = startswith(var.health_path, "/")
    error_message = "Provide an HTTP path starting with a slash."
  }
}
variable "project_id" { type = string }
variable "region" { type = string }
variable "manage_project_services" {
  type        = bool
  default     = false
  description = "Enable once per project when this stack owns API activation."
}
