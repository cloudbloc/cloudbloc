variable "edge" {
  type = object({ account = string, zone = string, hostname = string, tunnel = string, audience = string, team = string })
}

variable "enabled" {
  type    = bool
  default = false
}

variable "allow_write" {
  type    = bool
  default = false
}

variable "agentbloc_image" {
  description = "Published Agentbloc image used for the gateway and files adapter."
  type        = string
  validation {
    condition     = can(regex("^[^@[:space:]]+@sha256:[a-f0-9]{64}$", var.agentbloc_image))
    error_message = "Provide your published image pinned by SHA-256 digest."
  }
}
