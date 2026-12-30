variable "project_id" {
  description = "The GCP project ID"
  type        = string
}

variable "region" {
  description = "The GCP region to deploy resources in"
  type        = string
}

variable "location" {
  description = "GKE location (use a ZONE like us-central1-a for cheapest)"
  type        = string
  default     = "us-central1"
}

variable "environment" {
  description = "Environment name (e.g., dev, stg, prd)"
  type        = string
  default     = "prd"
}

variable "cluster_name" {
  description = "The GKE cluster name"
  type        = string
  default     = "cloudbloc-gke-prd"
}

variable "edge_ip_name" {
  description = "The edge IP name"
  type        = string
  default     = "cloudbloc-edge-ip"
}

variable "app_namespace" {
  description = "Kubernetes namespace for the app"
  type        = string
  default     = "appbloc"
}

variable "app_image" {
  description = "Container image for the app"
  type        = string
  default     = "nginx:stable@sha256:3365b0811db5367912f2591c660ec6b4ec3795f3a9e02f675104d1bd25bbb652"
}

variable "app_port" {
  description = "Container port"
  type        = number
  default     = 80
}

variable "app_replicas" {
  description = "Replica count"
  type        = number
  default     = 1
}

variable "domains" {
  type    = list(string)
  default = ["example.org", "www.example.org"]
}

variable "html_path" {
  description = "Path to the HTML file to serve (relative to the Terraform root)."
  type        = string
  default     = "index.html"
}

variable "security_policy_name" {
  type        = string
  description = "Cloud Armor security policy name to attach to the Ingress"
  default     = "edge-armor-shared"
}
