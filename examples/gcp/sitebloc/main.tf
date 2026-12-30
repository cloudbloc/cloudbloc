module "sitebloc" {
  source = "github.com/cloudbloc/cloudbloc//blocs/gcp/sitebloc?ref=gcp-sitebloc-v0.0.2"
  # source         = "../../../blocs/sitebloc/terraform/gcs"
  site_name = var.site_name
  location  = var.location
}
