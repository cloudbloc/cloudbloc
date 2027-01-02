module "backups" {
  source     = "../../../../modules/gcp/backup-bucket"
  project_id = var.project_id
  name       = var.bucket
  location   = var.location
  writer     = var.writer
}

module "search" {
  source     = "../../../../blocs/searchbloc/terraform/kubernetes/production"
  namespace  = var.namespace
  name       = var.name
  image      = var.images.search
  key_secret = var.key_secret
  clients    = var.clients
  archive = {
    bucket             = module.backups.name
    image              = var.images.export
    service_account    = var.service_account
    credentials_secret = var.credentials_secret
    max_snapshot_mib   = var.max_snapshot_mib
  }
}
