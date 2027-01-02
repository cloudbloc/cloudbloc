variable "kubeconfig" {
  type    = string
  default = "~/.kube/config"
}

variable "context" {
  type     = string
  nullable = false
  validation {
    condition     = length(trimspace(var.context)) > 0
    error_message = "Select an explicit context."
  }
}

variable "namespace" {
  type = string
}

variable "name" {
  type    = string
  default = "searchbloc"
}

variable "images" {
  type = object({ search = string, export = string })
}

variable "key_secret" {
  type = string
}

variable "clients" {
  type = set(object({ namespace = string, app = string }))
}

variable "project_id" {
  type = string
}

variable "bucket" {
  type = string
}

variable "location" {
  type = string
}

variable "writer" {
  type        = string
  description = "Google IAM principal of the exporter selected below."
}

variable "service_account" {
  type    = string
  default = null
}

variable "credentials_secret" {
  type    = string
  default = null
}

variable "max_snapshot_mib" {
  type    = number
  default = 1024
}
