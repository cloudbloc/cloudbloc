locals {
  env           = var.environment
  html_abs_path = "${path.root}/static/${var.html_path}"
}

module "appbloc" {
  # source = "github.com/cloudbloc/cloudbloc//blocs/edge/appbloc?ref=edge-appbloc-v0.3.0"
  source = "../../../blocs/appbloc/terraform/kubernetes"

  namespace      = var.app_namespace
  app_name       = "cloudbloc-webapp-${var.environment}"
  image          = var.app_image
  container_port = var.app_port
  replicas       = var.app_replicas

  labels = {
    env = local.env
  }

  enable_static_html = true
  html_path          = local.html_abs_path

  node_port = var.node_port

  cloudflared_image            = var.cloudflared_image
  enable_cloudflared           = true
  cloudflared_tunnel_id        = var.tunnel_id
  cloudflared_hostname         = var.tunnel_hostname
  cloudflared_credentials_json = file(var.tunnel_credentials_file)

}
