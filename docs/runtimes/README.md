# Runtime boundaries

A target describes how a product runs. Location alone does not determine the target.

| Target | Environment-specific responsibilities |
|---|---|
| kubernetes | Cluster credentials, node storage, service reachability and optional tunnels |
| gke | Google IAM, GKE APIs, load balancing, certificates and DNS as required by the bloc |
| compose | Docker daemon, local volumes, device access and host networking |
| gcs | Bucket policies and static content delivery |
| cloud-run | Regional service, service identity, scaling and backing storage |

Keep product-specific Terraform in the [catalog](../../blocs/). Reuse existing provider
helpers under [modules](../../modules/) when products share a dependency. Add a target
only with a working implementation, an example and tests. A hosted VM can run
Compose, but a device integration still needs connectivity to the device.

## Adopting a target

Start with the [catalog](../../blocs/catalog.json) for the implementation, example
and release package. Look up the same product and runtime in the
[ownership contracts](contracts.v1.json) before connecting existing resources.
See [customization and upgrades](customization.md) for the downstream workflow.

```sh
# From the repository root. No cloud credentials or provider downloads.
python3 - <<'PYTHON'
import json
from pathlib import Path

targets = json.loads(Path("docs/runtimes/contracts.v1.json").read_text())
print(json.dumps(targets["searchbloc/kubernetes"], indent=2))
PYTHON
python3 -B tests/test_runtime_contracts.py
```

Each entry identifies what the caller supplies, what the target manages,
selected Terraform input names for integration (`bindings`), all output names
and a review concern. A binding can refer to an existing object or configure
one the module creates. Read `caller` and `manages` before choosing. The v1
suffix versions this inventory format. Terraform files define the types,
defaults and validation. CLI overrides have a separate allowlist.

CI checks coverage, binding names and exports against canonical targets. It
cannot check the meaning of an endpoint, permissions or lifecycle behavior.
Update the ownership notes and test the relevant behavior when these change.

## Dependency audit

Scope includes the nine products and fourteen catalog targets at `f0423cf`.
None of those target roots calls a sibling bloc. Most dependencies are in
example wiring, provider constraints and ownership of shared resources.

| Boundary | Current dependency | What to preserve |
|---|---|---|
| Foundations | [Clusters](../../foundations/gcp/clusters/main.tf) use the GKE helper. [Networks](../../foundations/gcp/networks/main.tf) use Cloud Armor. | Existing clusters and policies can have independent owners. Check each target's prerequisites before adopting it. |
| Agentbloc | [Bootstrap](../../blocs/agentbloc/bootstrap/cloudflare/) handles Access and the tunnel. The [target](../../blocs/agentbloc/terraform/kubernetes/) writes DNS and the full ingress list, then exports a manifest. | Keep one principal and dedicated tunnel per installation. The installer owns Secret preparation and manifest application. |
| Appbloc | The [CLI](../../cli/profiles.py) previews local Compose and Cloud Run for Appbloc, and K3s for Agentbloc. Local Compose is a CLI path. Generic Kubernetes, its [single-writer profile](../../blocs/appbloc/terraform/kubernetes/single-writer/) and GKE have distinct resource layouts. | Keep the selected runtime, state and image owner explicit. Cloud Run does not preserve the local volume. |
| Search and monitoring on Kubernetes | The [search example](../../examples/edge/searchbloc/main.tf) creates claims outside the module. [Monitoring](../../examples/edge/obsbloc/main.tf) can run alone with temporary metrics or an existing claim. | The caller can pass `["${module.searchbloc.endpoint}/health"]` as `probe_targets` with a pinned probe image and network reachability. Omit both to disable probes. A health URL is different from a Prometheus `host:port` scrape target. |
| Search and monitoring on GKE | The [search example](../../examples/gcp/searchbloc/variables.tf) defaults to the monitoring namespace. The [monitoring example](../../examples/gcp/obsbloc/main.tf) enables search routing explicitly. [Routes](../../blocs/obsbloc/terraform/gke/routes.tf) share ingress, DNS and certificates. | Keep a single route owner. Moving ingress requires a state migration. Both products tie claim identity to `data_rev`. Search also creates a [fixed backup identity](../../blocs/searchbloc/terraform/gke/iam.tf) per project. |
| Dropbloc | [Storage](../../blocs/dropbloc/terraform/kubernetes/storage.tf) creates a cluster-scoped class, a fixed-name PV and a claim backed by a node directory. | Verify the mounted disk and node placement. Changing the path can select an empty directory. Treat database and storage recovery together. |
| Guardbloc, Homebloc and Streambloc | SSH provisioners install Compose through sudo. File hashes and configuration trigger replacement of `terraform_data`, which can rerun the installer. | Review host ports, privileges and mounts. [Streambloc](../../blocs/streambloc/terraform/compose/main.tf) omits host, user and SSH port from the configuration fingerprint. A clean plan alone cannot confirm the destination. |
| Sitebloc | The [static bucket](../../blocs/sitebloc/terraform/gcs/main.tf) grants public reads. The [dynamic target](../../blocs/sitebloc/terraform/cloud-run/main.tf) owns a private document bucket, registry and identity. | Keep storage policy and publication separate. An empty image skips the dynamic service. |

### Open compatibility issues

1. [GKE Searchbloc](../../blocs/searchbloc/terraform/gke/outputs.tf) exports
   `cluster_url` on 7700. Its [Service](../../blocs/searchbloc/terraform/gke/deployment.tf)
   exposes port 80 through a proxy. Verify proxy paths and callers before
   changing that output. The standalone Kubernetes endpoint uses 7700 directly.
2. [Static Sitebloc](../../blocs/sitebloc/terraform/gcs/versions.tf) requires
   Google `~> 3.5`. [Appbloc](../../blocs/appbloc/terraform/cloud-run/versions.tf)
   and [Sitebloc](../../blocs/sitebloc/terraform/cloud-run/versions.tf) on Cloud Run
   require `~> 7.0`. Keep separate roots and states until a compatible provider
   upgrade passes migration tests.
3. Some examples pin older Git releases, including both GKE examples above.
   [Root validation](../../tests/validate_roots.py) substitutes the checkout in
   a temporary copy. Validate the exact downstream pin separately. Follow the
   [migration guide](../catalog-migration.md) before changing pins or paths.
