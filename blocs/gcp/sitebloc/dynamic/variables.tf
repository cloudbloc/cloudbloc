variable "project_id" { type = string }
variable "name" { type = string }
variable "region" { type = string }
variable "image" {
  type    = string
  default = ""
  validation {
    condition     = var.image == "" || can(regex("@sha256:[0-9a-f]{64}$", var.image))
    error_message = "Pin the release image by digest."
  }
}
variable "manage_project_services" {
  description = "Enable APIs once per project. Disable for additional sites sharing the same project."
  type        = bool
  default     = true
}
