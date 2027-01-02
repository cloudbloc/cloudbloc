module "searchbloc" {
  source = "../../../blocs/searchbloc/terraform/gke"

  project_id        = var.project_id
  namespace         = var.namespace
  app_name          = "searchbloc"
  image             = var.image
  storage_size      = "5Gi"
  master_key        = var.master_key
  public_search_key = var.public_search_key
}
