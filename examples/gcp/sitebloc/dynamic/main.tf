variable "project_id" { type = string }
variable "image" {
  type    = string
  default = ""
}

provider "google" { project = var.project_id }

module "site" {
  source     = "../../../../blocs/sitebloc/terraform/cloud-run"
  project_id = var.project_id
  region     = "us-central1"
  name       = "example-dynamic"
  image      = var.image
}

output "site" { value = module.site }
