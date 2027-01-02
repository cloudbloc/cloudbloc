module "sitebloc" {
  source    = "../../../blocs/sitebloc/terraform/gcs"
  site_name = var.site_name
  location  = var.location
}
