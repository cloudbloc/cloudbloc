# searchbloc

- [Standalone Kubernetes module](terraform/kubernetes/) · [K3s example](../../examples/edge/searchbloc/)

Use this target for a private Meilisearch service on an existing cluster.
It uses the Kubernetes provider alone. Supply storage and a reference to
an existing Secret. Cloud IAM, backup export and ingress stay with the caller.

## New private installations

The [production profile](terraform/kubernetes/production/) adds restricted
client access, dedicated storage, daily GCS export, recovery steps and
Prometheus rules to the same single-writer deployment. Use the
[combined example](../../examples/edge/searchbloc/production/) to provision
a dedicated bucket as well. Keep existing deployments on their current
source until you have tested a separate recovery instance.

## Existing GKE target

- [gke module](terraform/gke/) · [example](../../examples/gcp/searchbloc/)

Supply an existing namespace. The service is available inside the cluster on
port 80. Use your own ingress or share [Obsbloc routing](../obsbloc/) in the
same namespace. The GCP example defaults to the historical shared namespace.
Before updating, check any previously ignored namespace override. A different
namespace can replace workloads and storage claims.
