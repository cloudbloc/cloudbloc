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

variable "tunnel_id" {
  description = "ID of the dedicated tunnel for this application."
  type        = string
}

variable "tunnel_hostname" {
  description = "Hostname routed through the dedicated tunnel."
  type        = string
}

variable "node_ip" {
  description = "Private node address used for direct access."
  type        = string
}

variable "scan_paths" {
  description = "Optional Nextcloud paths to rescan after cron runs."
  type        = list(string)
  default     = []
  validation {
    condition     = alltrue([for path in var.scan_paths : can(regex("^[a-zA-Z0-9_@.-]+/files/[a-zA-Z0-9 _./-]+$", path)) && !contains(split("/", path), "..")])
    error_message = "Use account/files/folder paths without shell syntax or parent traversal."
  }
}

variable "cloudflared_image" {
  type        = string
  description = "Override the module connector image during upgrades."
  default     = null
}
