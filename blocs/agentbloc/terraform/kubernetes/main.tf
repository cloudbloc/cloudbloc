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
