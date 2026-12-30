mock_provider "kubernetes" {}
mock_provider "google" {}

variables {
  domains       = ["demo.example.invalid"]
  edge_ip_name  = "demo"
  dns_zone_name = "demo"
}

run "promote_workload" {
  command = plan

  plan_options {
    target = [kubernetes_deployment_v1.app]
  }

  assert {
    condition = alltrue([
      for container in kubernetes_deployment_v1.app.spec[0].template[0].spec[0].container :
      container.image == var.image &&
      container.port[0].container_port == var.container_port &&
      tomap({ for pair in container.env : pair.name => pair.value }) == var.env
    ])
    error_message = "The deployment must preserve the image, port and environment."
  }
}
