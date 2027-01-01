terraform {
  required_providers {
    kubernetes = {
      source  = "hashicorp/kubernetes"
      version = "~> 3.1"
    }
  }
}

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

resource "kubernetes_manifest" "app" {
  manifest = {
    apiVersion = "apps/v1"
    kind       = "Deployment"
    metadata   = { name = var.app.name, namespace = var.app.namespace }
    spec = {
      replicas = 1
      strategy = { type = "Recreate" }
      selector = { matchLabels = { app = var.app.name } }
      template = {
        metadata = { labels = { app = var.app.name } }
        spec = {
          hostNetwork                  = var.app.host_network
          automountServiceAccountToken = false
          securityContext = {
            runAsNonRoot   = true
            runAsUser      = var.app.uid
            runAsGroup     = var.app.uid
            fsGroup        = var.app.uid
            seccompProfile = { type = "RuntimeDefault" }
          }
          containers = [{
            name            = var.app.name
            image           = var.app.image
            imagePullPolicy = var.app.pull_policy
            env = [for e in var.app.environment : merge(
              { name = e.name },
              e.secret == null ? { value = e.value } : {},
              e.secret == null ? {} : { valueFrom = { secretKeyRef = e.secret } }
            )]
            resources = { requests = var.app.requests, limits = var.app.limits }
            securityContext = {
              allowPrivilegeEscalation = false
              readOnlyRootFilesystem   = true
              capabilities             = { drop = ["ALL"] }
            }
            readinessProbe = {
              tcpSocket     = merge({ port = var.app.port }, var.app.probe_host == null ? {} : { host = var.app.probe_host })
              periodSeconds = 5
            }
            volumeMounts = [
              { name = "data", mountPath = var.app.mount_path },
              { name = "temp", mountPath = "/tmp" }
            ]
          }]
          volumes = [
            { name = "data", persistentVolumeClaim = { claimName = var.app.claim } },
            { name = "temp", emptyDir = { sizeLimit = var.app.scratch_limit } }
          ]
        }
      }
    }
  }

  lifecycle {
    prevent_destroy = true
  }
}
