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
