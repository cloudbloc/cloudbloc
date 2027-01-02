variable "namespace" {
  type    = string
  default = "obsbloc-demo"
}
variable "context" {
  type = string
  validation {
    condition     = length(trimspace(var.context)) > 0
    error_message = "Select an explicit context."
  }
}
variable "kubeconfig" {
  type    = string
  default = "~/.kube/config"
}
variable "images" {
  type = map(string)
}
variable "probe_targets" {
  type    = list(string)
  default = []
}
variable "scrape_targets" {
  type    = list(string)
  default = []
}
variable "metrics_claim" {
  type    = string
  default = null
}
