module "appbloc" {
  source = "../../../../blocs/appbloc/terraform/cloud-run"

  project_id              = var.project_id
  region                  = var.region
  app_name                = var.app_name
  image                   = var.image
  container_port          = var.container_port
  health_path             = var.health_path
  manage_project_services = var.manage_project_services
}
