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
  source          = "../../../blocs/edge/agentbloc"
  edge            = var.edge
  enabled         = var.enabled
  allow_write     = var.allow_write
  image           = "registry.example.org/agentbloc:0.1"
  connector_image = "docker.io/cloudflare/cloudflared@sha256:1984c699f48667554b8249e4f4953bf3d217ec20a9f6974a3770fb79712087e4"
  dav_service     = "nextcloud.example.svc.cluster.local"
}
output "deployment" { value = module.agentbloc.deployment }
