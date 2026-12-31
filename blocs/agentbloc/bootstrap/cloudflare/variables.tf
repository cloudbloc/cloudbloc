variable "account_id" {
  type = string
  validation {
    condition     = can(regex("^[a-f0-9]{32}$", var.account_id))
    error_message = "Use a Cloudflare account ID."
  }
}

variable "hostname" {
  type = string
  validation {
    condition = length(var.hostname) <= 253 && length(split(".", var.hostname)) >= 3 && alltrue([
      for part in split(".", var.hostname) : can(regex("^[a-z0-9]([a-z0-9-]{0,61}[a-z0-9])?$", part))
    ])
    error_message = "Use a dedicated lowercase hostname without wildcards or paths."
  }
}

variable "service_token_id" {
  description = "The dedicated Access service token UUID. Never supply the client secret."
  type        = string
  validation {
    condition     = can(regex("^[a-f0-9]{8}(-[a-f0-9]{4}){3}-[a-f0-9]{12}$", var.service_token_id))
    error_message = "Use a service token UUID."
  }
}
