locals {
  # Rotate the certificate when the hostname set changes.
  cert_name = "${var.app_name}-cert-${substr(sha1(join(",", local.all_domains)), 0, 8)}"
}

resource "kubernetes_manifest" "managed_cert" {
  manifest = {
    apiVersion = "networking.gke.io/v1"
    kind       = "ManagedCertificate"
    metadata = {
      name      = local.cert_name
      namespace = kubernetes_namespace_v1.namespace.metadata[0].name
    }
    spec = { domains = local.all_domains }
  }
}
