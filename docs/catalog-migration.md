# Moving to product paths

1. Look up the old source in [catalog.json](../blocs/catalog.json). For example,
   `blocs/edge/appbloc` becomes `blocs/appbloc/terraform/kubernetes`.
   A Git pin predating the move must keep its original path. Change the path
   and pin together when adopting a revision with the new layout.
2. Keep module labels, provider aliases, lock file, workspace, backend key and
   variable values unchanged. Back up state privately. Use a clean checkout
   and transfer local configuration separately. Use `foundations/` in place of
   the retired `foundation/` shortcut. Preserve existing state prefixes.
3. Run `terraform init` without upgrading providers, then `terraform plan`.
   Expect no resource changes from a path change alone. Stop on any diff and
   check the revision, inputs, workspace and backend before proceeding.

Old paths use relative symbolic links. Enable symlink support before checkout
(including Git core.symlinks on Windows). Sparse checkouts must include the
destinations. Copy the real implementation directory when packaging a module
alone. For Agentbloc builds use the whole product directory. Sitebloc dynamic
deployments use the sibling cloud-run directory.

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
