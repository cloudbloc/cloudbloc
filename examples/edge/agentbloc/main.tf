terraform {
  required_providers {
    cloudflare = { source = "cloudflare/cloudflare", version = "~> 5.0" }
  }
}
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
module "agentbloc" {
  source  = "../../../blocs/agentbloc/terraform/kubernetes"
  edge    = var.edge
  enabled = var.enabled
  image   = "registry.example.org/agentbloc:0.3"
  adapters = {
    files = {
      image      = "registry.example.org/agentbloc:0.3"
      secret_ref = "agentbloc-files"
      env        = { ALLOW_WRITE = tostring(var.allow_write), DAV_SERVER = "nextcloud.example.svc.cluster.local" }
    }
  }
  connector_image = "docker.io/cloudflare/cloudflared@sha256:1984c699f48667554b8249e4f4953bf3d217ec20a9f6974a3770fb79712087e4"
}
output "deployment" { value = module.agentbloc.deployment }
