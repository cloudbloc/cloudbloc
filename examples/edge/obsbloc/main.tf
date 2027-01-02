module "obsbloc" {
  source         = "../../../blocs/obsbloc/terraform/kubernetes"
  namespace      = var.namespace
  admin_secret   = "obsbloc-admin"
  images         = var.images
  probe_targets  = var.probe_targets
  scrape_targets = var.scrape_targets
  metrics_claim  = var.metrics_claim
}
