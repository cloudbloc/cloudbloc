locals {
  name = "agentbloc-${substr(sha256(var.hostname), 0, 16)}"
}

resource "cloudflare_zero_trust_tunnel_cloudflared" "gateway" {
  account_id = var.account_id
  name       = local.name
  config_src = "cloudflare"
}

resource "cloudflare_zero_trust_access_application" "gateway" {
  account_id                = var.account_id
  name                      = local.name
  type                      = "self_hosted"
  domain                    = var.hostname
  destinations              = [{ type = "public", uri = var.hostname }]
  app_launcher_visible      = false
  service_auth_401_redirect = true
  policies = [{
    name       = "Dedicated Agentbloc client"
    precedence = 1
    decision   = "non_identity"
    include    = [{ service_token = { token_id = var.service_token_id } }]
  }]
}
