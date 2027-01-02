# Moving to product paths

1. Choose the product and runtime in the [catalog](../blocs/). The former
   edge and GCP shortcuts have been removed. Use `blocs/<product>/terraform/<runtime>`.
   For example, Appbloc on Kubernetes uses `blocs/appbloc/terraform/kubernetes`.
   Old tags still require their original paths. Change the path and revision
   together when adopting this layout. Migrate unpinned callers before updating.
2. Keep module labels, provider aliases, lock file, workspace, backend key and
   variable values unchanged. Back up state privately. Use a clean checkout
   and transfer local configuration separately. Use `foundations/` in place of
   the retired `foundation/` shortcut. Preserve existing state prefixes.
3. Run `terraform init` without upgrading providers, then `terraform plan`.
   Expect no resource changes from a path change alone. Stop on any diff and
   check the revision, inputs, workspace and backend before proceeding.

## Existing deployments

The Guardbloc and Streambloc examples and the four top-level GCP examples
now load the local checkout. Moving an existing example to this version can
also upgrade its module. Keep the original checkout or pin the old source
in your deployment root until you have reviewed that upgrade separately.
Never apply a plan with unexpected changes.

For Agentbloc image builds use the whole product directory. Sitebloc dynamic
deployments use `blocs/sitebloc/terraform/cloud-run`.

Switching targets is a separate deployment with independent state. Never copy
local Terraform state into production. Appbloc tracks separate Kubernetes and
GKE releases. Sitebloc releases both targets together.

## Searchbloc example

Check the namespace variable before upgrading the example. Earlier versions
hardcoded the shared namespace and ignored this input. Keep the existing
namespace explicitly to avoid replacing resources. Review a separate migration
plan before relocating any persistent workload.

## Private deployment inputs

Before switching revisions, copy your backend configuration and tfvars to a
secure place outside the checkout. Tracked backend/prd.conf files have been
retired. Copy backend/prd.conf.example to backend/prd.conf and set your own
bucket. Keep the exact existing bucket and key for an existing deployment.
Never initialize an empty replacement backend to resolve missing state.

| Root | Inputs to carry forward |
|---|---|
| GCP foundations and examples | project_id, existing domains, site name, zone and region as applicable |
| Edge Appbloc | tunnel_id, tunnel_hostname and a private credentials file |
| Edge Dropbloc | node_ip, tunnel_id, tunnel_hostname, scan_paths and the existing private admin input |
| Streambloc | tiny_host, tiny_user and jellyfin_public_url |

Check the [examples](../examples/) and run a refreshed plan before upgrading.
Keep the last deployed revision available for rollback. Changing the source
path does not migrate data. Stop if an unexpected replacement is proposed.

## Kubernetes image defaults

Appbloc, Dropbloc, Obsbloc and Searchbloc now pin default container images
by SHA-256 digest. The tag describes the release and the digest selects the
manifest. Existing module pins continue to load their own defaults.

Changing a container reference can restart a workload even if the running
image has the same digest. Carry forward the exact image strings in private
inputs for a no-change upgrade, then review image updates separately.

| Module | Image inputs |
| --- | --- |
| Appbloc | `image` (example input `app_image`), `cloudflared_image` on Kubernetes |
| Dropbloc | `nextcloud_image_tag`, `cloudflared_image` |
| Searchbloc | `image`, `busybox_image`, `nginx_image`, `backup_image` |
| Obsbloc | `grafana_image`, `prometheus_image`, `alertmanager_image`, `busybox_image` |

Keep the installed Nextcloud version and flavor. Never downgrade a running
installation to match a sample. Check both web and cron before deployment.
The Searchbloc example now passes its image variable to the module. Check
any previously unused override before upgrading.

For Compose use a deployment-specific digest override with the base files
on every launch. Check the effective list with `docker compose config --images`.

The Agentbloc example requires `agentbloc_image`. Supply the digest of your
published gateway image. The files adapter reuses the same image.
