# AppBloc Restore Requirements

> Before using these reference steps, [prepare private inputs](../catalog-migration.md#private-deployment-inputs). Use the deployed module revision and review the plan before changing anything.

Use these examples to plan recovery. Substitute your own network, state bucket, tunnel, storage and DNS settings. Verify the deployed configuration before applying changes.

## Terraform Entry Point

Use this Terraform root:

```bash
examples/edge/appbloc
```

Backend:

```hcl
terraform {
  backend "gcs" {
    prefix = "edge-appbloc"
  }
}
```

Backend config:

```hcl
bucket = "your-unique-state-bucket"
```

Provider config:

```hcl
provider "kubernetes" {
  config_path = "~/.kube/edge"
}

provider "helm" {
  kubernetes = {
    config_path = "~/.kube/edge"
  }
}
```

## Example AppBloc Inputs

Adapt these sample values for `examples/edge/appbloc/main.tf` and `examples/edge/appbloc/variables.tf`.

Defaults:

```hcl
environment   = "prd"
app_namespace = "appbloc"
app_image     = "nginx:stable"
app_port      = 80
app_replicas  = 1
html_path     = "index.html"
node_port     = 30081
domains       = ["example.com", "www.example.com"]
```

Computed locals:

```hcl
env           = var.environment
html_abs_path = "${path.root}/static/${var.html_path}"
```

Effective module inputs:

```hcl
namespace      = "appbloc"
app_name       = "example-webapp-prd"
image          = "nginx:stable"
container_port = 80
replicas       = 1

labels = {
  env = "prd"
}

enable_static_html = true
html_path          = "${path.root}/static/index.html"

node_port = 30081

enable_cloudflared           = true
cloudflared_tunnel_id        = "00000000-0000-4000-8000-000000000001"
cloudflared_hostname         = "example.com"
cloudflared_credentials_json = file("${path.module}/credentials.json")
```

Module source:

```hcl
source = "../../../blocs/appbloc/terraform/kubernetes"
```

The committed static HTML file is:

```bash
examples/edge/appbloc/static/index.html
```

## Resources Terraform Creates

The Edge AppBloc module creates:

- Kubernetes namespace: `appbloc`.
- Optional ConfigMap `web-html` containing `index.html`.
- Kubernetes Deployment: `example-webapp-prd`.
- Kubernetes NodePort Service: `example-webapp-prd-svc`.
- NodePort: `30081`.
- Optional worker CronJob if `enable_worker = true`; the example does not enable it.
- Optional Cloudflare tunnel resources because `enable_cloudflared = true`:
  - Secret `cloudflared-credentials`.
  - ConfigMap `cloudflared-config`.
  - Deployment `cloudflared`.

The `cloudflared` config routes:

- `example.com` to the AppBloc service.
- `www.example.com` to the AppBloc service.
- all other requests to `http_status:404`.

## Required Host State On The Tiny

The Tiny must have:

- Kubernetes installed and running.
- A kubeconfig for the cluster copied to the Terraform runner at `~/.kube/edge`.
- A node reachable on the LAN for NodePort traffic.
- NodePort `30081` available.
- Outbound internet access to pull:
  - `nginx:stable`.
  - `cloudflare/cloudflared:latest`.

Unlike DropBloc, AppBloc does not require a persistent hostPath data directory for the example.

## Required Local Files

The machine running Terraform needs:

```bash
~/.kube/edge
examples/edge/appbloc/credentials.json
examples/edge/appbloc/static/index.html
```

`credentials.json` is intentionally ignored by git:

```gitignore
examples/edge/appbloc/credentials.json
```

## Required External State

### Terraform State

Terraform expects remote state in:

```text
gs://your-unique-state-bucket/edge-appbloc
```

To reproduce from existing state, the runner needs GCP auth with read/write access to the `your-unique-state-bucket` bucket.

To reproduce from scratch, the bucket must exist before `terraform init`.

### Cloudflare Tunnel

Replace this sample tunnel ID with your own.

```text
00000000-0000-4000-8000-000000000001
```

The public hostnames are:

```text
example.com
www.example.com
```

To reproduce exactly, Cloudflare must contain:

- A tunnel with ID `00000000-0000-4000-8000-000000000001`.
- DNS routes for `example.com` and `www.example.com` to that tunnel.
- The matching tunnel credentials JSON at `examples/edge/appbloc/credentials.json`.

If recreating instead of restoring the same tunnel, create a new tunnel and update `cloudflared_tunnel_id` plus `credentials.json`.

## Rebuild Commands

Verify kubeconfig from the Terraform runner:

```bash
kubectl --kubeconfig ~/.kube/edge get nodes
```

Verify the Cloudflare credential file exists:

```bash
test -f examples/edge/appbloc/credentials.json
```

Verify the static site file exists:

```bash
test -f examples/edge/appbloc/static/index.html
```

Deploy:

```bash
cd examples/edge/appbloc
terraform init -backend-config=backend/prd.conf
terraform plan
terraform apply
```

Validate:

```bash
kubectl --kubeconfig ~/.kube/edge get all -n appbloc
kubectl --kubeconfig ~/.kube/edge get configmap -n appbloc web-html
kubectl --kubeconfig ~/.kube/edge get secret -n appbloc cloudflared-credentials
kubectl --kubeconfig ~/.kube/edge logs -n appbloc deploy/cloudflared
curl http://<tiny-lan-ip>:30081
curl https://example.com
curl https://www.example.com
```

Expected Terraform outputs:

```text
service_name       = example-webapp-prd-svc
service_namespace  = appbloc
service_node_port  = 30081
```

## Live-State Audit Commands

Once `~/.kube/edge`, `credentials.json`, and GCP backend access are available, use these commands to compare actual deployed state with Terraform:

```bash
cd examples/edge/appbloc
terraform init -backend-config=backend/prd.conf
terraform state list
terraform plan
```

```bash
kubectl --kubeconfig ~/.kube/edge get all -n appbloc
kubectl --kubeconfig ~/.kube/edge get service -n appbloc example-webapp-prd-svc -o wide
kubectl --kubeconfig ~/.kube/edge get configmap -n appbloc web-html -o yaml
kubectl --kubeconfig ~/.kube/edge get secret -n appbloc cloudflared-credentials
kubectl --kubeconfig ~/.kube/edge get deployment -n appbloc example-webapp-prd -o yaml
kubectl --kubeconfig ~/.kube/edge get deployment -n appbloc cloudflared -o yaml
kubectl --kubeconfig ~/.kube/edge logs -n appbloc deploy/cloudflared
```

Cloudflare-side checks:

```bash
cloudflared tunnel list
cloudflared tunnel route dns list
```

## Not Fully Reproducible From The Repo Alone

These are required but not reproducible from committed Terraform alone:

- Tiny OS install.
- Kubernetes install on the Tiny.
- The actual Tiny LAN IP used for `curl http://<tiny-lan-ip>:30081`.
- Kubeconfig at `~/.kube/edge`.
- Cloudflare tunnel credentials JSON.
- Cloudflare account state and DNS routes for `example.com` and `www.example.com`.
- GCS Terraform backend bucket and remote state access.

## Automation TODOs

- Move hard-coded Cloudflare values from `examples/edge/appbloc/main.tf` into variables and an `appbloc.tfvars.example`.
- Add a Tiny bootstrap script for Kubernetes install and NodePort reachability validation.
- Add a preflight script that checks:
  - `~/.kube/edge` exists and can reach the cluster.
  - `credentials.json` exists.
  - `static/index.html` exists.
  - NodePort `30081` is available.
  - Terraform can access `gs://your-unique-state-bucket/edge-appbloc`.
- Automate Cloudflare tunnel creation and DNS route creation, or document how to import an existing tunnel.
- Pin `cloudflare/cloudflared:latest` to a fixed version.
- Add post-apply smoke tests for LAN NodePort and both public HTTPS hostnames.
- Decide whether Edge AppBloc should use local state instead of the shared GCS backend, or document why reproducing the Tiny deployment depends on GCP state.
