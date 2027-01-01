# Searchbloc on Kubernetes

Deploy a single private Meilisearch API into an existing namespace. Use
the [K3s example](../../../../examples/edge/searchbloc/) for a new demo
or reference this module directly in your Terraform root.

```hcl
module "searchbloc" {
  source = "./blocs/searchbloc/terraform/kubernetes"

  namespace  = var.namespace
  data_claim = var.search_claim
  key_secret = { name = "searchbloc-key" }
  image      = var.meilisearch_digest
}
```

The caller supplies a Kubernetes provider, a dedicated writable PVC,
a Secret with a strong random MEILI_MASTER_KEY, and a reviewed
Meilisearch image pinned by digest. Only Secret references enter this
module. The container runs as UID and GID 10001 with a read-only root.
The storage driver must support that identity through fsGroup or existing
permissions. Set CPU and memory requests and limits with `resources`.

The module owns one Deployment and a ClusterIP Service on port 7700.
Use `module.searchbloc.endpoint` in the cluster. The endpoint uses HTTP.
ClusterIP limits exposure but other pods may still reach it. Supply network
policies and transport encryption appropriate to your cluster. Give clients
scoped API keys. Restart the Deployment after rotating the Secret.

Recreate updates interrupt service. Never attach another writer to the
same claim. Keep namespaces and instance names distinct. Do not reuse an
existing GKE Searchbloc data volume or state address directly. Its directory
layout and backup workflow differ. Keep that installation on its own target
until a restore has been rehearsed.

## Snapshot and recovery procedure

Set `snapshots = { claim = "search-snapshots", interval_seconds = 86400 }`
to schedule snapshots to a separate writable PVC. The default is off.
The database claim also needs scratch space for a full copy of the database.
Monitor available space and snapshot freshness. Copy completed snapshots
to protected storage outside the cluster with your own retention policy.
A second PVC alone cannot protect against loss of the cluster.

1. Keep the original deployment intact. Prepare a separate instance name,
   an empty data PVC, the same image digest and the appropriate key Secret.
2. Stage a copy of a verified snapshot on a separate PVC. Set
   `snapshots = { claim = "restore-copy", restore_file = "db.snapshot" }`
   using the actual filename. This mounts the copy read-only, disables
   scheduling and requests an import at startup.
3. Review the plan and deploy the recovery instance. Verify the index and
   queries against known results. Remove the restore setting before normal
   operation. The import is for an empty database and should not be repeated
   on restart. Recheck data after rollout before switching clients.
4. Enable scheduled snapshots with a writable destination if required.
   Protect both data and key material independently.

See [Meilisearch configuration](https://www.meilisearch.com/docs/resources/self_hosting/configuration/reference)
for snapshot options. Check version compatibility before an upgrade.
The catalog uses mock plans. Run a real recovery rehearsal on your chosen
storage driver before relying on this procedure.
