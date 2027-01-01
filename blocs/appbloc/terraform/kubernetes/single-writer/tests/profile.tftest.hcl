mock_provider "kubernetes" {}

variables {
  app = {
    name          = "sample"
    namespace     = "example"
    image         = "example.invalid/sample:v1"
    port          = 8080
    uid           = 10001
    claim         = "existing"
    mount_path    = "/data"
    scratch_limit = "32Mi"
    requests      = { cpu = "50m" }
    limits        = { cpu = "1" }
    environment = [
      { name = "MODE", value = "test" },
      { name = "TOKEN", secret = { name = "existing", key = "token" } }
    ]
  }
}

run "preserves_single_writer_contract" {
  command = plan
  assert {
    condition = (
      kubernetes_manifest.app.manifest.spec.replicas == 1 &&
      kubernetes_manifest.app.manifest.spec.strategy.type == "Recreate" &&
      !kubernetes_manifest.app.manifest.spec.template.spec.hostNetwork &&
      kubernetes_manifest.app.manifest.spec.template.spec.volumes[0].persistentVolumeClaim.claimName == "existing" &&
      kubernetes_manifest.app.manifest.spec.template.spec.containers[0].env[1].valueFrom.secretKeyRef.key == "token"
    )
    error_message = "Unexpected deployment or secret configuration."
  }
}

run "rejects_ambiguous_environment" {
  command = plan
  variables {
    app = merge(var.app, { environment = [
      { name = "MODE", value = "test", secret = { name = "existing", key = "mode" } }
    ] })
  }
  expect_failures = [var.app]
}
