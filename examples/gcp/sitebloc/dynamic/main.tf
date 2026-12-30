module "site" {
  source     = "../../../../blocs/sitebloc/terraform/cloud-run"
  project_id = var.project_id
  region     = "us-central1"
  name       = "example-dynamic"
  image      = var.image
}
