mock_provider "cloudflare" {}

variables {
  account_id       = "aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa"
  hostname         = "agent.example.invalid"
  service_token_id = "11111111-2222-3333-4444-555555555555"
}

run "dedicated_access" {
  command = plan
  assert {
    condition = (
      cloudflare_zero_trust_tunnel_cloudflared.gateway.config_src == "cloudflare" &&
      cloudflare_zero_trust_access_application.gateway.domain == var.hostname &&
      length(cloudflare_zero_trust_access_application.gateway.policies) == 1 &&
      cloudflare_zero_trust_access_application.gateway.policies[0].decision == "non_identity" &&
      length(cloudflare_zero_trust_access_application.gateway.policies[0].include) == 1 &&
      one(cloudflare_zero_trust_access_application.gateway.policies[0].include).service_token.token_id == var.service_token_id
    )
    error_message = "Require one remotely managed tunnel and one service-token-only rule."
  }
}

run "reject_wildcard" {
  command = plan
  variables { hostname = "*.example.invalid" }
  expect_failures = [var.hostname]
}

run "reject_secret_as_id" {
  command = plan
  variables { service_token_id = "not-a-uuid" }
  expect_failures = [var.service_token_id]
}
