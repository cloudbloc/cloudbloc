variable "kubeconfig" {
  type    = string
  default = "~/.kube/config"
}

variable "context" {
  type        = string
  description = "Explicit kubeconfig context for the example."
  validation {
    condition     = length(trimspace(var.context)) > 0
    error_message = "Select a context explicitly."
  }
}

variable "namespace" {
  type    = string
  default = "searchbloc-demo"
}

variable "storage_class" {
  type        = string
  description = "Use the cluster default unless a specific class is supplied."
  default     = null
}

variable "image" {
  type        = string
  description = "Reviewed Meilisearch image with digest."
}

variable "enable_snapshots" {
  type    = bool
  default = false
}
