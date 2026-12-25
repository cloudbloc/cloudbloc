variable "admin_password" {
  description = "Nextcloud bootstrap password supplied privately at deployment time."
  type        = string
  sensitive   = true
  nullable    = false

  validation {
    condition     = length(trimspace(var.admin_password)) > 0
    error_message = "Supply a nonempty Nextcloud bootstrap password."
  }
}
