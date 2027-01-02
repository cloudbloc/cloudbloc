# Bloc catalog

Choose a product and runtime. Use the target link to call a Terraform module
from your own project, or start with the example for a complete root.
See [initialization and state](../examples/) before deploying. The Cloudbloc CLI is optional.

| Product | Target | Example |
|---|---|---|
| [agentbloc](agentbloc/) | [kubernetes](agentbloc/terraform/kubernetes/) | [examples/edge/agentbloc](../examples/edge/agentbloc/) |
| [appbloc](appbloc/) | [kubernetes](appbloc/terraform/kubernetes/) | [examples/edge/appbloc](../examples/edge/appbloc/) |
| [appbloc](appbloc/) | [gke](appbloc/terraform/gke/) | [examples/gcp/appbloc](../examples/gcp/appbloc/) |
| [appbloc](appbloc/) | [cloud-run](appbloc/terraform/cloud-run/) | [examples/gcp/appbloc/cloud-run](../examples/gcp/appbloc/cloud-run/) |
| [dropbloc](dropbloc/) | [kubernetes](dropbloc/terraform/kubernetes/) | [examples/edge/dropbloc](../examples/edge/dropbloc/) |
| [guardbloc](guardbloc/) | [compose](guardbloc/terraform/compose/) | [examples/edge/guardbloc](../examples/edge/guardbloc/) |
| [homebloc](homebloc/) | [compose](homebloc/terraform/compose/) | [examples/edge/homebloc](../examples/edge/homebloc/) |
| [obsbloc](obsbloc/) | [kubernetes](obsbloc/terraform/kubernetes/) | [examples/edge/obsbloc](../examples/edge/obsbloc/) |
| [obsbloc](obsbloc/) | [gke](obsbloc/terraform/gke/) | [examples/gcp/obsbloc](../examples/gcp/obsbloc/) |
| [searchbloc](searchbloc/) | [kubernetes](searchbloc/terraform/kubernetes/) | [examples/edge/searchbloc](../examples/edge/searchbloc/) |
| [searchbloc](searchbloc/) | [gke](searchbloc/terraform/gke/) | [examples/gcp/searchbloc](../examples/gcp/searchbloc/) |
| [sitebloc](sitebloc/) | [gcs](sitebloc/terraform/gcs/) | [examples/gcp/sitebloc](../examples/gcp/sitebloc/) |
| [sitebloc](sitebloc/) | [cloud-run](sitebloc/terraform/cloud-run/) | [examples/gcp/sitebloc/dynamic](../examples/gcp/sitebloc/dynamic/) |
| [streambloc](streambloc/) | [compose](streambloc/terraform/compose/) | [examples/edge/streambloc](../examples/edge/streambloc/) |

For private search with backups, see the [Meilisearch production example](../examples/edge/searchbloc/production/).
Review [runtime requirements](../docs/runtimes/) and the [migration guide](../docs/catalog-migration.md)
when connecting an existing deployment.
