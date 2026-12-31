output "tunnel" {
  value = cloudflare_zero_trust_tunnel_cloudflared.gateway.id
}

output "audience" {
  value = cloudflare_zero_trust_access_application.gateway.aud
}
