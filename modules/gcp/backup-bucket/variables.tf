variable "project_id" {
  type     = string
  nullable = false
}
variable "name" {
  type        = string
  nullable    = false
  description = "Globally unique name for a new, dedicated archive."
}
variable "location" {
  type     = string
  nullable = false
}
variable "writer" {
  type        = string
  nullable    = false
  description = "One existing service account or federated Kubernetes service account principal."
  validation {
    condition = can(regex(
      "^(serviceAccount:[a-z0-9-]+@[a-z0-9.-]+[.]iam[.]gserviceaccount[.]com|principal://iam[.]googleapis[.]com/projects/[0-9]+/locations/global/workloadIdentityPools/[a-z0-9.-]+/subject/ns/[a-z0-9-]+/sa/[a-z0-9.-]+)$",
      var.writer
    ))
    error_message = "Specify a single workload identity. Groups and public principals are unsupported."
  }
}
variable "expire_days" {
  type     = number
  default  = 14
  nullable = false
  validation {
    condition     = floor(var.expire_days) == var.expire_days && var.expire_days >= 7 && var.expire_days <= 365
    error_message = "Choose 7 to 365 whole days before lifecycle deletion."
  }
}
