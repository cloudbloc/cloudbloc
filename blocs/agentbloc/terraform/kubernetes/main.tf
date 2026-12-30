terraform {
  required_providers {
    cloudflare = { source = "cloudflare/cloudflare", version = "~> 5.0" }
  }
}
variable "edge" {
  type = object({
    account  = string
    zone     = string
    hostname = string
    tunnel   = string
    audience = string
    team     = string
  })
  validation {
    condition     = can(regex("^[a-f0-9]{64}$", var.edge.audience)) && can(regex("^[a-z0-9.-]+$", var.edge.hostname))
    error_message = "Supply a dedicated Access audience and exact hostname."
  }
}
variable "enabled" {
  type    = bool
  default = false
}
variable "adapters" {
  description = "Trusted sidecar images, optional Secret names and non-sensitive configuration."
  type = map(object({
    image      = string
    secret_ref = optional(string)
    env        = optional(map(string), {})
  }))
  validation {
    condition     = length(var.adapters) > 0 && alltrue([for id, cfg in var.adapters : can(regex("^[a-z][a-z0-9-]{0,39}$", id)) && length(trimspace(cfg.image)) > 0])
    error_message = "Configure at least one adapter with a lowercase DNS label up to 40 characters starting with a letter."
  }
}
variable "namespace" {
  type    = string
  default = "agentbloc"
}
variable "image" { type = string }
variable "connector_image" { type = string }


resource "cloudflare_zero_trust_tunnel_cloudflared_config" "gateway" {
  account_id = var.edge.account
  tunnel_id  = var.edge.tunnel
  config = {
    ingress = [{
      hostname       = var.edge.hostname
      path           = "^/mcp$"
      service        = var.enabled ? "http://127.0.0.1:8080" : "http_status:403"
      origin_request = { access = { required = true, team_name = var.edge.team, aud_tag = [var.edge.audience] } }
    }, { service = "http_status:404" }]
  }
}
resource "cloudflare_dns_record" "gateway" {
  zone_id    = var.edge.zone
  name       = var.edge.hostname
  type       = "CNAME"
  content    = "${var.edge.tunnel}.cfargotunnel.com"
  proxied    = true
  ttl        = 1
  depends_on = [cloudflare_zero_trust_tunnel_cloudflared_config.gateway]
}

locals {
  security = { allowPrivilegeEscalation = false, readOnlyRootFilesystem = true, capabilities = { drop = ["ALL"] } }
}
output "deployment" {
  description = "Apply this manifest after creating the namespace and secrets. No inbound Service is required."
  value = {
    apiVersion = "apps/v1"
    kind       = "Deployment"
    metadata   = { name = "agentbloc", namespace = var.namespace }
    spec = {
      replicas = 1
      selector = { matchLabels = { app = "agentbloc" } }
      template = {
        metadata = { labels = { app = "agentbloc" } }
        spec = {
          automountServiceAccountToken = false
          enableServiceLinks           = false
          securityContext              = { runAsNonRoot = true, runAsUser = 65532, runAsGroup = 65532, fsGroup = 65532, seccompProfile = { type = "RuntimeDefault" } }
          containers = concat([{
            name            = "gateway"
            image           = var.image
            imagePullPolicy = "IfNotPresent"
            securityContext = local.security
            env = [
              { name = "ADAPTERS", value = jsonencode(keys(var.adapters)) },
              { name = "CLIENT_SHA256", valueFrom = { secretKeyRef = { name = "agentbloc-gateway", key = "CLIENT_SHA256" } } }
            ]
            resources      = { requests = { cpu = "10m", memory = "48Mi" }, limits = { cpu = "500m", memory = "384Mi" } }
            volumeMounts   = concat([{ name = "tmp", mountPath = "/tmp" }], [for id in keys(var.adapters) : { name = "ipc-${id}", mountPath = "/adapters/${id}", readOnly = true }])
            readinessProbe = { exec = { command = ["python", "-c", "import urllib.request; urllib.request.urlopen('http://127.0.0.1:8080/ready', timeout=3)"] }, periodSeconds = 15, timeoutSeconds = 4 }
            }, {
            name            = "connector"
            image           = var.connector_image
            securityContext = local.security
            args            = ["tunnel", "--no-autoupdate", "run"]
            env             = [{ name = "TUNNEL_TOKEN", valueFrom = { secretKeyRef = { name = "agentbloc-tunnel", key = "token" } } }]
            resources       = { requests = { cpu = "10m", memory = "32Mi" }, limits = { cpu = "300m", memory = "160Mi" } }
            }], [for id, cfg in var.adapters : {
            name            = "adapter-${id}"
            image           = cfg.image
            imagePullPolicy = "IfNotPresent"
            securityContext = local.security
            command         = ["gunicorn", "--bind", "unix:/ipc/adapter.sock", "--threads", "3", "--timeout", "45", "--worker-tmp-dir", "/tmp", "sidecar:create_app()"]
            envFrom         = cfg.secret_ref == null ? [] : [{ secretRef = { name = cfg.secret_ref } }]
            env             = [for key, val in cfg.env : { name = key, value = val }]
            resources       = { requests = { cpu = "10m", memory = "40Mi" }, limits = { cpu = "500m", memory = "384Mi" } }
            volumeMounts    = [{ name = "ipc-${id}", mountPath = "/ipc" }, { name = "tmp-${id}", mountPath = "/tmp" }]
          }])
          volumes = concat([{ name = "tmp", emptyDir = { sizeLimit = "16Mi" } }],
            [for id in keys(var.adapters) : { name = "ipc-${id}", emptyDir = { sizeLimit = "1Mi" } }],
          [for id in keys(var.adapters) : { name = "tmp-${id}", emptyDir = { sizeLimit = "16Mi" } }])
        }
      }
    }
  }
}
