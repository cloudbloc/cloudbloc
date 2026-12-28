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
variable "planner_enabled" {
  description = "Mount a separate operator-managed secret containing the planner host and downstream authentication."
  type        = bool
  default     = false
}
variable "allow_write" {
  type    = bool
  default = false
}
variable "namespace" {
  type    = string
  default = "agentbloc"
}
variable "image" { type = string }
variable "connector_image" { type = string }
variable "dav_service" { type = string }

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
          containers = [{
            name            = "gateway"
            image           = var.image
            imagePullPolicy = "IfNotPresent"
            securityContext = local.security
            envFrom         = concat([{ secretRef = { name = "agentbloc-files" } }], var.planner_enabled ? [{ secretRef = { name = "agentbloc-planner" } }] : [])
            env             = [{ name = "DAV_SERVER", value = var.dav_service }, { name = "ALLOW_WRITE", value = tostring(var.allow_write) }]
            resources       = { requests = { cpu = "10m", memory = "48Mi" }, limits = { cpu = "500m", memory = "384Mi" } }
            volumeMounts    = [{ name = "tmp", mountPath = "/tmp" }]
            readinessProbe  = { exec = { command = ["python", "-c", "import socket; socket.create_connection(('127.0.0.1',8080),2).close()"] }, periodSeconds = 15, timeoutSeconds = 4 }
            }, {
            name            = "connector"
            image           = var.connector_image
            securityContext = local.security
            args            = ["tunnel", "--no-autoupdate", "run"]
            env             = [{ name = "TUNNEL_TOKEN", valueFrom = { secretKeyRef = { name = "agentbloc-tunnel", key = "token" } } }]
            resources       = { requests = { cpu = "10m", memory = "32Mi" }, limits = { cpu = "300m", memory = "160Mi" } }
          }]
          volumes = [{ name = "tmp", emptyDir = { sizeLimit = "16Mi" } }]
        }
      }
    }
  }
}
