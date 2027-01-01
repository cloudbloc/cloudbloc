variable "app" {
  description = "Single-writer service on an existing claim. Image releases are managed externally."
  type = object({
    name          = string
    namespace     = string
    image         = string
    pull_policy   = optional(string, "IfNotPresent")
    host_network  = optional(bool, false)
    probe_host    = optional(string)
    port          = number
    uid           = number
    claim         = string
    mount_path    = string
    scratch_limit = string
    requests      = map(string)
    limits        = map(string)
    environment = list(object({
      name  = string
      value = optional(string)
      secret = optional(object({
        name     = string
        key      = string
        optional = optional(bool, false)
      }))
    }))
  })

  validation {
    condition     = alltrue([for e in var.app.environment : (e.value == null) != (e.secret == null)])
    error_message = "Set exactly one literal value or secret reference per environment variable."
  }
}
