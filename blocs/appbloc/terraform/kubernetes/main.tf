locals {
  namespace_name = (
    var.create_namespace
    ? kubernetes_namespace_v1.namespace[0].metadata[0].name
    : data.kubernetes_namespace_v1.namespace[0].metadata[0].name
  )
}

data "kubernetes_namespace_v1" "namespace" {
  count = var.create_namespace ? 0 : 1

  metadata {
    name = var.namespace
  }
}

resource "kubernetes_namespace_v1" "namespace" {
  count = var.create_namespace ? 1 : 0

  metadata {
    # Match the empty maps returned by the Kubernetes provider on refresh.
    name        = var.namespace
    annotations = {}
    labels      = {}
  }
}
