variable "environment" {
  description = "Environment name (e.g., dev, stg, prd)"
  type        = string
  default     = "prd"
}
variable "app_namespace" {
  description = "Kubernetes namespace for the app"
  type        = string
  default     = "appbloc"
}

variable "app_image" {
  description = "Container image for the app"
  type        = string
  default     = "nginx:stable@sha256:3365b0811db5367912f2591c660ec6b4ec3795f3a9e02f675104d1bd25bbb652"
}

variable "app_port" {
  description = "Container port"
  type        = number
  default     = 80
}

variable "app_replicas" {
  description = "Replica count"
  type        = number
  default     = 1
}

variable "html_path" {
  description = "Path to the HTML file to serve (under ./static; the root module will combine it with path.root/static)."
  type        = string
  default     = "index.html"
}


variable "node_port" {
  description = "NodePort to expose the app on (LAN / Cloudflare tunnel, 30000–32767)."
  type        = number
  default     = 30081
}

# Optional: keep domains at root if you want to reuse them for CF DNS/Tunnel config
variable "domains" {
  description = "Domains/hostnames for this app, used by Cloudflare (not by Kubernetes)."
  type        = list(string)
  default     = ["example.org", "www.example.org"]
}

variable "tunnel_credentials_file" {
  description = "Private tunnel credentials file relative to this deployment root, read at plan time."
  type        = string
  default     = "credentials.json"
}

variable "tunnel_id" {
  description = "ID of the dedicated tunnel for this application."
  type        = string
}

variable "tunnel_hostname" {
  description = "Hostname routed through the dedicated tunnel."
  type        = string
}

variable "cloudflared_image" {
  type        = string
  description = "Override the module connector image during upgrades."
  default     = null
}
