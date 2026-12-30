variable "namespace" {
  description = "Kubernetes namespace to deploy SearchBloc into."
  type        = string
}

variable "app_name" {
  description = "Name for the Meilisearch app/deployment/service."
  type        = string
  default     = "searchbloc"
}

variable "labels" {
  description = "Extra labels to add to resources."
  type        = map(string)
  default     = {}
}

variable "replicas" {
  description = "Number of Meilisearch replicas (1 for cheapest)."
  type        = number
  default     = 1
}

variable "image" {
  description = "Meilisearch container image."
  type        = string
  default     = "getmeili/meilisearch:v1.11.1@sha256:2ab0c8bdf58b7305e48af7372c47d5638d51dc1bb3a59c8e2b07eca6fe7176e9"
}

variable "storage_size" {
  description = "PersistentVolumeClaim size for Meilisearch data."
  type        = string
  default     = "10Gi"
}

variable "storage_class_name" {
  description = "StorageClass name to use for the PVC."
  type        = string
  default     = "standard-rwo"
}

variable "resources" {
  description = "CPU/memory requests and limits for the Meilisearch container."
  type = object({
    requests_cpu    = string
    requests_memory = string
    limits_cpu      = string
    limits_memory   = string
  })

  default = {
    requests_cpu    = "250m"
    requests_memory = "512Mi"
    limits_cpu      = "500m"
    limits_memory   = "1Gi"
  }
}

variable "master_key" {
  description = "Meilisearch master key (used to derive other keys)."
  type        = string
  sensitive   = true
}

variable "public_search_key" {
  description = "Public read-only Meilisearch API key injected into the demo UI (never use master key). Leave empty for unsecured/demo."
  type        = string
  default     = ""
}

# fresh-volume rotation knobs
variable "data_rev" {
  description = "Bump to force a brand-new volume and DB directory (e.g., 1,2,3)."
  type        = number
  default     = 1
}

variable "project_id" {
  description = "GCP project ID hosting the bucket & SA"
  type        = string
}


variable "backup_bucket_name" {
  description = "GCS bucket name (no gs://), e.g. 'searchbloc-backup-bucket'"
  type        = string
  default     = "searchbloc-backup-bucket"
}

variable "backup_bucket_location" {
  type    = string
  default = "US" # or "NORTHAMERICA-NORTHEAST1" for Toronto region, etc.
}

variable "busybox_image" {
  type        = string
  description = "Container image for busybox. Preserve the current reference during upgrades."
  default     = "busybox:1.36@sha256:73aaf090f3d85aa34ee199857f03fa3a95c8ede2ffd4cc2cdb5b94e566b11662"
}

variable "nginx_image" {
  type        = string
  description = "Container image for nginx. Preserve the current reference during upgrades."
  default     = "nginx:1.27-alpine@sha256:65645c7bb6a0661892a8b03b89d0743208a18dd2f3f17a54ef4b76fb8e2f2a10"
}

variable "backup_image" {
  type        = string
  description = "Container image for gcr.io/google.com/cloudsdktool/google-cloud-cli. Preserve the current reference during upgrades."
  default     = "gcr.io/google.com/cloudsdktool/google-cloud-cli:latest@sha256:b70178d4dcebde00d0036890205b902ec6b6623f5c42dba4de592e2a36e979be"
}
