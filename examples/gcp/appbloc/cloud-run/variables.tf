variable "runtime_service_account" {
  type    = object({ email = string })
  default = null
}

variable "memory_mib" {
  type    = number
  default = 512
}
variable "project_id" { type = string }
variable "region" { type = string }
variable "app_name" { type = string }
variable "image" { type = string }
variable "container_port" { type = number }
variable "health_path" { type = string }
variable "manage_project_services" {
  type    = bool
  default = false
}
