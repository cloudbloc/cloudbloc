module "dropbloc" {
  # source = "github.com/cloudbloc/cloudbloc//blocs/edge/dropbloc?ref=edge-dropbloc-v0.2.0"
  source = "../../../blocs/dropbloc/terraform/kubernetes"

  namespace      = "dropbloc"
  node_ip        = var.node_ip
  data_host_path = "/mnt/dropbloc/nextcloud-data"
  data_size      = "800Gi"

  # Used by cloudflared as the public hostname
  nextcloud_hostname = var.tunnel_hostname

  nextcloud_canonical_host     = "${var.node_ip}:30080"
  nextcloud_canonical_protocol = "http"

  admin_username = "admin"
  admin_password = var.admin_password

  service_node_port = 30080

  cloudflared_image            = var.cloudflared_image
  enable_cloudflared           = true
  cloudflared_credentials_file = abspath("${path.module}/credentials.json")
  cloudflared_tunnel_id        = var.tunnel_id

  nextcloud_files_scan_paths = var.scan_paths

  nextcloud_cron_schedule = "*/5 * * * *"
}
